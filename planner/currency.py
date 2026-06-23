"""Conversão de moedas para qualquer par, com cotação ao vivo e fallback offline.

Cotações ao vivo via open.er-api.com (base configurável). Tudo via stdlib.
"""
from __future__ import annotations

from .http import HttpError, get_json

# Fallback offline (≈ junho/2026), base = USD.
FALLBACK_RATES_FROM_USD = {
    "USD": 1.0, "BRL": 5.15, "EUR": 0.92, "GBP": 0.79,
    "CAD": 1.36, "AUD": 1.50, "JPY": 156.0, "MXN": 18.2,
    "ARS": 900.0, "CLP": 940.0, "CHF": 0.90,
}


def fetch_live_rates(base: str = "USD") -> dict[str, float] | None:
    """Cotação ao vivo (1 `base` em cada moeda). None se falhar."""
    try:
        data = get_json(f"https://open.er-api.com/v6/latest/{base}", timeout=6)
    except HttpError:
        return None
    if data.get("result") == "success":
        return data.get("rates")
    return None


class Money:
    """Conversor genérico. `rates` = quanto vale 1 unidade da base em cada moeda."""

    def __init__(self, rates: dict[str, float], base: str = "USD"):
        self.r = rates
        self.base = base

    def has(self, currency: str) -> bool:
        return currency in self.r

    def convert(self, amount: float, frm: str, to: str) -> float:
        if frm == to:
            return amount
        # converte para a base, depois para o destino
        in_base = amount / self.r.get(frm, 1.0)
        return in_base * self.r.get(to, 1.0)

    def show(self, amount: float, currency: str, also: str = "BRL") -> str:
        """Formata mostrando o valor original e, se diferente, em `also`."""
        parts = [f"{amount:,.0f} {currency}"]
        if also and also != currency and self.has(also) and self.has(currency):
            parts.append(f"≈ {self.convert(amount, currency, also):,.2f} {also}")
        return " | ".join(parts)
