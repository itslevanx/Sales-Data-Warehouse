import csv
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from warehouse.pipeline import connect, load_snapshot, run, transform
from warehouse.synthetic import generate

class TestWarehouse(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)
        self.raw = self.folder / "raw"
        self.exports = self.folder / "exports"
        self.db = self.folder / "warehouse.sqlite3"
        self.dashboard = self.folder / "dashboard"
        generate(self.raw, orders=100)

    def tearDown(self):
        self.tmp.cleanup()

    def pipeline(self):
        return run(self.raw, self.exports, self.db, dashboard=self.dashboard)

    def test_quality_and_financial_reconciliation(self):
        report = self.pipeline()
        self.assertEqual(report["rejected_rows"], 3)
        self.assertEqual(report["duplicate_rows"], 3)
        self.assertEqual(report["orders"], 100)
        self.assertEqual(report["input_rows"], report["accepted_rows"] + 6)
        with sqlite3.connect(self.db) as con:
            q = con.execute("SELECT COUNT(*), COUNT(DISTINCT order_id), SUM(net_cents), "
                            "SUM(margin_cents), SUM(quantity) FROM sales_flat").fetchone()
            self.assertEqual(q, (report["accepted_rows"], report["orders"], report["net_cents"],
                                 report["margin_cents"], report["units"]))
            self.assertEqual(con.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(con.execute("SELECT COUNT(*) FROM fact_sales WHERE gross_cents - discount_cents <> net_cents "
                            "OR margin_cents <> net_cents - cost_cents").fetchone()[0], 0)
        with (self.exports / "sales_powerbi.csv").open() as fp:
            self.assertEqual(len(list(csv.DictReader(fp))), report["accepted_rows"])
        self.assertTrue((self.dashboard / "data.js").read_text().startswith("window.SALES_DATA = "))

    def test_idempotent_snapshot_and_rebuild(self):
        r1 = self.pipeline()
        csv1 = (self.exports / "sales_powerbi.csv").read_bytes()
        r2 = self.pipeline()
        self.assertEqual(r1, r2)
        self.assertEqual(csv1, (self.exports / "sales_powerbi.csv").read_bytes())
        generate(self.raw, orders=50, seed=5)
        self.assertEqual(self.pipeline()["orders"], 50)
        with sqlite3.connect(self.db) as con:
            self.assertEqual(con.execute("SELECT COUNT(DISTINCT order_id) FROM fact_sales").fetchone()[0], 50)

    def test_conflicting_line_ids_are_quarantined(self):
        path = self.raw / "sales.csv"
        with path.open() as f:
            lines = list(csv.DictReader(f))
        original = next(x for x in lines if x["line_id"].startswith("O"))
        clone = {**original, "quantity": "999"}
        lines.append(clone)
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(lines[0])); w.writeheader(); w.writerows(lines)
        tables, report, rejected = transform(self.raw)
        self.assertGreaterEqual(report["conflicting_rows"], 2)
        self.assertFalse(any(r[0] == original["line_id"] for r in tables["fact_sales"][1]))
        self.assertTrue(any("contradictorios" in x["reason"] for x in rejected))

    def test_order_date_mismatch(self):
        p = self.raw / "sales.csv"
        with p.open() as f:
            rows = list(csv.DictReader(f))
        original = next(x for x in rows if x["line_id"].startswith("O"))
        rows.append({**original, "line_id":"TEST999", "sale_date":"2025-12-15"})
        with p.open("w", newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        tables, _, rejected=transform(self.raw)
        self.assertFalse(any(row[1]==original["order_id"] for row in tables["fact_sales"][1]))
        self.assertTrue(any("fecha/tienda" in r["reason"] for r in rejected))

    def test_failed_load_preserves_previous_snapshot(self):
        report = self.pipeline()
        tables, _, _ = transform(self.raw)
        facts = tables["fact_sales"][1]
        broken = list(facts[0]); broken[-1] += 1
        tables["fact_sales"] = (tables["fact_sales"][0], [tuple(broken)])
        con, pg = connect(self.db, None)
        try:
            with self.assertRaises(sqlite3.IntegrityError):
                load_snapshot(con, tables, pg)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0], report["accepted_rows"])
        finally:
            con.close()

    def test_analytics_sql(self):
        report = self.pipeline()
        path=Path(__file__).resolve().parents[1]/"sql/analytics.sql"
        with sqlite3.connect(self.db) as con:
            # Los comentarios no contienen punto y coma.
            queries=[s for s in path.read_text().split(";") if "SELECT" in s]
            results=[con.execute(query).fetchall() for query in queries]
            self.assertAlmostEqual(results[0][0][0], report["net_cents"]/100)
            self.assertEqual(results[0][0][3], report["orders"])
            self.assertEqual(len(results[-1]), 5)

if __name__ == "__main__":
    unittest.main()
