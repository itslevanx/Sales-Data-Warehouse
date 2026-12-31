# Crear el reporte en Power BI web (Mac)

La base de datos, el ETL y el panel HTML son **100 % locales**. Power BI Service es una herramienta web de Microsoft: **importar un CSV crea un modelo en su servicio**, por lo que este paso es opcional y debe hacerse solo con los datos sintéticos de ejemplo. No hay conexión directa ni credenciales hacia PostgreSQL. No requiere Power BI Desktop, Windows, Supabase ni un gateway local.

## Requisitos y limitaciones

- Navegador en Mac y cuenta con acceso a [Power BI Service](https://app.powerbi.com/) (normalmente organizacional o educativa).
- La licencia gratuita de Fabric/Power BI permite crear contenido de uso personal en My workspace / Mi área de trabajo. Compartir o publicar en otras áreas requiere, por regla general, una licencia compatible (Pro/PPU) o condiciones de capacidad/administración.
- No debe asumirse que la cuenta del usuario tenga habilitada la edición del modelo. Si no aparece una opción o se pide un pago, no comprar ni iniciar una prueba: utilizar el panel local.
- La importación del archivo local no sincroniza futuras actualizaciones de nuestro almacén. Una vez renovado el CSV, vuelve a importarlo de forma manual.
- El informe de ejemplo se creó en Power BI Service y se guardó en un área de trabajo privada. La [exportación visual del informe](power-bi-report.jpg) se incluye en el repositorio; no se ha habilitado publicación pública ni se distribuye un archivo PBIX.

## Pasos

1. Ejecuta `python -m warehouse demo` para generar `data/export/sales_powerbi.csv`.
2. Inicia sesión en Power BI Service → Mi área de trabajo → **Nuevo elemento** → **Modelo semántico** → **CSV** (según la versión también aparece **Get data / Obtener datos** o **Cargar archivo**).
3. Elige **Upload file / Cargar archivo**, selecciona `sales_powerbi.csv` de tu Mac e importa. También puedes usar el conector Web desde Power Query con el [CSV público versionado del proyecto](https://raw.githubusercontent.com/itslevanx/Sales-Data-Warehouse/31fabfa49152a566d8af3015e0c7a4a96dc819a1/data/export/sales_powerbi.csv), acceso anónimo y privacidad pública. Trabaja únicamente con este CSV sintético.
4. Comprueba que la tabla sea `sales_powerbi` (ajusta el nombre en las medidas si Power BI usa otro). Revisa tipos: `sale_date` fecha; `quantity`, `*_cents` y `year` enteros; `*_pen` decimal; `order_id`, `month_label`, `category`, `channel` y `region` texto. Si la configuración regional usa coma decimal, ajusta el tipo o usa las medidas sobre columnas enteras en céntimos.
5. En el modelo semántico, cuando esté habilitada su edición, crea las cuatro medidas con las fórmulas de abajo. Después selecciona **Crear informe**.
6. Reproduce el informe mostrado: tres tarjetas con suma de `net_pen`, `margin_pen` y `quantity`; columnas agrupadas por mes de `sale_date`, barras por `category` y anillo por `region`. Puedes añadir medidas DAX y segmentadores como ampliación.
7. Guarda el reporte para uso personal. Puedes exportarlo a PDF desde el menú de Power BI. No se habilita publicación pública.

## Medidas DAX

Las columnas terminadas en `_cents` son enteros (céntimos de sol). Esta es una forma de evitar ambigüedad regional de decimales.

```dax
Ventas netas = DIVIDE(SUM('sales_powerbi'[net_cents]), 100)
Margen bruto = DIVIDE(SUM('sales_powerbi'[margin_cents]), 100)
Margen % = DIVIDE([Margen bruto], [Ventas netas])
Pedidos = DISTINCTCOUNT('sales_powerbi'[order_id])
Unidades = SUM('sales_powerbi'[quantity])
Ticket medio = DIVIDE([Ventas netas], [Pedidos])
```

Formato de moneda PEN (soles), 2 decimales; margen %, 1 decimal; pedidos y unidades, entero. Si las medidas DAX no están disponibles en tu cuenta, usa suma de las columnas `net_pen` y `margin_pen`, y recuento distinto de `order_id` con las opciones de visualización disponibles; utiliza el panel local para los KPI que no puedas reproducir.

## Diseño recomendado

| Visual | Campo o medida |
| --- | --- |
| Ventas netas (tarjeta) | Ventas netas |
| Margen bruto (tarjeta) | Margen bruto |
| Margen (%) (tarjeta) | Margen % |
| Pedidos y ticket medio (tarjetas) | Pedidos; Ticket medio |
| Evolución (columnas agrupadas) | Eje: month_label ascendente; valores: Ventas netas y Margen bruto |
| Categorías (barras) | category; Ventas netas |
| Productos top 5 | product_name; Ventas netas |
| Rentabilidad canal (barras) | channel; Margen % |
| Filtros | region, channel, category, sale_date |

La tabla plana facilita la importación web; el modelo dimensional auténtico permanece en PostgreSQL/SQLite, documentado en SQL. Las cuatro tablas dimensionales también se exportan como CSV para estudiar relaciones.

### Fuentes oficiales consultadas el 31/12/2026

- [Importar archivos CSV](https://learn.microsoft.com/en-us/power-bi/connect-data/service-comma-separated-value-files)
- [Crear informes en Power BI Service](https://learn.microsoft.com/en-us/power-bi/fundamentals/service-get-started)
- [Licencias y capacidades](https://learn.microsoft.com/en-us/power-bi/fundamentals/service-features-license-type)
- [Modelos semánticos y medidas DAX desde el navegador](https://learn.microsoft.com/en-us/power-bi/transform-model/service-edit-data-models)
