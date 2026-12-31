-- Ventas, rentabilidad y clientes (pedidos únicos, no líneas).
SELECT SUM(net_cents)/100.0 AS ventas_pen,
       SUM(margin_cents)/100.0 AS margen_pen,
       100.0 * SUM(margin_cents)/NULLIF(SUM(net_cents), 0) AS margen_pct,
       COUNT(DISTINCT order_id) AS pedidos,
       SUM(quantity) AS unidades,
       SUM(net_cents)/100.0/NULLIF(COUNT(DISTINCT order_id), 0) AS ticket_promedio_pen
FROM sales_flat;

-- Evolución mensualmente, comparación de ventas netas con mes anterior.
WITH monthly AS (
    SELECT month_label, SUM(net_cents) AS net_cents, SUM(margin_cents) AS margin_cents
    FROM sales_flat GROUP BY month_label
)
SELECT month_label, net_cents / 100.0 AS ventas_pen, margin_cents / 100.0 AS margen_pen,
       100.0 * (net_cents - LAG(net_cents) OVER (ORDER BY month_label))
       / NULLIF(LAG(net_cents) OVER (ORDER BY month_label), 0) AS crecimiento_pct
FROM monthly ORDER BY month_label;

-- Rentabilidad por canal y categoría.
SELECT channel, category, SUM(net_cents)/100.0 AS ventas_pen,
       100.0 * SUM(margin_cents)/NULLIF(SUM(net_cents), 0) AS margen_pct
FROM sales_flat GROUP BY channel, category ORDER BY ventas_pen DESC;

-- Top productos por facturación.
SELECT product_id, product_name, SUM(net_cents)/100.0 AS ventas_pen, SUM(quantity) AS unidades
FROM sales_flat GROUP BY product_id, product_name ORDER BY ventas_pen DESC LIMIT 5;
