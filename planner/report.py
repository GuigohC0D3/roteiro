"""Renderização do relatório de viagem em Markdown (qualquer destino)."""
from __future__ import annotations

from datetime import date

from .data import INTEREST_LABELS, SOURCES, STYLE_DAILY_USD
from .models import Plan


def _header(p: Plan, rates_live: bool) -> list[str]:
    r = p.request
    dest = p.dest_place.name if p.dest_place else r.destination.title()
    country = f", {p.dest_place.country}" if p.dest_place and p.dest_place.country else ""
    when = r.depart_date + (f" → {r.return_date}" if r.return_date else " (só ida)")
    src = "ao vivo" if rates_live else "offline (fallback)"
    interests = ", ".join(INTEREST_LABELS.get(i, i) for i in r.interests)
    dist = f" • ~{p.distance_km:,.0f} km" if p.distance_km else ""
    return [
        f"# ✈️ Roteiro {dest}{country}",
        f"> **{when}** • {r.days} dia(s)/{r.nights} noite(s) • "
        f"{r.travelers} viajante(s){dist}",
        f"> Estilo: **{r.style}** • Moeda: **{r.currency}** • Interesses: {interests}",
        f"> Cotação: **{src}**\n",
    ]


def _links_block(title: str, links: list[tuple[str, str]],
                 empty: str) -> list[str]:
    if not links:
        return [title, f"_{empty}_\n"]
    return [title] + [f"- [{name}]({url})" for name, url in links] + [""]


def _flights(p: Plan) -> list[str]:
    m, r = p.money, p.request
    L = ["## ✈️ Voos"]
    if not r.lodging_paid:
        L.append(f"- **Estimativa** ({r.travelers} pax, "
                 f"{'ida e volta' if r.return_date else 'só ida'}): "
                 f"{m.show(p.flight_cost, r.currency)}")
    L.append("- Buscar preço ao vivo:")
    L += [f"  - [{name}]({url})" for name, url in p.flight_links] or \
         ["  - _origem/destino não resolvidos._"]
    return L + [""]


def _hotels(p: Plan) -> list[str]:
    m, r = p.money, p.request
    L = ["## 🏨 Hotéis"]
    if not r.lodging_paid:
        L.append(f"- **Estimativa** ({r.nights} noites, estilo {r.style}): "
                 f"{m.show(p.hotel_cost, r.currency)}")
    L.append("- Buscar hospedagem:")
    L += [f"  - [{name}]({url})" for name, url in p.hotel_links] or \
         ["  - _informe data de volta para gerar os links._"]
    return L + [""]


def _finance(p: Plan) -> list[str]:
    m, r = p.money, p.request
    cur = r.currency
    L = ["## 💰 Resumo Financeiro",
         f"- Orçamento informado: **{m.show(r.budget, cur)}**"]
    if not r.lodging_paid:
        L += [f"- Voos (estimado): {m.show(p.flight_cost, cur)}",
              f"- Hotel (estimado): {m.show(p.hotel_cost, cur)}"]
    else:
        L.append("- Voos/hospedagem: **já pagos** (fora do orçamento)")
    L += [
        f"- Gasto em solo ({r.days} dias × {r.travelers} pax): "
        f"{m.show(p.onground_cost, cur)}",
        f"- Reserva de emergência (15%): {m.show(p.emergency, cur)}",
        f"- **Total estimado: {m.show(p.total_cost, cur)}**",
    ]
    saldo = r.budget - p.total_cost
    verdict = "sobra ✅" if saldo >= 0 else "estourou ❌"
    L.append(f"- Saldo vs. orçamento: **{m.show(saldo, cur)}** ({verdict})\n")
    d = STYLE_DAILY_USD[r.style]
    L.append(f"> Gasto diário/pessoa ({r.style}): comida {d['food']} + "
             f"transporte {d['transport']} + atividades {d['activities']} USD "
             f"≈ {m.convert(sum(d.values()), 'USD', cur):,.0f} {cur}/dia.")
    L.append("> ⚠️ Voos e hotéis são **estimativas** — confira o valor real nos "
             "links acima.\n")
    return L


def _itinerary(p: Plan) -> list[str]:
    L = ["## 🗺️ Roteiro Dia a Dia"]
    if not p.attractions:
        L.append("_Nenhuma atração carregada para este destino._\n")
        return L
    for day in p.itinerary:
        L.append(f"\n### {day['label']}")
        if not day["items"]:
            L.append("- Dia livre.")
            continue
        L += ["| Local | Categoria | Relevância |", "|-------|-----------|------------|"]
        for it in day["items"]:
            L.append(f"| {it['name']} | {it['kind']} | "
                     f"{'⭐' * min(it['rating'], 5)} |")
    return L


def _notes(p: Plan) -> list[str]:
    L: list[str] = []
    if p.notes:
        L += ["\n## ⚠️ Observações"] + [f"- {n}" for n in p.notes]
    L += ["\n## 📚 Fontes"] + [f"- {s}" for s in SOURCES]
    L.append(f"\n_Gerado em {date.today().isoformat()}._")
    return L


def render(p: Plan, rates_live: bool) -> str:
    sections = (
        _header(p, rates_live) + _flights(p) + _hotels(p)
        + _finance(p) + _itinerary(p) + _notes(p)
    )
    return "\n".join(sections)
