"""Deep-links de busca (voos/hotéis) e estimativas heurísticas de preço.

Sem chamadas externas: monta URLs prontas para o usuário ver o preço ao vivo
e calcula uma faixa aproximada por distância/estilo.
"""
from __future__ import annotations

from math import asin, cos, radians, sin, sqrt
from urllib.parse import quote, urlencode

from .data import (
    FLIGHT_BASE_USD, FLIGHT_PER_KM_USD, FLIGHT_ROUNDTRIP_MULT,
    FLIGHT_STYLE_MULT, HOTEL_NIGHT_USD,
)
from .providers.geo import Place


# ---------------------------------------------------------------------------
# Distância e estimativas (USD)
# ---------------------------------------------------------------------------
def haversine_km(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
    r = 6371.0
    dlat, dlon = radians(b_lat - a_lat), radians(b_lon - a_lon)
    h = (sin(dlat / 2) ** 2
         + cos(radians(a_lat)) * cos(radians(b_lat)) * sin(dlon / 2) ** 2)
    return 2 * r * asin(sqrt(h))


def estimate_flight_usd(dist_km: float, round_trip: bool, style: str) -> float:
    base = FLIGHT_BASE_USD + dist_km * FLIGHT_PER_KM_USD
    if round_trip:
        base *= FLIGHT_ROUNDTRIP_MULT
    return round(base * FLIGHT_STYLE_MULT.get(style, 1.0))


def estimate_hotel_usd(nights: int, travelers: int, style: str) -> float:
    rooms = max(1, (travelers + 1) // 2)   # ~2 hóspedes por quarto
    return HOTEL_NIGHT_USD.get(style, 110) * max(nights, 0) * rooms


# ---------------------------------------------------------------------------
# Deep-links
# ---------------------------------------------------------------------------
def flight_links(origin: Place, dest: Place, depart: str, ret: str,
                 adults: int) -> list[tuple[str, str]]:
    o_name, d_name = origin.name, dest.name
    links: list[tuple[str, str]] = []

    # Google Flights aceita busca em texto livre
    q = f"voos de {o_name} para {d_name} em {depart}"
    if ret:
        q += f" voltando {ret}"
    links.append(("Google Flights",
                  "https://www.google.com/travel/flights?" + urlencode({"q": q})))

    # Skyscanner / Kayak exigem código IATA
    if origin.iata and dest.iata:
        o, d = origin.iata.lower(), dest.iata.lower()
        sky_dep, sky_ret = _yymmdd(depart), _yymmdd(ret)
        sky = f"https://www.skyscanner.com.br/transporte/passagens-aereas/{o}/{d}/{sky_dep}/"
        if sky_ret:
            sky += f"{sky_ret}/"
        links.append(("Skyscanner", sky + f"?adults={adults}"))

        kayak = f"https://www.kayak.com.br/flights/{origin.iata}-{dest.iata}/{depart}"
        if ret:
            kayak += f"/{ret}"
        links.append(("Kayak", kayak + "?sort=price_a"))
    return links


def hotel_links(dest: Place, checkin: str, checkout: str,
                adults: int) -> list[tuple[str, str]]:
    city = dest.name
    booking = "https://www.booking.com/searchresults.html?" + urlencode({
        "ss": city, "checkin": checkin, "checkout": checkout,
        "group_adults": adults, "no_rooms": max(1, (adults + 1) // 2),
    })
    airbnb = (f"https://www.airbnb.com.br/s/{quote(city)}/homes?"
              + urlencode({"checkin": checkin, "checkout": checkout,
                           "adults": adults}))
    ghotels = ("https://www.google.com/travel/search?"
               + urlencode({"q": f"hotéis em {city}"}))
    return [("Booking.com", booking), ("Airbnb", airbnb),
            ("Google Hotels", ghotels)]


def _yymmdd(iso: str) -> str:
    """2026-08-01 → 260801 (formato do Skyscanner)."""
    return iso[2:].replace("-", "") if iso else ""
