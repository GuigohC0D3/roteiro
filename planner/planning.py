"""Lógica de cálculo: duração, montagem do plano e estimativas de custo."""
from __future__ import annotations

from .currency import Money
from .data import (
    ATTRACTIONS, CITYPASS_COVERS, CITYPASS_PRICE, DAY_TRIPS, DURATION_UNITS,
    EMERGENCY_PCT, FOOD_BUDGET, ITINERARY_TEMPLATE, TRANSPORT_DAILY,
)
from .models import Plan, Profile


def resolve_duration(amount: int, unit: str) -> tuple[int, str]:
    """Converte (quantidade, unidade) em (total_dias, rótulo)."""
    days = max(1, int(round(amount * DURATION_UNITS[unit])))
    label = f"{amount} {unit}" + (f" ({days} dias)" if unit != "dias" else "")
    return days, label


def build_plan(profile: Profile, money: Money) -> Plan:
    p = Plan(profile=profile, money=money)
    p.budget_cad = money.convert(profile.budget, profile.currency, "CAD")
    p.emergency_cad = p.budget_cad * EMERGENCY_PCT
    p.spendable_cad = p.budget_cad - p.emergency_cad

    food_min, food_max = FOOD_BUDGET[profile.style]
    trans = TRANSPORT_DAILY[profile.style]
    p.daily_min = food_min + trans
    p.daily_max = food_max + trans + 50  # +extras/atração no teto

    # Monta itinerário conforme os dias (limitado ao template de 14 dias)
    chosen_trips: set[str] = set()
    paid_attr: set[str] = set()
    for label, keys in ITINERARY_TEMPLATE[: profile.days]:
        day = {"label": label, "items": []}
        for key in keys:
            if key.startswith("__"):
                trip_key = key.strip("_")
                trip = DAY_TRIPS[trip_key]
                day["items"].append({"name": trip["name"], "price": trip["price"],
                                     "rating": trip["rating"], "kind": "trip"})
                chosen_trips.add(trip_key)
            else:
                a = ATTRACTIONS[key]
                day["items"].append({"name": a["name"], "price": a["price"],
                                     "rating": a["rating"], "hours": a["hours"],
                                     "kind": "attraction"})
                if a["price"] > 0:
                    paid_attr.add(key)
        p.itinerary.append(day)

    # CityPASS compensa se 3+ atrações cobertas forem visitadas
    covered = paid_attr & CITYPASS_COVERS
    avulso = sum(ATTRACTIONS[k]["price"] for k in covered)
    p.use_citypass = len(covered) >= 3 and CITYPASS_PRICE < avulso
    extra_attr = sum(ATTRACTIONS[k]["price"] for k in paid_attr - CITYPASS_COVERS)
    p.attractions_cost = (CITYPASS_PRICE if p.use_citypass else avulso) + extra_attr
    p.trips_cost = sum(DAY_TRIPS[k]["price"] for k in chosen_trips)
    return p


def estimate_total(p: Plan) -> dict[str, float]:
    """Estimativa mín/médio/máx em CAD para a viagem inteira."""
    d = p.profile.days
    food_min, food_max = FOOD_BUDGET[p.profile.style]
    trans = TRANSPORT_DAILY[p.profile.style]
    food_avg = (food_min + food_max) / 2
    fixed = p.attractions_cost + p.trips_cost
    return {
        "min": d * (food_min + trans) + fixed * 0.8,
        "avg": d * (food_avg + trans) + fixed,
        "max": d * (food_max + trans + 40) + fixed * 1.2,
    }
