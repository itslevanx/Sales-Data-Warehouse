"""ETL transaccional de una instantánea; SQLite local o PostgreSQL."""
from __future__ import annotations
from collections import defaultdict
from datetime import date
import csv
import json
from pathlib import Path
import re
import sqlite3
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
IDENTIFIER = re.compile(r"^[A-Za-z0-9_-]+$")
PRODUCT_FIELDS = ["product_id", "product_name", "category", "list_price_cents", "unit_cost_cents"]
STORE_FIELDS = ["store_id", "store_name", "region", "channel"]
SALES_FIELDS = ["line_id", "order_id", "sale_date", "store_id", "product_id", "quantity",
                "unit_price_cents", "discount_pct", "unit_cost_cents"]
FACT_FIELDS = ["line_id", "order_id", "date_key", "product_id", "store_id", "quantity",
               "unit_price_cents", "discount_pct", "unit_cost_cents", "gross_cents",
               "discount_cents", "net_cents", "cost_cents", "margin_cents"]

def read_csv(path: Path, required: list[str]):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or set(reader.fieldnames) != set(required) or len(reader.fieldnames) != len(required):
            raise ValueError(f"Cabecera inesperada: {path.name}; se esperaba {required}")
        for n, row in enumerate(reader, 2):
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"CSV con número incorrecto de columnas: {path.name}:{n}")
            yield n, {key: value.strip() for key, value in row.items()}

def ident(value: str, max_len: int = 32) -> str:
    if not value or len(value) > max_len or not IDENTIFIER.fullmatch(value):
        raise ValueError("Identificador inválido")
    return value

def label(value: str, max_len=120) -> str:
    if not value or len(value) > max_len or value[0] in "=+-@":
        raise ValueError("Etiqueta inválida")
    return value

def integer(value: str, low: int, high: int, field: str) -> int:
    if not re.fullmatch(r"-?[0-9]+", value):
        raise ValueError(f"{field}: entero inválido")
    x = int(value)
    if not low <= x <= high:
        raise ValueError(f"{field}: fuera de rango")
    return x

def dimensions(folder: Path):
    products, stores = {}, {}
    for _, row in read_csv(folder / "products.csv", PRODUCT_FIELDS):
        pid = ident(row["product_id"])
        if pid in products:
            raise ValueError(f"Producto duplicado: {pid}")
        products[pid] = (pid, label(row["product_name"]), label(row["category"], 80),
                         integer(row["list_price_cents"], 1, 10_000_000, "precio"),
                         integer(row["unit_cost_cents"], 0, 10_000_000, "costo"))
    for _, row in read_csv(folder / "stores.csv", STORE_FIELDS):
        sid = ident(row["store_id"])
        if sid in stores:
            raise ValueError(f"Tienda duplicada: {sid}")
        stores[sid] = (sid, label(row["store_name"]), label(row["region"], 50), label(row["channel"], 50))
    if not products or not stores:
        raise ValueError("Las dimensiones de producto y tienda no pueden estar vacías")
    return products, stores

def transform(folder: Path):
    products, stores = dimensions(folder)
    groups, rejected = defaultdict(list), []
    input_rows = 0
    for number, row in read_csv(folder / "sales.csv", SALES_FIELDS):
        input_rows += 1
        groups[row["line_id"]].append((number, row))

    candidates, duplicates, conflicting = [], 0, 0
    for _, group in groups.items():
        if any(row != group[0][1] for _, row in group[1:]):
            conflicting += len(group)
            rejected.extend({"source_line": n, "line_id": row["line_id"], "reason": "ID de línea con datos contradictorios"} for n, row in group)
            continue
        duplicates += len(group) - 1
        number, row = group[0]
        try:
            lid, oid = ident(row["line_id"], 40), ident(row["order_id"])
            pid, sid = ident(row["product_id"]), ident(row["store_id"])
            if pid not in products or sid not in stores:
                raise ValueError("Producto o tienda desconocidos")
            dt = date.fromisoformat(row["sale_date"])
            if dt.isoformat() != row["sale_date"] or not 2000 <= dt.year <= 2100:
                raise ValueError("Fecha fuera de formato o rango")
            q = integer(row["quantity"], 1, 1000, "cantidad")
            price = integer(row["unit_price_cents"], 1, 10_000_000, "precio")
            pct = integer(row["discount_pct"], 0, 100, "descuento")
            cost = integer(row["unit_cost_cents"], 0, 10_000_000, "costo")
            gross = q * price
            discount = (gross * pct + 50) // 100  # redondeo half-up al céntimo
            net = gross - discount
            df = int(dt.strftime("%Y%m%d"))
            date_row = (df, dt.isoformat(), dt.year, (dt.month - 1)//3+1, dt.month, dt.strftime("%Y-%m"))
            fact_row = (lid, oid, df, pid, sid, q, price, pct, cost,
                        gross, discount, net, q * cost, net - q * cost)
            candidates.append((number, row, date_row, fact_row))
        except ValueError as e:
            rejected.append({"source_line": number, "line_id": row["line_id"], "reason": str(e)})

    order_keys = defaultdict(set)
    for _, row, _, _ in candidates:
        order_keys[row["order_id"]].add((row["sale_date"], row["store_id"]))
    dates, facts = {}, []
    for number, row, dr, fr in candidates:
        if len(order_keys[row["order_id"]]) != 1:
            rejected.append({"source_line": number, "line_id": row["line_id"], "reason": "Pedido con fecha/tienda contradictoria"})
            continue
        dates[dr[0]] = dr
        facts.append(fr)
    if not facts:
        raise ValueError("No hay ventas válidas; se conserva la instantánea previa")
    report = {"input_rows": input_rows, "accepted_rows": len(facts), "rejected_rows": len(rejected),
              "duplicate_rows": duplicates, "conflicting_rows": conflicting,
              "orders": len({row[1] for row in facts}), "products": len(products), "stores": len(stores)}
    assert input_rows == len(facts) + len(rejected) + duplicates
    return {
        "dim_product": (PRODUCT_FIELDS, sorted(products.values())),
        "dim_store": (STORE_FIELDS, sorted(stores.values())),
        "dim_date": (["date_key", "sale_date", "year", "quarter", "month", "month_label"], sorted(dates.values())),
        "fact_sales": (FACT_FIELDS, sorted(facts)),
    }, report, sorted(rejected, key=lambda x: x["source_line"])

def connect(sqlite_path: Path | None, dsn: str | None):
    if dsn:
        try:
            import psycopg
        except ImportError as e:
            raise RuntimeError("Instala requirements-postgres.txt para usar PostgreSQL") from e
        return psycopg.connect(dsn), True
    if sqlite_path is None:
        raise ValueError("Falta ruta SQLite")
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(sqlite_path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection, False

def load_snapshot(connection, tables, postgres=False):
    # Se ejecutan todas las sentencias y la sustitución bajo una sola transacción.
    # TRUNCATE no es necesario; DELETE mantiene un comportamiento compatible y seguro.
    schema = (ROOT / "sql/schema.sql").read_text("utf-8")
    if postgres:
        schema = schema.replace("CREATE VIEW IF NOT EXISTS", "CREATE OR REPLACE VIEW")
    token = "%s" if postgres else "?"
    try:
        cur = connection.cursor()
        if not postgres:
            cur.execute("BEGIN IMMEDIATE")
        for stmt in schema.split(";"):
            if stmt.strip():
                cur.execute(stmt)
        for table in ("fact_sales", "dim_store", "dim_product", "dim_date"):
            cur.execute(f"DELETE FROM {table}")
        for table, (fields, rows) in tables.items():
            placeholders = ",".join(token for _ in fields)
            cur.executemany(f"INSERT INTO {table} ({','.join(fields)}) VALUES ({placeholders})", rows)
        cur.execute("SELECT COUNT(*) FROM fact_sales")
        if cur.fetchone()[0] != len(tables["fact_sales"][1]):
            raise RuntimeError("Validación de carga incompleta")
        connection.commit()
    except Exception:
        connection.rollback()
        raise

def atomic_write(path: Path, content: str):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)

def export_snapshot(connection, folder: Path, dashboard: Path | None):
    folder.mkdir(parents=True, exist_ok=True)
    cur = connection.cursor()
    cur.execute("SELECT * FROM sales_flat ORDER BY line_id")
    keys = [col[0] for col in cur.description]
    rows = [dict(zip(keys, row)) for row in cur.fetchall()]
    amounts = {"gross_cents": "gross_pen", "discount_cents": "discount_pen", "net_cents": "net_pen",
               "cost_cents": "cost_pen", "margin_cents": "margin_pen"}
    flat_path = folder / "sales_powerbi.csv"
    tmp = flat_path.with_suffix(".csv.tmp")
    with tmp.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(keys + list(amounts.values()))
        for row in rows:
            writer.writerow([row[k] for k in keys] + [f"{row[k] / 100:.2f}" for k in amounts])
    tmp.replace(flat_path)
    for table in ("dim_date", "dim_product", "dim_store", "fact_sales"):
        cur.execute(f"SELECT * FROM {table} ORDER BY 1")
        p = folder / f"{table}.csv"
        with p.with_suffix(".csv.tmp").open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow([k[0] for k in cur.description])
            w.writerows(cur)
        p.with_suffix(".csv.tmp").replace(p)
    if dashboard is not None:
        dashboard.mkdir(parents=True, exist_ok=True)
        fields = ["order_id", "month_label", "product_name", "category", "store_name", "region",
                  "channel", "quantity", "net_cents", "margin_cents"]
        packed = {"fields": fields, "rows": [[r[k] for k in fields] for r in rows]}
        # Evitar tags interpretables al serializar datos en JavaScript externo.
        content = "window.SALES_DATA = " + json.dumps(packed, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c") + ";\n"
        atomic_write(dashboard / "data.js", content)
    return rows

def run(raw: Path, export: Path, sqlite_path: Path | None, dsn: str | None = None,
        dashboard: Path | None = None):
    tables, report, rejected = transform(raw)
    conn, pg = connect(sqlite_path, dsn)
    try:
        load_snapshot(conn, tables, pg)
        rows = export_snapshot(conn, export, dashboard)
    finally:
        conn.close()
    report["net_cents"] = sum(row["net_cents"] for row in rows)
    report["margin_cents"] = sum(row["margin_cents"] for row in rows)
    report["units"] = sum(row["quantity"] for row in rows)
    atomic_write(export / "quality.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    p = export / "rejected.csv"
    with p.with_suffix(".csv.tmp").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["source_line", "line_id", "reason"])
        w.writeheader()
        # Sanitizar para que abrir el fichero en una hoja de cálculo no ejecute fórmulas.
        for row in rejected:
            lid = row["line_id"]
            if lid and lid.startswith(("=", "+", "-", "@", "\t", "\r")):
                lid = "'" + lid
            w.writerow({**row, "line_id": lid})
    p.with_suffix(".csv.tmp").replace(p)
    return report
