"""Coleta de pacotes da CVC via navegador real (Playwright).

A CVC bloqueia HTTP simples (403, anti-bot). Renderizando a página num Chromium
de verdade o JavaScript executa e os pacotes aparecem no DOM/__NEXT_DATA__.

Dependência opcional — instale só se quiser este modo:
    pip install playwright
    python -m playwright install chromium
"""
from __future__ import annotations

from . import cvc
from .cvc import CvcPackage


class BrowserUnavailable(RuntimeError):
    """Playwright não instalado ou navegador indisponível."""


_INSTALL_HINT = (
    "Playwright não está instalado. Para usar o modo navegador:\n"
    "    pip install playwright\n"
    "    python -m playwright install chromium"
)

_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def render_html(url: str, timeout_ms: int = 45000) -> str:
    """Abre a URL num Chromium headless e devolve o HTML renderizado."""
    try:
        from playwright.sync_api import (  # type: ignore[import-not-found]
            TimeoutError as PWTimeout, sync_playwright)
    except ImportError as e:
        raise BrowserUnavailable(_INSTALL_HINT) from e

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_context(
                user_agent=_UA, locale="pt-BR").new_page()
            try:
                page.goto(url, wait_until="networkidle", timeout=timeout_ms)
                # Espera os cards de pacote (ou segue com o que houver).
                try:
                    page.wait_for_selector(
                        "[data-testid*='package'], [class*='package'], "
                        "script#__NEXT_DATA__", timeout=timeout_ms)
                except PWTimeout:
                    pass
                return page.content()
            finally:
                browser.close()
    except BrowserUnavailable:
        raise
    except Exception as e:  # falha de launch/navegação
        raise BrowserUnavailable(f"Falha ao abrir o navegador: {e}") from e


def search_packages(destination: str, limit: int = 8) -> list[CvcPackage]:
    """Busca pacotes completos da CVC renderizando a página num navegador."""
    if not destination:
        return []
    html = render_html(cvc.search_url(destination))
    return cvc.parse_html(html, destination, limit)
