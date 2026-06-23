"""Atrações turísticas via Overpass API (OpenStreetMap) — sem chave de API.

Docs: https://wiki.openstreetmap.org/wiki/Overpass_API
"""
from __future__ import annotations

from dataclasses import dataclass

from ..http import HttpError, post_form

_ENDPOINT = "https://overpass-api.de/api/interpreter"
_USER_AGENT = "roteiro-trip-planner/1.0 (+https://github.com/local/roteiro)"

# Interesses → tags OSM agrupadas por chave (key: [values]).
INTEREST_TAGS = {
    "turismo": {"tourism": ["attraction", "viewpoint", "theme_park"]},
    "natureza": {"leisure": ["park", "garden"], "natural": ["beach"],
                 "tourism": ["zoo"]},
    "museus": {"tourism": ["museum", "gallery"]},
    "gastronomia": {"amenity": ["marketplace"]},
    "historia": {"historic": ["castle", "monument", "memorial"],
                 "tourism": ["attraction"]},
}


# Tags do OSM que indicam notoriedade (quanto mais, mais famoso o local).
_NOTABILITY_TAGS = ("wikidata", "wikipedia", "wikimedia_commons", "image",
                    "heritage", "website", "wikipedia:en")


@dataclass
class Attraction:
    name: str
    kind: str
    rating: int          # 1..5 (exibição)
    score: int = 0       # interno: nº de sinais de notoriedade (ordenação)
    lat: float = 0.0
    lon: float = 0.0


def _build_query(lat: float, lon: float, interests: list[str],
                 radius_m: int) -> str:
    # Agrupa valores por chave OSM → regex alternation (1 cláusula por chave).
    merged: dict[str, set[str]] = {}
    for i in interests:
        for key, values in INTEREST_TAGS.get(i, {}).items():
            merged.setdefault(key, set()).update(values)
    merged = merged or {"tourism": {"attraction"}}
    clauses = ""
    for key, vals in merged.items():
        val = "|".join(sorted(vals))
        flt = f'["{key}"~"^({val})$"]["name"]'
        clauses += (f'node{flt}(around:{radius_m},{lat},{lon});'
                    f'way{flt}(around:{radius_m},{lat},{lon});')
    return f"[out:json][timeout:60];({clauses});out center 60;"


def top_attractions(lat: float, lon: float, interests: list[str],
                    limit: int = 20, radius_m: int = 12000) -> list[Attraction]:
    """Atrações relevantes em torno de (lat, lon) para os interesses dados."""
    if not (lat or lon):
        return []
    query = _build_query(lat, lon, interests, radius_m)
    try:
        data = post_form(_ENDPOINT, {"data": query},
                         headers={"User-Agent": _USER_AGENT}, timeout=40)
    except HttpError:
        return []

    seen: set[str] = set()
    out: list[Attraction] = []
    for el in data.get("elements", []):
        tags = el.get("tags", {})
        name = (tags.get("name") or "").strip()
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())
        signals = sum(t in tags for t in _NOTABILITY_TAGS)
        if tags.get("tourism") == "attraction":
            signals += 1            # pontos icônicos ganham leve prioridade
        center = el.get("center", {})
        out.append(Attraction(
            name=name,
            kind=_label(tags),
            rating=min(2 + signals, 5),
            score=signals,
            lat=float(el.get("lat", center.get("lat", lat))),
            lon=float(el.get("lon", center.get("lon", lon))),
        ))
    out.sort(key=lambda a: a.score, reverse=True)
    return out[:limit]


def _label(tags: dict) -> str:
    for key in ("tourism", "historic", "leisure", "natural", "amenity"):
        if key in tags:
            return str(tags[key]).replace("_", " ")
    return "atração"
