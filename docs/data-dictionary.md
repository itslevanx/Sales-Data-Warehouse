# Diccionario de datos

## Fuentes

Los datos se generan con semilla 2027. Los precios, nombres de tiendas y transacciones son ficticios; no contienen compradores ni direcciones. Se incluyen filas erróneas para demostrar el proceso de calidad.

| Archivo | Grano | Campos |
| --- | --- | --- |
| products.csv | Un producto | product_id, product_name, category, list_price_cents, unit_cost_cents |
| stores.csv | Una tienda/canal | store_id, store_name, region, channel |
| sales.csv | Una línea de pedido | line_id, order_id, sale_date, store_id, product_id, quantity, unit_price_cents, discount_pct, unit_cost_cents |

## Modelo destino

| Tabla/campo | Tipo lógico | Significado |
| --- | --- | --- |
| dim_date.date_key | Entero PK | Fecha YYYYMMDD |
| dim_date.sale_date | Fecha | Día comercial |
| dim_date.year, quarter, month, month_label | Entero/texto | Atributos del calendario |
| dim_product.product_id | Texto PK | Identificador natural estable (dimensión tipo 1) |
| dim_product.product_name, category | Texto | Producto y familia |
| dim_product.list_price_cents, unit_cost_cents | Entero | Valores de referencia vigentes en la instantánea |
| dim_store.store_id | Texto PK | Identificador de tienda |
| dim_store.store_name, region, channel | Texto | Ubicación comercial y canal |
| fact_sales.line_id | Texto PK | Línea única de pedido |
| fact_sales.order_id | Texto | Identificador del pedido, dimensión degenerada |
| fact_sales.date_key, product_id, store_id | FK | Dimensiones asociadas |
| fact_sales.quantity | Entero | Unidades de la línea |
| fact_sales.unit_price_cents | Entero | Precio por unidad antes de descuento, en céntimos de PEN |
| fact_sales.discount_pct | Entero | Descuento de la línea de 0 a 100 |
| fact_sales.unit_cost_cents | Entero | Costo histórico por unidad, en céntimos |
| fact_sales.gross_cents | Entero largo | Cantidad × precio |
| fact_sales.discount_cents | Entero largo | Descuento calculado, redondeado medio hacia arriba |
| fact_sales.net_cents | Entero largo | Bruto menos descuento |
| fact_sales.cost_cents | Entero largo | Cantidad × costo histórico |
| fact_sales.margin_cents | Entero largo | Neto menos costo |

La vista `sales_flat` usa un JOIN con cada dimensión (1:N) y no altera el grano. `sales_powerbi.csv` conserva los céntimos y añade columnas monetarias en PEN. La fecha se limita a días con venta; los meses del ejemplo están representados en el conjunto.

## Indicadores

- **Ventas netas**: suma de venta neta de las líneas seleccionadas.
- **Margen bruto**: suma de neto menos costo del producto. No es utilidad empresarial neta: no incorpora gastos operativos ni impuestos.
- **Margen %**: suma de margen / suma de ventas netas; no se promedian márgenes individuales.
- **Pedidos**: recuento distinto de order_id, no de line_id.
- **Unidades**: suma de quantity.
- **Ticket medio**: ventas netas / pedidos únicos. Al filtrar categoría expresa ventas de esa categoría por pedido que la contiene.

## Calidad

El pipeline detecta cabeceras inesperadas y dimensiones duplicadas (detiene la carga), identificadores inválidos, referencias desconocidas, fechas y cantidades fuera de rango, precios y descuentos inválidos (cuarentena), líneas exactas repetidas (deduplicación) y líneas contradictorias (cuarentena de todas las versiones de un ID). Las ventas restantes de un pedido deben coincidir en fecha y tienda. Los límites son parte del contrato de entrada, no reglas universales.

Cada ejecución reconstruye la instantánea completa y confirma una sola transacción. Si falla la carga, se revierte. La exportación se hace después del commit y se reemplaza archivo a archivo; si esa fase falla, puede repetirse sin duplicar ventas.
