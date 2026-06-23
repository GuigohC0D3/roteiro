"""Interface de linha de comando e modo interativo (qualquer destino)."""
from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta

from . import ai
from .currency import FALLBACK_RATES_FROM_USD, Money, fetch_live_rates
from .data import (
    INTEREST_LABELS, VALID_CURRENCIES, VALID_INTERESTS, VALID_STYLES,
)
from .export import ExportError, export_path_format, save_report
from .models import Plan, TripRequest
from .planning import build_plan, resolve_dates
from .prompts import ask, ask_int, choose, choose_multi
from .providers import cvc
from .report import render


def req_from_prompt(text: str, model: str | None = None) -> TripRequest:
    """Texto livre → TripRequest, via IA local (Ollama)."""
    data = ai.parse_request(text, model=model)
    depart, return_date = resolve_dates(data["depart_date"], None, data["nights"])
    return TripRequest(
        origin=data["origin"], destination=data["destination"],
        depart_date=depart, return_date=return_date,
        travelers=data["travelers"], budget=data["budget"],
        currency=data["currency"], style=data["style"],
        interests=data["interests"], lodging_paid=data["lodging_paid"])


def interactive(model: str | None = None) -> TripRequest:
    print("=" * 52)
    print("   ✈️   ROTEIRO — PLANEJADOR DE VIAGENS   🌍")
    print("=" * 52)

    if ai.available():
        free = ask("\n💬 Descreva sua viagem em uma frase (Enter para o modo guiado)", "")
        if free:
            print("⏳ Interpretando com IA local...", file=sys.stderr)
            try:
                return req_from_prompt(free, model)
            except ai.AIUnavailable as e:
                print(f"  ✗ IA falhou ({e}). Seguindo no modo guiado.", file=sys.stderr)

    origin = ask("\nDe onde você parte? (cidade ou código IATA, ex.: GRU)", "GRU")
    destination = ask("Para onde quer ir? (cidade ou IATA, ex.: Paris)", "Paris")

    default_dep = (date.today() + timedelta(days=30)).isoformat()
    depart = ask("Data de ida (YYYY-MM-DD)", default_dep)
    nights = ask_int("Quantas noites", 5, lo=0)
    _, return_date = resolve_dates(depart, None, nights)

    travelers = ask_int("Quantos viajantes", 1, lo=1, hi=9)
    budget = float(ask("Orçamento total (só número)", "8000").replace(",", "."))
    currency = choose("Em qual moeda é o orçamento?",
                      [(c, c) for c in VALID_CURRENCIES], default=1)
    style = choose("Estilo de viagem?", [
        ("economico", "Econômico — hostel, transporte público, comida barata"),
        ("medio", "Médio — equilíbrio entre custo e conforto"),
        ("luxo", "Luxo — experiências premium, alta gastronomia"),
    ], default=2)
    interests = choose_multi("O que você gosta? (escolha vários)",
                             [(i, INTEREST_LABELS[i]) for i in VALID_INTERESTS])
    lodging = choose("Passagens e hospedagem já estão pagas?", [
        ("nao", "Não — incluir no orçamento"),
        ("sim", "Sim — pacote/intercâmbio (não orçar)"),
    ], default=1) == "sim"

    return TripRequest(
        origin=origin, destination=destination, depart_date=depart,
        return_date=return_date, travelers=travelers, budget=budget,
        currency=currency, style=style,
        interests=interests or list(VALID_INTERESTS), lodging_paid=lodging)


def _build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Gerador de roteiro de viagem.")
    ap.add_argument("--from", dest="origin", help="Origem (cidade ou IATA)")
    ap.add_argument("--to", dest="destination", help="Destino (cidade ou IATA)")
    ap.add_argument("--depart", help="Data de ida (YYYY-MM-DD)")
    ap.add_argument("--return", dest="return_date", help="Data de volta (YYYY-MM-DD)")
    ap.add_argument("--nights", type=int, help="Noites (se não usar --return)")
    ap.add_argument("--travelers", type=int, default=1)
    ap.add_argument("--budget", type=float)
    ap.add_argument("--currency", choices=VALID_CURRENCIES, default="BRL")
    ap.add_argument("--style", choices=VALID_STYLES, default="medio")
    ap.add_argument("--interests", default=",".join(VALID_INTERESTS))
    ap.add_argument("--lodging-paid", action="store_true")
    ap.add_argument("--out", help="Salvar relatório: .md (padrão), .pdf ou .xlsx")
    ap.add_argument("--no-live", action="store_true", help="Não buscar câmbio online")
    ap.add_argument("--prompt", help="Pedido em texto livre (IA local extrai os campos)")
    ap.add_argument("--ai", action="store_true",
                    help="Enriquecer o roteiro real com narrativa da IA local")
    ap.add_argument("--ai-full", action="store_true",
                    help="Gerar o roteiro inteiro só pela IA (sem OSM/câmbio)")
    ap.add_argument("--model", help="Modelo do Ollama (default: env OLLAMA_MODEL ou qwen2.5:3b)")
    ap.add_argument("--cvc", action="store_true",
                    help="Buscar e exibir pacotes completos da CVC no terminal")
    ap.add_argument("--cvc-dest",
                    help="Destino dos pacotes CVC (default: --to)")
    ap.add_argument("--cvc-browser", action="store_true",
                    help="Coletar pacotes da CVC via navegador real (Playwright)")
    return ap


def _save_or_print(text: str, out: str | None, plan: Plan | None = None) -> None:
    if not out:
        print(text)
        return
    try:
        save_report(text, out, plan)
    except ExportError as e:
        print(f"✗ {e}", file=sys.stderr)
        print(text)
        return
    icon = {"xlsx": "📊", "pdf": "📄"}.get(export_path_format(out), "📝")
    print(f"{icon} Relatório salvo em {out}")


def _show_cvc(dest: str, use_browser: bool = False) -> None:
    if use_browser:
        from .providers import cvc_browser
        print("\n⏳ Abrindo navegador para coletar pacotes da CVC...",
              file=sys.stderr)
        try:
            packages = cvc_browser.search_packages(dest)
        except cvc_browser.BrowserUnavailable as e:
            print(f"  ✗ {e}", file=sys.stderr)
            packages = []
    else:
        print("\n⏳ Buscando pacotes completos na CVC...", file=sys.stderr)
        packages = cvc.search_packages(dest)
    print(cvc.format_packages(packages, dest))


def main(argv: list[str]) -> int:
    args = _build_arg_parser().parse_args(argv)
    want_cvc = args.cvc or args.cvc_browser

    # Modo só-CVC: lista pacotes sem montar o roteiro inteiro.
    if want_cvc and not (args.prompt or args.budget or args.ai_full):
        dest = args.cvc_dest or args.destination or ask("Destino dos pacotes CVC", "")
        if dest:
            _show_cvc(dest, args.cvc_browser)
        return 0

    # Roteiro 100% pela IA — não usa OSM/câmbio.
    if args.ai_full:
        text = args.prompt or ask("Descreva a viagem que você quer")
        print("\n⏳ Gerando roteiro com IA local...", file=sys.stderr)
        try:
            _save_or_print(ai.generate_full(text, args.model), args.out)
        except ai.AIUnavailable as e:
            print(f"✗ {e}", file=sys.stderr)
            return 2
        return 0

    if args.prompt:
        print("\n⏳ Interpretando pedido com IA local...", file=sys.stderr)
        try:
            req = req_from_prompt(args.prompt, args.model)
        except ai.AIUnavailable as e:
            print(f"✗ {e}", file=sys.stderr)
            return 2
    elif not (args.origin and args.destination and args.depart and args.budget):
        req = interactive(args.model)
    else:
        depart, return_date = resolve_dates(
            args.depart, args.return_date, args.nights)
        interests = [i.strip().lower() for i in args.interests.split(",")
                     if i.strip() in VALID_INTERESTS]
        req = TripRequest(
            origin=args.origin, destination=args.destination,
            depart_date=depart, return_date=return_date,
            travelers=args.travelers, budget=args.budget,
            currency=args.currency, style=args.style,
            interests=interests or list(VALID_INTERESTS),
            lodging_paid=args.lodging_paid)

    rates = None if args.no_live else fetch_live_rates("USD")
    money = Money(rates or FALLBACK_RATES_FROM_USD, base="USD")

    print("\n⏳ Buscando voos, hotéis e atrações...", file=sys.stderr)
    plan = build_plan(req, money)
    report = render(plan, rates_live=rates is not None)

    if args.ai and plan.itinerary:
        print("⏳ Escrevendo narrativa com IA local...", file=sys.stderr)
        try:
            report += "\n\n## ✨ Narrativa da Viagem\n\n" + ai.narrate(plan, args.model)
        except ai.AIUnavailable as e:
            print(f"  ✗ Narrativa pulada ({e}).", file=sys.stderr)

    _save_or_print(report, args.out, plan)

    if want_cvc:
        _show_cvc(args.cvc_dest or req.destination, args.cvc_browser)
    return 0
