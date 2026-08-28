import pyodbc
import pandas as pd
import requests
import time
from datetime import datetime
import os
from dotenv import load_dotenv

# Cargar variables del entorno
load_dotenv()

SQL_SERVER = os.getenv("SQL_SERVER")
DATABASE = os.getenv("DATABASE")
USER = os.getenv("SQL_USER")
PASSWORD = os.getenv("SQL_PASSWORD")
JUMPSELLER_TOKEN = os.getenv("AUTHTOKEN")
LOGIN = os.getenv("LOGIN")

HEADERS = {
    "Content-Type": "application/json",
#   "Authorization": f"Bearer {JUMPSELLER_TOKEN}"
}

FECHA_OBJETIVO = datetime.today().strftime('%Y-%m-%d')

# 📦 Obtener stock real desde Softland
def obtener_stock_real():
    try:
        # Obtener stock real desde SQL
        conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 13 for SQL Server}};"
        f"SERVER={SQL_SERVER};DATABASE={DATABASE};UID={USER};PWD={PASSWORD}"
        )
        query = """
        SELECT 
            LTRIM(RTRIM(CodProd)) AS SKU,
            CAST(ROUND(SUM(CantIngresada - CantDespachada), 0) AS INT) AS StockReal
        FROM softland.IW_GMOVI WITH (INDEX(IW_GMOVI_Producto))
        WHERE Actualizado = -1
          AND (TipoOrigen = 'D' OR TipoDestino = 'D')
          AND Fecha <= GETDATE()
        GROUP BY CodProd
        """
        df = pd.read_sql(query, conn)
        conn.close()
        df['SKU'] = df['SKU'].str.strip().str.upper()
        df['StockReal'] = df['StockReal'].astype(int)
        print(f"📦 Stock inventariado hoy ({FECHA_OBJETIVO}): {len(df)} productos")
        return df
    except Exception as e:
        print("❌ Error al conectar a la base de datos:", e)
        return pd.DataFrame()

# 🔁 Obtener todos los productos y variantes paginados
# 🔁 Obtener todos los productos y variantes (CORREGIDO)
def obtener_productos_y_variantes():
    variantes = []
    page = 1
    while True:
        # Solo llamamos a la lista de productos (que ya incluye las variantes dentro)
        url = f"https://api.jumpseller.com/v1/products.json?login={LOGIN}&authtoken={JUMPSELLER_TOKEN}&limit=100&page={page}"
        
        try:
            res = requests.get(url)
            if res.status_code != 200:
                print(f"❌ Error al obtener productos (Status {res.status_code})")
                break
            
            page_data = res.json()
            if not page_data:
                break # Fin de la paginación

            for producto in page_data:
                prod = producto.get("product", {})
                product_id = prod.get("id")
                nombre_prod = prod.get("name", "Sin nombre")
                
                # CORRECCIÓN: Obtenemos variantes directamente del objeto producto
                # No hacemos una segunda llamada requests.get()
                lista_variantes = prod.get("variants", [])
                
                for v in lista_variantes:
                    # En la lista general, 'v' suele ser el diccionario de la variante directamente
                    variantes.append({
                        "id": v.get("id"),
                        "sku": str(v.get("sku", "")).strip().upper(),
                        "stock": v.get("stock", 0),
                        "product_id": product_id,
                        "product_name": nombre_prod
                    })

            print(f"🔁 Página {page} procesada (Variantes acumuladas: {len(variantes)})")
            page += 1
            time.sleep(0.5) 

        except Exception as e:
            print(f"❌ Error procesando página {page}: {e}")
            break
            
    return variantes

# 🔃 Sincronizar stock
def sincronizar_stock(df_stock):
    variantes = obtener_productos_y_variantes()
    stock_dict = dict(zip(df_stock['SKU'], df_stock['StockReal']))

    for v in variantes:
        sku = v.get("sku", "").strip().upper()
        variant_id = v.get("id")
        product_id = v.get("product_id")
        nombre = v.get("product_name", "Producto sin nombre")
        stock_actual = int(v.get("stock", 0))

        if sku in stock_dict:
            stock_real = stock_dict[sku]
            if stock_actual != stock_real:
                update_url = f"https://api.jumpseller.com/v1/products/{product_id}/variants/{variant_id}.json?login={LOGIN}&authtoken={JUMPSELLER_TOKEN}"
                payload = { "variant": { "stock": stock_real } }
                r = requests.put(update_url, headers=HEADERS, json=payload)
                if r.status_code == 200:
                    print(f"✅ {sku} | {nombre} actualizado: {stock_actual} ➜ {stock_real}")
                elif r.status_code == 429:
                    print(f"⚠️ Rate limit en {sku}. Esperando 60s...")
                    time.sleep(60)
                else:
                    print(f"❌ Error actualizando {sku}: {r.text}")
            else:
                print(f"⏩ {sku} | {nombre} ya está actualizado ({stock_real})")
        else:
            print(f"🔍 {sku} no está en el inventario de hoy.")

# ▶️ Ejecutar
if __name__ == "__main__":
    df = obtener_stock_real()
    if not df.empty:
        sincronizar_stock(df)
    else:
        print("🚫 No hay datos de inventario cargados para hoy.")
