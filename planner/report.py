"""Renderização do relatório em Markdown."""
from __future__ import annotations

from datetime import date

from .data import (
    ATTRACTIONS, CITYPASS_COVERS, CITYPASS_PRICE, FOOD_BUDGET, HST, TIP,
    TRANSPORT_DAILY, SOURCES, WEATHER_JULY,
)
from .models import Plan
from .planning import estimate_total


def _header(p: Plan, rates_live: bool) -> list[str]:
    pr = p.profile
    title_dur = pr.duration_label or f"{pr.days} dias"
    src = "ao vivo" if rates_live else "offline (fallback)"
    return [
        f"# 🍁 Roteiro Toronto — {title_dur} (julho/{date.today().year})\n",
        f"> Estilo: **{pr.style}** • Moeda: **{pr.currency}** • "
        f"Interesses: {', '.join(pr.interests)}",
        f"> Hospedagem/passagens pagas: **{'Sim' if pr.lodging_paid else 'Não'}** "
        f"• Cotação: **{src}**\n",
    ]


def _exchange(p: Plan) -> list[str]:
    m = p.money
    return [
        "## 💱 Cotações",
        f"- 1 CAD = R$ {m.convert(1,'CAD','BRL'):.2f} = US$ {m.convert(1,'CAD','USD'):.3f}",
        f"- 1 USD = R$ {m.convert(1,'USD','BRL'):.2f}\n",
    ]


def _finance(p: Plan) -> list[str]:
    m, pr = p.money, p.profile
    L = [
        "## 💰 Resumo Financeiro",
        f"- Disponível: **{m.show(pr.budget, pr.currency)}**",
        f"- Reserva de emergência (15%): {m.show(p.emergency_cad, 'CAD')}",
        f"- Para gastos: {m.show(p.spendable_cad, 'CAD')}",
        f"- Orçamento diário ({pr.style}): {p.daily_min:.0f}–{p.daily_max:.0f} CAD/dia "
        f"(R$ {m.convert(p.daily_min,'CAD','BRL'):.0f}–"
        f"{m.convert(p.daily_max,'CAD','BRL'):.0f})\n",
    ]
    est = estimate_total(p)
    L += ["### Estimativa total da viagem",
          "| Cenário | CAD | BRL | % do orçamento |",
          "|---------|-----|-----|----------------|"]
    for k, lbl in [("min", "Mínimo"), ("avg", "Médio"), ("max", "Máximo")]:
        v = est[k]
        pct = v / p.budget_cad * 100 if p.budget_cad else 0
        flag = " ⚠️" if pct > 100 else ""
        L.append(f"| {lbl} | {v:,.0f} | R$ {m.convert(v,'CAD','BRL'):,.0f} | {pct:.0f}%{flag} |")
    saldo = p.budget_cad - est["avg"]
    L.append(f"\n**Saldo após gasto médio: {m.show(saldo, 'CAD')}** "
             f"({'sobra ✅' if saldo >= 0 else 'estourou ❌'})\n")
    return L


def _periods(p: Plan) -> list[str]:
    """Quebra por período — útil para estadias longas (semanas/meses/anos)."""
    if p.profile.days <= 14:
        return []
    m, pr = p.money, p.profile
    per_day = p.spendable_cad / pr.days
    L = ["### Orçamento disponível por período",
         "| Período | Verba disponível (CAD) | Em BRL |",
         "|---------|------------------------|--------|"]
    for label, mult in [("Por dia", 1), ("Por semana", 7), ("Por mês", 30)]:
        if mult <= pr.days:
            v = per_day * mult
            L.append(f"| {label} | {v:,.0f} | R$ {m.convert(v,'CAD','BRL'):,.0f} |")
    need = FOOD_BUDGET[pr.style][0] + TRANSPORT_DAILY[pr.style]
    verdict = ("suficiente ✅" if per_day >= need
               else f"APERTADO ❌ (mínimo ~{need} CAD/dia no estilo {pr.style})")
    L.append(f"\n> Verba média de **{per_day:,.0f} CAD/dia** — {verdict}\n")
    return L


def _itinerary(p: Plan) -> list[str]:
    pr = p.profile
    L = ["## 🗺️ Roteiro Dia a Dia"]
    if p.use_citypass:
        L.append(f"> 💡 **CityPASS recomendado** ({CITYPASS_PRICE} CAD) — cobre suas "
                 f"atrações principais com ~38% de economia.\n")
    if pr.days > 14:
        L.append("> Estadia longa: abaixo está o **roteiro-destaque de 14 dias** "
                 "(faça nos fins de semana/folgas). Repita parques, mercados e cafés "
                 "favoritos no restante do período e explore eventos sazonais.\n")
    citypass_names = {ATTRACTIONS[k]["name"] for k in CITYPASS_COVERS}
    for day in p.itinerary:
        L.append(f"\n### {day['label']}")
        if not day["items"]:
            L.append("- Dia livre: compras, cafés, repetir favoritos ou descanso.")
            continue
        L += ["| Horário | Local | Tempo | Custo (CAD) | Avaliação |",
              "|---------|-------|-------|-------------|-----------|"]
        h = 9
        for it in day["items"]:
            if it["kind"] == "trip":
                L.append(f"| 08:00 | {it['name']} | dia todo | {it['price']} | "
                         f"⭐{it['rating']} |")
            else:
                if p.use_citypass and it["name"] in citypass_names:
                    price = "incluso (CityPASS)"
                else:
                    price = f"{it['price']}" if it["price"] else "grátis"
                dur = it.get("hours", 1.5)
                L.append(f"| {h:02d}:00 | {it['name']} | {dur:.1f}h | {price} | "
                         f"⭐{it['rating']} |")
                h = min(h + int(dur) + 1, 21)
    return L


def _weather() -> list[str]:
    w = WEATHER_JULY
    L = ["\n## 🌤️ Clima em Julho",
         f"- Temperatura: **{w['high_c']}°C / {w['low_c']}°C** • "
         f"Chuva: ~{w['rain_days']} dias ({w['rain_mm']}mm) • Sol: {w['sun_hours']}h/dia",
         "- Levar na mala:"]
    L += [f"  - {item}" for item in w["pack"]]
    return L


def _tips(p: Plan) -> list[str]:
    L = ["\n## 🚨 Alertas e Dicas",
         f"- Preços **não incluem HST {int(HST*100)}% nem gorjeta ~{int(TIP*100)}%** — orce a mais.",
         "- Use **PRESTO + TTC** (3,35 CAD/viagem) e **UP Express** (9,25 CAD) no aeroporto.",
         "- Compre ingressos online com antecedência (preço sobe na bilheteria).",
         "- Ottawa/Montreal: trate como pernoite, não bate-volta (4–5h cada trecho)."]
    if p.profile.lodging_paid:
        L.append("- Confirme com a agência se o **seguro viagem** já está incluso no intercâmbio.")
    L.append("- Confira o câmbio no dia (variou R$ 3,56–4,11/CAD no último ano).")
    L.append("\n## 📚 Fontes (junho/2026)")
    L += [f"- {s}" for s in SOURCES]
    return L


def render(p: Plan, rates_live: bool) -> str:
    sections = (
        _header(p, rates_live) + _exchange(p) + _finance(p) + _periods(p)
        + _itinerary(p) + _weather() + _tips(p)
    )
    return "\n".join(sections)
