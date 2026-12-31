"""Interfaz: python -m warehouse generate | run | demo."""
import argparse
import json
import os
from pathlib import Path
from .pipeline import ROOT, run
from .synthetic import generate

def main():
    parser = argparse.ArgumentParser(description="Warehouse de ventas 100% local")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("generate", "run", "demo"):
        p = sub.add_parser(name)
        p.add_argument("--raw", type=Path, default=ROOT / "data/raw")
        if name in ("generate", "demo"):
            p.add_argument("--orders", type=int, default=2400)
            p.add_argument("--seed", type=int, default=2027)
        if name in ("run", "demo"):
            p.add_argument("--export", type=Path, default=ROOT / "data/export")
            p.add_argument("--sqlite", type=Path, default=ROOT / "data/warehouse.sqlite3")
            p.add_argument("--dsn-env", default="WAREHOUSE_DSN", help="Variable de entorno con DSN PostgreSQL; si no existe, SQLite")
            p.add_argument("--dashboard", type=Path, default=ROOT / "dashboard")
    args = parser.parse_args()
    if args.command in ("generate", "demo"):
        print(f"Filas de entrada generadas: {generate(args.raw, args.orders, args.seed)}")
    if args.command in ("run", "demo"):
        print(json.dumps(run(args.raw, args.export, args.sqlite, os.environ.get(args.dsn_env), args.dashboard), indent=2))

if __name__ == "__main__":
    main()
