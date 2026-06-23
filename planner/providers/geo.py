"""Geocoding via Nominatim (OpenStreetMap) — sem chave de API.

Política de uso: máx. 1 req/s e User-Agent identificável.
Docs: https://nominatim.org/release-docs/latest/api/Search/
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from ..data import CITY_IATA
from ..http import HttpError, get_json

_USER_AGENT = "roteiro-trip-planner/1.0 (+https://github.com/local/roteiro)"
_IATA_RE = re.compile(r"^[A-Za-z]{3}$")


@dataclass
class Place:
    name: str
    lat: float
    lon: float
    country: str = ""
    iata: str = ""        # preenchido via CITY_IATA ou input direto


def _iata_for(query: str, city_name: str) -> str:
    q = query.strip()
    if _IATA_RE.match(q):           # usuário digitou um código IATA direto
        return q.upper()
    for key in (query.lower().strip(), city_name.lower().strip()):
        if key in CITY_IATA:
            return CITY_IATA[key]
    return ""


def resolve_place(query: str) -> Place | None:
    """Resolve um texto (cidade ou IATA) em coordenadas + país + IATA."""
    # Código IATA puro (ex.: GRU) confunde a busca textual → procura o aeroporto.
    search = f"{query} airport" if _IATA_RE.match(query.strip()) else query
    try:
        data = get_json(
            "https://nominatim.openstreetmap.org/search",
            {"q": search, "format": "jsonv2", "limit": 1, "addressdetails": 1},
            headers={"User-Agent": _USER_AGENT}, timeout=10)
    except HttpError:
        return None
    if not isinstance(data, list) or not data:
        return None
    item = data[0]
    city = (item.get("name") or item.get("display_name", "").split(",")[0]
            or query)
    addr = item.get("address", {})
    return Place(
        name=city,
        lat=float(item["lat"]),
        lon=float(item["lon"]),
        country=addr.get("country", ""),
        iata=_iata_for(query, city),
    )
