"""Generador de fuentes reproducibles, sin datos personales ni servicios externos."""
from datetime import date, timedelta
import csv
from pathlib import Path
import random

PRODUCTS = [
    ("P01", "Auriculares", "Electrónica", 10990, 5500),
    ("P02", "Teclado", "Electrónica", 15990, 8700),
    ("P03", "Monitor", "Electrónica", 59990, 38000),
    ("P04", "Mouse", "Electrónica", 6990, 3100),
    ("P05", "Mochila", "Accesorios", 8990, 3700),
    ("P06", "Soporte laptop", "Accesorios", 7990, 4100),
    ("P07", "Cable USB-C", "Accesorios", 3990, 1400),
    ("P08", "Lámpara", "Hogar", 11990, 5500),
    ("P09", "Organizador", "Hogar", 4990, 1800),
    ("P10", "Silla", "Hogar", 32990, 21700),
    ("P11", "Botella", "Hogar", 4490, 1700),
    ("P12", "Libreta", "Oficina", 2490, 900),
    ("P13", "Set de bolígrafos", "Oficina", 3490, 1250),
    ("P14", "Calculadora", "Oficina", 5990, 2900),
]
STORES = [
    ("S01", "Lima centro", "Lima", "Tienda"),
    ("S02", "Lima norte", "Lima", "Tienda"),
    ("S03", "Lima online", "Lima", "Online"),
    ("S04", "Arequipa", "Sur", "Tienda"),
    ("S05", "Cusco online", "Sur", "Online"),
    ("S06", "Trujillo", "Norte", "Tienda"),
    ("S07", "Chiclayo online", "Norte", "Online"),
]
FIELDS = ["line_id", "order_id", "sale_date", "store_id", "product_id",
          "quantity", "unit_price_cents", "discount_pct", "unit_cost_cents"]

def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(fields)
        writer.writerows(rows)

def generate(folder: Path, orders: int = 2400, seed: int = 2027):
    if not 1 <= orders <= 100_000:
        raise ValueError("orders debe estar entre 1 y 100000")
    r = random.Random(seed)
    write_csv(folder / "products.csv",
              ["product_id", "product_name", "category", "list_price_cents", "unit_cost_cents"],
              PRODUCTS)
    write_csv(folder / "stores.csv", ["store_id", "store_name", "region", "channel"], STORES)
    rows = []
    for order in range(1, orders + 1):
        # El peso crece suavemente hacia fines de año, con estacionalidad.
        month = r.choices(range(1, 13), [8, 7, 8, 8, 8, 9, 9, 10, 9, 10, 12, 15])[0]
        dt = date(2026, month, r.randint(1, 28))
        store = r.choices(STORES, [16, 14, 22, 10, 9, 13, 16])[0]
        oid = f"O{order:06}"
        for line, prod in enumerate(r.sample(PRODUCTS, r.choices([1, 2, 3, 4], [48, 34, 13, 5])[0]), 1):
            pid, _, _, price, cost = prod
            discount = r.choices([0, 5, 10, 15, 20], [44, 22, 18, 11, 5])[0]
            qty = r.choices([1, 2, 3, 4, 5], [55, 25, 12, 6, 2])[0]
            rows.append((f"{oid}-{line}", oid, dt.isoformat(), store[0], pid,
                         qty, price, discount, cost))
    # Casos de calidad deliberados: 3 repeticiones exactas + 3 filas inválidas.
    rows.extend(rows[:3])
    rows.extend([
        ("BAD-1", "BAD-1", "2026-04-02", "S01", "P02", 0, 10000, 5, 5000),
        ("BAD-2", "BAD-2", "fecha-invalida", "S01", "P03", 1, 10000, 0, 5000),
        ("BAD-3", "BAD-3", "2026-11-02", "S99", "P01", 1, 10000, 0, 5000),
    ])
    r.shuffle(rows)
    write_csv(folder / "sales.csv", FIELDS, rows)
    return len(rows)

