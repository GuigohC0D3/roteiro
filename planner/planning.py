"""Orquestra os providers (OpenStreetMap) e monta o plano para qualquer destino."""
from __future__ import annotations

from datetime import date, timedelta

from . import booking
from .currency import Money
from .data import ATTRACTIONS_PER_DAY, EMERGENCY_PCT, STYLE_DAILY_USD
from .models import Plan, TripRequest
from .providers import attractions as attr_provider
from .providers import geo


def resolve_dates(depart: str, return_date: str | None,
                  nights: int | None) -> tuple[str, str]:
    """Garante datas ISO; se faltar volta, calcula a partir de `nights`."""
    d0 = date.fromisoformat(depart)
    if return_date:
        return depart, return_date
    if nights and nights > 0:
        return depart, (d0 + timedelta(days=nights)).isoformat()
    return depart, ""


def _build_itinerary(req: TripRequest, attractions: list) -> list[dict]:
    per_day = ATTRACTIONS_PER_DAY.get(req.style, 3)
    days: list[dict] = []
    idx = 0
    for d in range(req.days):
        day_date = date.fromisoformat(req.depart_date) + timedelta(days=d)
        items = attractions[idx: idx + per_day]
        idx += per_day
        days.append({
            "label": f"Dia {d + 1} — {day_date.strftime('%d/%m')}",
            "items": [{"name": a.name, "kind": a.kind, "rating": a.rating}
                      for a in items],
        })
        if idx >= len(attractions) and attractions:
            idx = 0  # repete favoritos em estadias longas
    return days


def build_plan(req: TripRequest, money: Money) -> Plan:
    p = Plan(request=req, money=money)

    p.origin_place = geo.resolve_place(req.origin)
    p.dest_place = geo.resolve_place(req.destination)
    if not p.origin_place:
        p.notes.append(f"⚠️ Não consegui localizar a origem '{req.origin}'.")
    if not p.dest_place:
        p.notes.append(f"⚠️ Não consegui localizar o destino '{req.destination}'.")

    # Atrações (Overpass)
    if p.dest_place:
        try:
            p.attractions = attr_provider.top_attractions(
                p.dest_place.lat, p.dest_place.lon, req.interests,
                limit=req.days * 3 + 4)
        except Exception as e:
            p.notes.append(f"⚠️ Busca de atrações falhou: {e}")
        if not p.attractions:
            p.notes.append("ℹ️ Nenhuma atração encontrada no raio — tente outro destino.")

    # Links de busca (voos/hotéis)
    if p.origin_place and p.dest_place:
        p.flight_links = booking.flight_links(
            p.origin_place, p.dest_place, req.depart_date, req.return_date,
            req.travelers)
    if p.dest_place and req.return_date:
        p.hotel_links = booking.hotel_links(
            p.dest_place, req.depart_date, req.return_date, req.travelers)

    p.itinerary = _build_itinerary(req, p.attractions)
    _compute_costs(p, req, money)
    return p


def _compute_costs(p: Plan, req: TripRequest, money: Money) -> None:
    cur = req.currency

    if p.origin_place and p.dest_place:
        p.distance_km = booking.haversine_km(
            p.origin_place.lat, p.origin_place.lon,
            p.dest_place.lat, p.dest_place.lon)

    if not req.lodging_paid:
        flight_usd = booking.estimate_flight_usd(
            p.distance_km, bool(req.return_date), req.style) * req.travelers
        p.flight_cost = money.convert(flight_usd, "USD", cur)
        hotel_usd = booking.estimate_hotel_usd(req.nights, req.travelers, req.style)
        p.hotel_cost = money.convert(hotel_usd, "USD", cur)

    daily_usd = sum(STYLE_DAILY_USD[req.style].values())
    p.daily_cost = money.convert(daily_usd, "USD", cur) * req.travelers
    p.onground_cost = p.daily_cost * req.days

    subtotal = p.flight_cost + p.hotel_cost + p.onground_cost
    p.emergency = subtotal * EMERGENCY_PCT
    p.total_cost = subtotal + p.emergency
