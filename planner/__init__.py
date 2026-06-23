"""Roteiro — planejador de viagens para qualquer destino.

Geocoding e atrações via OpenStreetMap, links de busca prontos para voos/hotéis
e resumo financeiro com câmbio ao vivo. Sem chaves de API, sem dependências.
"""
from .currency import FALLBACK_RATES_FROM_USD, Money, fetch_live_rates
from .models import Plan, TripRequest
from .planning import build_plan, resolve_dates
from .report import render

__all__ = [
    "TripRequest", "Plan", "build_plan", "resolve_dates", "render",
    "Money", "fetch_live_rates", "FALLBACK_RATES_FROM_USD",
]
