"""Pacotes completos da CVC (aéreo + hotel) — best-effort, sem chave de API.

A CVC não publica API. O site é um app Next.js, então tentamos extrair os
pacotes do JSON embutido (`__NEXT_DATA__`/`application/json`) na página de busca.
Se o acesso for bloqueado (a CVC usa proteção anti-bot e costuma responder 403),
devolvemos lista vazia e a CLI exibe o link direto para o usuário ver os pacotes.

Docs do consumidor: https://www.cvc.com.br/pacotes/search
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from urllib.parse import quote

from ..http import HttpError, get_text

_BASE = "https://www.cvc.com.br"
_SEARCH = f"{_BASE}/pacotes/search"

# Cabeçalhos de navegador — aumenta a chance de a CVC servir a página.
_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/124.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
}

# Bloco JSON do Next.js dentro do HTML.
_NEXT_DATA_RE = re.compile(
    r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
    re.DOTALL)

# Campos onde a CVC costuma guardar os pacotes / preços (tolerante a variações).
_PKG_KEYS = ("packages", "pacotes", "results", "items", "offers", "produtos")
_PRICE_KEYS = ("totalPrice", "price", "valorTotal", "amount", "total", "preco")
_INSTALL_KEYS = ("installmentValue", "valorParcela", "parcela", "perInstallment")


@dataclass
class CvcPackage:
    title: str
    destination: str = ""
    nights: int = 0
    hotel: str = ""
    board: str = ""              # regime: café, all inclusive, etc.
    airline: str = ""
    depart_date: str = ""
    total_price: float = 0.0
    installments: int = 0
    installment_value: float = 0.0
    currency: str = "BRL"
    url: str = ""
    includes: list[str] = field(default_factory=list)


def _slug(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", norm.lower()).strip("-")


def search_link(destination: str) -> tuple[str, str]:
    """Link direto para o usuário ver os pacotes completos no site da CVC."""
    slug = _slug(destination)
    return ("CVC — Pacotes", f"{_BASE}/pacotes-turisticos/{slug}")


def google_link(destination: str) -> tuple[str, str]:
    q = f"pacote {destination} site:cvc.com.br"
    return ("CVC via Google", f"https://www.google.com/search?q={quote(q)}")


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------
def _num(value) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        s = re.sub(r"[^\d,.-]", "", value).replace(".", "").replace(",", ".")
        try:
            return float(s)
        except ValueError:
            return 0.0
    return 0.0


def _first(d: dict, keys: tuple[str, ...]):
    for k in keys:
        if k in d and d[k] not in (None, "", 0):
            return d[k]
    return None


def _walk_packages(node, found: list[dict]) -> None:
    """Procura recursivamente listas de pacotes dentro do JSON do Next.js."""
    if isinstance(node, dict):
        for key, val in node.items():
            if key in _PKG_KEYS and isinstance(val, list) and val \
                    and isinstance(val[0], dict):
                found.extend(v for v in val if isinstance(v, dict))
            else:
                _walk_packages(val, found)
    elif isinstance(node, list):
        for item in node:
            _walk_packages(item, found)


def _to_package(raw: dict, destination: str) -> CvcPackage | None:
    title = (raw.get("title") or raw.get("name") or raw.get("titulo")
             or raw.get("hotelName") or "").strip()
    price = _num(_first(raw, _PRICE_KEYS))
    if not title or not price:
        return None
    inst_val = _num(_first(raw, _INSTALL_KEYS))
    installments = int(raw.get("installments") or raw.get("parcelas") or 0)
    nights = int(raw.get("nights") or raw.get("noites") or raw.get("los") or 0)
    return CvcPackage(
        title=title,
        destination=raw.get("destination") or raw.get("destino") or destination,
        nights=nights,
        hotel=raw.get("hotelName") or raw.get("hotel") or "",
        board=raw.get("board") or raw.get("regime") or raw.get("mealPlan") or "",
        airline=raw.get("airline") or raw.get("companhia") or "",
        depart_date=raw.get("departureDate") or raw.get("dataIda") or "",
        total_price=price,
        installments=installments,
        installment_value=inst_val,
        url=(_BASE + raw["url"]) if str(raw.get("url", "")).startswith("/")
            else raw.get("url", ""),
        includes=[s for s in (raw.get("includes") or raw.get("inclui") or [])
                  if isinstance(s, str)],
    )


def parse_html(html: str, destination: str, limit: int = 8) -> list[CvcPackage]:
    """Extrai pacotes do HTML (bloco __NEXT_DATA__). Vazio se não houver dados."""
    m = _NEXT_DATA_RE.search(html or "")
    if not m:
        return []
    try:
        data = json.loads(m.group(1))
    except json.JSONDecodeError:
        return []

    raws: list[dict] = []
    _walk_packages(data, raws)

    out: list[CvcPackage] = []
    seen: set[str] = set()
    for raw in raws:
        pkg = _to_package(raw, destination)
        if pkg and pkg.title.lower() not in seen:
            seen.add(pkg.title.lower())
            out.append(pkg)
    out.sort(key=lambda p: p.total_price)
    return out[:limit]


def search_url(destination: str) -> str:
    """URL de busca de pacotes para um destino."""
    return f"{_SEARCH}?termo={quote(destination)}"


def search_packages(destination: str, limit: int = 8) -> list[CvcPackage]:
    """Tenta extrair pacotes via HTTP simples. Vazio se bloqueado/sem dados."""
    if not destination:
        return []
    try:
        html = get_text(_SEARCH, {"termo": destination},
                        headers=_HEADERS, timeout=15)
    except HttpError:
        return []
    return parse_html(html, destination, limit)


# ---------------------------------------------------------------------------
# Saída no terminal
# ---------------------------------------------------------------------------
def _brl(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def format_packages(packages: list[CvcPackage], destination: str) -> str:
    """Renderiza os pacotes completos como texto para o terminal."""
    link_name, link_url = search_link(destination)
    g_name, g_url = google_link(destination)

    head = ["", "=" * 60, f"  📦  PACOTES CVC — {destination.upper()}", "=" * 60]
    if not packages:
        head += [
            "",
            "  Não foi possível ler os pacotes automaticamente",
            "  (a CVC bloqueia acesso automatizado). Veja direto no site:",
            "",
            f"  🔗 {link_name}: {link_url}",
            f"  🔗 {g_name}: {g_url}",
            "=" * 60, "",
        ]
        return "\n".join(head)

    body: list[str] = [""]
    for i, p in enumerate(packages, 1):
        body.append(f"  {i}. {p.title}")
        meta = []
        if p.nights:
            meta.append(f"{p.nights} noites")
        if p.hotel:
            meta.append(f"🏨 {p.hotel}")
        if p.board:
            meta.append(f"🍽️ {p.board}")
        if p.airline:
            meta.append(f"✈️ {p.airline}")
        if p.depart_date:
            meta.append(f"📅 {p.depart_date}")
        if meta:
            body.append("     " + " · ".join(meta))
        if p.includes:
            body.append("     Inclui: " + ", ".join(p.includes[:5]))
        price = f"     💰 {_brl(p.total_price)}"
        if p.installments and p.installment_value:
            price += f"  ({p.installments}x de {_brl(p.installment_value)})"
        body.append(price)
        if p.url:
            body.append(f"     🔗 {p.url}")
        body.append("")

    body += [f"  Mais pacotes: {link_url}", "=" * 60, ""]
    return "\n".join(head + body)
