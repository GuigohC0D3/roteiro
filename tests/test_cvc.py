"""Testes do provider de pacotes CVC — HTTP mockado, sem rede real.

Roda com: python -m unittest discover -s tests
"""
import json
import unittest
from unittest.mock import patch

from planner.http import HttpError
from planner.providers import cvc, cvc_browser


def _next_data_html(packages: list[dict]) -> str:
    payload = {"props": {"pageProps": {"search": {"packages": packages}}}}
    return ('<html><body>'
            '<script id="__NEXT_DATA__" type="application/json">'
            + json.dumps(payload)
            + '</script></body></html>')


class SearchPackagesTests(unittest.TestCase):
    def test_parses_packages_from_next_data(self):
        html = _next_data_html([
            {"title": "Maceió 7 noites", "hotelName": "Jatiúca",
             "nights": 7, "totalPrice": "R$ 3.499,90", "installments": 10,
             "installmentValue": 349.99, "board": "Café da manhã",
             "airline": "LATAM", "url": "/pacote/123"},
            {"title": "Maceió 5 noites", "totalPrice": 2899.0},
        ])
        with patch.object(cvc, "get_text", return_value=html):
            pkgs = cvc.search_packages("Maceió")

        self.assertEqual(len(pkgs), 2)
        # ordenado por preço crescente
        self.assertEqual(pkgs[0].title, "Maceió 5 noites")
        top = pkgs[1]
        self.assertEqual(top.hotel, "Jatiúca")
        self.assertEqual(top.nights, 7)
        self.assertEqual(top.installments, 10)
        self.assertAlmostEqual(top.total_price, 3499.90, places=2)
        self.assertEqual(top.url, "https://www.cvc.com.br/pacote/123")

    def test_returns_empty_when_blocked(self):
        with patch.object(cvc, "get_text", side_effect=HttpError(403, "blocked")):
            self.assertEqual(cvc.search_packages("Maceió"), [])

    def test_returns_empty_without_next_data(self):
        with patch.object(cvc, "get_text", return_value="<html>no data</html>"):
            self.assertEqual(cvc.search_packages("Maceió"), [])

    def test_skips_packages_without_price_or_title(self):
        html = _next_data_html([{"title": "Sem preço"}, {"totalPrice": 100}])
        with patch.object(cvc, "get_text", return_value=html):
            self.assertEqual(cvc.search_packages("X"), [])


class FormatTests(unittest.TestCase):
    def test_format_empty_shows_links(self):
        out = cvc.format_packages([], "Maceió")
        self.assertIn("CVC — Pacotes", out)
        self.assertIn("pacotes-turisticos/maceio", out)

    def test_format_lists_package_and_installments(self):
        pkg = cvc.CvcPackage(title="Maceió 7n", total_price=3499.9,
                             installments=10, installment_value=349.99,
                             nights=7, hotel="Jatiúca")
        out = cvc.format_packages([pkg], "Maceió")
        self.assertIn("Maceió 7n", out)
        self.assertIn("10x de", out)
        self.assertIn("R$ 3.499,90", out)


class BrowserTests(unittest.TestCase):
    def test_search_parses_rendered_html(self):
        html = _next_data_html([{"title": "Maceió 7n", "totalPrice": 3499.9}])
        with patch.object(cvc_browser, "render_html", return_value=html):
            pkgs = cvc_browser.search_packages("Maceió")
        self.assertEqual(len(pkgs), 1)
        self.assertEqual(pkgs[0].title, "Maceió 7n")

    def test_render_html_raises_when_playwright_missing(self):
        # Simula ausência do pacote playwright no import lazy.
        import builtins
        real_import = builtins.__import__

        def fake_import(name, *a, **k):
            if name.startswith("playwright"):
                raise ImportError("no playwright")
            return real_import(name, *a, **k)

        with patch.object(builtins, "__import__", side_effect=fake_import):
            with self.assertRaises(cvc_browser.BrowserUnavailable):
                cvc_browser.render_html("https://example.com")


if __name__ == "__main__":
    unittest.main()
