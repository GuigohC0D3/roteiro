"""Toronto Trip Planner — pacote de planejamento de viagem a Toronto.

Gera um relatório financeiro + roteiro personalizado (dias/semanas/meses/anos),
com cotação ao vivo e fallback offline. Somente biblioteca padrão.
"""
from .models import Profile, Plan
from .planning import build_plan, estimate_total, resolve_duration
from .report import render
from .currency import Money, fetch_live_rates, FALLBACK_RATES_FROM_CAD

__all__ = [
    "Profile", "Plan", "build_plan", "estimate_total", "resolve_duration",
    "render", "Money", "fetch_live_rates", "FALLBACK_RATES_FROM_CAD",
]
