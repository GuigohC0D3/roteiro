#!/usr/bin/env python3
"""
Toronto Trip Planner — ponto de entrada.

Gera um relatório financeiro + roteiro personalizado para uma viagem a Toronto
(julho), com base em duração (dias/semanas/meses/anos), orçamento, moeda,
estilo de viagem e interesses. A lógica vive no pacote `planner/`.

Uso:
    python toronto_planner.py                       # modo interativo
    python toronto_planner.py --duration 3 --unit meses --budget 15000 \
        --currency CAD --style medio --lodging-paid --out roteiro.md
"""
import sys

from planner.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
