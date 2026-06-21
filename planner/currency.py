"""Conversão de moedas (CAD/BRL/USD) com cotação ao vivo e fallback offline."""
from __future__ import annotations

import json
import urllib.request

# Fallback offline (junho/2026). Base = CAD.
FALLBACK_RATES_FROM_CAD = {"CAD": 1.0, "BRL": 3.64, "USD": 0.706}


def fetch_live_rates() -> dict[str, float] | None:
    """Tenta buscar cotação ao vivo (CAD como base). Retorna None se falhar."""
    try:
        url = "https://open.er-api.com/v6/latest/CAD"
        with urllib.request.urlopen(url, timeout=6) as resp:
            data = json.loads(resp.read().decode())
        if data.get("result") == "success":
            r = data["rates"]
            return {"CAD": 1.0, "BRL": r["BRL"], "USD": r["USD"]}
    except Exception:
        pass
    return None


class Money:
    """Conversor entre CAD, BRL e USD usando taxas com base em CAD."""

    def __init__(self, rates_from_cad: dict[str, float]):
        self.r = rates_from_cad  # quanto vale 1 CAD em cada moeda

    def convert(self, amount: float, frm: str, to: str) -> float:
        amount_in_cad = amount / self.r[frm]
        return amount_in_cad * self.r[to]

    def show(self, amount: float, currency: str) -> str:
        """Formata um valor mostrando original, CAD e BRL."""
        cad = self.convert(amount, currency, "CAD")
        brl = self.convert(amount, currency, "BRL")
        parts = [f"{amount:,.0f} {currency}"]
        if currency != "CAD":
            parts.append(f"≈ {cad:,.0f} CAD")
        parts.append(f"≈ R$ {brl:,.2f}")
        return " | ".join(parts)
