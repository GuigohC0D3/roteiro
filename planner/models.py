"""Estruturas de dados: pedido de viagem e plano calculado."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from .currency import Money
from .providers.attractions import Attraction
from .providers.geo import Place


@dataclass
class TripRequest:
    """Entradas do usuário para qualquer destino."""
    origin: str
    destination: str
    depart_date: str            # ISO (YYYY-MM-DD)
    return_date: str            # ISO; "" se só ida
    travelers: int
    budget: float
    currency: str
    style: str                  # economico | medio | luxo
    interests: list[str]
    lodging_paid: bool = False  # passagens/hospedagem já pagas (não orçar)

    @property
    def nights(self) -> int:
        if not self.return_date:
            return 0
        d0 = date.fromisoformat(self.depart_date)
        d1 = date.fromisoformat(self.return_date)
        return max(0, (d1 - d0).days)

    @property
    def days(self) -> int:
        return max(1, self.nights or 1)


@dataclass
class Plan:
    """Resultado pronto para renderização."""
    request: TripRequest
    money: Money
    origin_place: Place | None = None
    dest_place: Place | None = None
    attractions: list[Attraction] = field(default_factory=list)
    itinerary: list[dict] = field(default_factory=list)
    distance_km: float = 0.0
    flight_links: list[tuple[str, str]] = field(default_factory=list)
    hotel_links: list[tuple[str, str]] = field(default_factory=list)
    # custos estimados (na moeda do usuário)
    flight_cost: float = 0.0
    hotel_cost: float = 0.0
    daily_cost: float = 0.0
    onground_cost: float = 0.0
    emergency: float = 0.0
    total_cost: float = 0.0
    notes: list[str] = field(default_factory=list)
