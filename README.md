# Sincronización de stock — Softland ↔ Jumpseller

Script de automatización que mantiene sincronizado el inventario real de un ERP con una tienda online.

## Sobre el proyecto

Compara el stock real registrado en una base de datos SQL Server (ERP Softland) contra el stock publicado en las variantes de productos de una tienda Jumpseller, y actualiza automáticamente las cantidades cuando encuentra diferencias.

## Enfoque

- Consulta a SQL Server para calcular el stock real por SKU a partir de movimientos de inventario
- Obtención paginada de todos los productos y variantes desde la API de Jumpseller
- Comparación de stock real vs. publicado, actualizando solo donde hay diferencias
- Manejo de límites de la API (rate limiting) con reintentos automáticos
- Credenciales manejadas por variables de entorno — no quedan escritas en el código

## Tecnologías

`Python` `pyodbc` `pandas` `requests`

## Autoría

Trabajo individual.
