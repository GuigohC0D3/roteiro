"""Estruturas de dados: perfil do viajante e plano calculado."""
from __future__ import annotations

from dataclasses import dataclass, field

from .currency import Money


@dataclass
class Profile:
    """Entradas do usuário."""
    days: int                      # total de dias (já convertido)
    budget: float
    currency: str
    style: str
    interests: list[str]
    lodging_paid: bool = False
    duration_label: str = ""       # ex.: "3 meses (90 dias)"


@dataclass
class Plan:
    """Resultado do cálculo, pronto para renderização."""
    profile: Profile
    money: Money
    budget_cad: float = 0.0
    emergency_cad: float = 0.0
    spendable_cad: float = 0.0
    daily_min: float = 0.0
    daily_max: float = 0.0
    use_citypass: bool = False
    attractions_cost: float = 0.0
    trips_cost: float = 0.0
    itinerary: list = field(default_factory=list)
