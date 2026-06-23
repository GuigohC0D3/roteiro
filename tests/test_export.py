"""Testes da exportação (.md / .xlsx / .pdf)."""
import os
import tempfile
import unittest

from planner import export
from planner.currency import FALLBACK_RATES_FROM_USD, Money
from planner.models import Plan, TripRequest


def _plan() -> Plan:
    req = TripRequest(
        origin="GRU", destination="Lisboa", depart_date="2026-09-10",
        return_date="2026-09-14", travelers=1, budget=9000, currency="BRL",
        style="medio", interests=["turismo", "gastronomia"])
    money = Money(FALLBACK_RATES_FROM_USD, base="USD")
    p = Plan(request=req, money=money)
    p.flight_cost, p.hotel_cost = 5000.0, 2000.0
    p.onground_cost, p.emergency, p.total_cost = 1500.0, 1275.0, 9775.0
    p.distance_km = 7929.0
    p.itinerary = [
        {"label": "Dia 1 — 10/09", "items": [
            {"name": "Torre de Belém", "kind": "atração", "rating": 5}]},
        {"label": "Dia 2 — 11/09", "items": []},
    ]
    return p


class FormatDetectTests(unittest.TestCase):
    def test_detects_extensions(self):
        self.assertEqual(export.export_path_format("a.xlsx"), "xlsx")
        self.assertEqual(export.export_path_format("a.PDF"), "pdf")
        self.assertEqual(export.export_path_format("a.md"), "md")
        self.assertEqual(export.export_path_format("a.txt"), "md")


class SaveReportTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def _path(self, name):
        return os.path.join(self.dir, name)

    def test_md_writes_text(self):
        out = self._path("r.md")
        export.save_report("# Olá", out)
        with open(out, encoding="utf-8") as f:
            self.assertEqual(f.read(), "# Olá")

    def test_xlsx_requires_plan(self):
        with self.assertRaises(export.ExportError):
            export.save_report("# x", self._path("r.xlsx"), plan=None)

    def test_xlsx_has_sheets(self):
        out = self._path("r.xlsx")
        export.save_report("ignored", out, plan=_plan())
        from openpyxl import load_workbook  # type: ignore[import-untyped]
        wb = load_workbook(out)
        self.assertEqual(wb.sheetnames, ["Resumo", "Financeiro", "Roteiro"])
        self.assertTrue(os.path.getsize(out) > 0)

    def test_pdf_is_valid(self):
        out = self._path("r.pdf")
        md = ("# ✈️ Roteiro Lisboa\n> **período** • 4 noites • ~7,929 km\n\n"
              "## 💰 Resumo\n- Voos: 5000 BRL\n| Item | Valor |\n|---|---|\n"
              "| Total | 9775 |\nTexto final.\n")
        export.save_report(md, out)
        with open(out, "rb") as f:
            self.assertEqual(f.read(5), b"%PDF-")

    def test_latin1_strips_emoji(self):
        self.assertEqual(export._latin1("Olá 🌍 mundo ✈️"), "Olá  mundo")


if __name__ == "__main__":
    unittest.main()
