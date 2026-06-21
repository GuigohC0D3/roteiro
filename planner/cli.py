"""Interface de linha de comando e modo interativo."""
from __future__ import annotations

import argparse
import sys

from .currency import FALLBACK_RATES_FROM_CAD, Money, fetch_live_rates
from .data import DURATION_UNITS, VALID_CURRENCIES, VALID_INTERESTS, VALID_STYLES
from .models import Profile
from .planning import build_plan, resolve_duration
from .prompts import ask_float, ask_int, choose, choose_multi
from .report import render


def interactive() -> Profile:
    print("=" * 50)
    print("   🍁  TORONTO TRIP PLANNER  🍁")
    print("=" * 50)

    unit = choose("Quanto tempo você vai ficar?", [
        ("dias", "Dias"), ("semanas", "Semanas"),
        ("meses", "Meses"), ("anos", "Anos"),
    ], default=1)
    amount = ask_int(f"Quantos(as) {unit}", 7 if unit == "dias" else 1)
    days, dur_label = resolve_duration(amount, unit)
    print(f"  → Total: {dur_label}")

    budget = ask_float("\nQual o orçamento total (somente número)", 6000)
    currency = choose("Em qual moeda é esse orçamento?", [
        ("CAD", "Dólar Canadense (CAD)"),
        ("BRL", "Real (BRL)"),
        ("USD", "Dólar Americano (USD)"),
    ], default=1)
    style = choose("Qual o estilo de viagem?", [
        ("economico", "Econômico — hostel, transporte público, comida barata"),
        ("medio", "Médio — equilíbrio entre custo e conforto"),
        ("luxo", "Luxo — experiências premium, alta gastronomia"),
    ], default=2)
    interests = choose_multi("O que você gosta de fazer? (escolha vários)", [
        ("turismo", "Turismo tradicional (CN Tower, Casa Loma...)"),
        ("natureza", "Natureza & bate-volta (Islands, High Park, Niagara)"),
        ("museus", "Museus & cultura (ROM, AGO)"),
        ("gastronomia", "Gastronomia & vida noturna (mercados, bares)"),
    ])
    lodging = choose("Hospedagem e passagens já estão pagas?", [
        ("nao", "Não — incluir no planejamento"),
        ("sim", "Sim — intercâmbio/pacote (não contar no orçamento)"),
    ], default=1) == "sim"

    return Profile(days, budget, currency, style,
                   interests or list(VALID_INTERESTS), lodging, dur_label)


def _build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Gerador de roteiro para Toronto.")
    ap.add_argument("--days", type=int)
    ap.add_argument("--duration", type=int, help="Quantidade (use com --unit)")
    ap.add_argument("--unit", choices=sorted(DURATION_UNITS), default="dias")
    ap.add_argument("--budget", type=float)
    ap.add_argument("--currency", choices=sorted(VALID_CURRENCIES), default="CAD")
    ap.add_argument("--style", choices=sorted(VALID_STYLES), default="medio")
    ap.add_argument("--interests", default="turismo,natureza,museus,gastronomia")
    ap.add_argument("--lodging-paid", action="store_true")
    ap.add_argument("--out", help="Salvar relatório em arquivo .md")
    ap.add_argument("--no-live", action="store_true", help="Não buscar cotação online")
    return ap


def main(argv: list[str]) -> int:
    args = _build_arg_parser().parse_args(argv)

    # Sem duração/orçamento na linha de comando → modo interativo.
    if (args.days is None and args.duration is None) or args.budget is None:
        profile = interactive()
    else:
        if args.duration is not None:
            days, dur_label = resolve_duration(args.duration, args.unit)
        else:
            days, dur_label = args.days, f"{args.days} dias"
        interests = [i.strip().lower() for i in args.interests.split(",")
                     if i.strip() in VALID_INTERESTS]
        profile = Profile(days, args.budget, args.currency, args.style,
                          interests or list(VALID_INTERESTS), args.lodging_paid, dur_label)

    if profile.days < 1:
        print("Duração deve ser de pelo menos 1 dia.", file=sys.stderr)
        return 1

    rates = None if args.no_live else fetch_live_rates()
    money = Money(rates or FALLBACK_RATES_FROM_CAD)
    plan = build_plan(profile, money)
    report = render(plan, rates_live=rates is not None)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"Relatório salvo em {args.out}")
    else:
        print(report)
    return 0
