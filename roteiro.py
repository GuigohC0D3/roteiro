#!/usr/bin/env python3
"""
Roteiro — planejador de viagens para qualquer destino.

Gera roteiro pronto com lugares para visitar (OpenStreetMap), links de busca
de voos/hotéis e resumo financeiro com câmbio ao vivo. Sem chaves de API.

Uso:
    python roteiro.py                                   # modo interativo
    python roteiro.py --from GRU --to Paris --depart 2026-08-01 \
        --nights 5 --budget 12000 --currency BRL --style medio --out roteiro.md

IA local (Ollama — instale e rode `ollama pull qwen2.5:3b`):
    python roteiro.py --prompt "Paris em agosto, 5 noites, curto museus, R$12mil"
    python roteiro.py --from GRU --to Roma --depart 2026-09-10 --nights 4 \
        --budget 9000 --ai                              # roteiro real + narrativa
    python roteiro.py --ai-full --prompt "mochilão de 10 dias pela Tailândia"
"""
import sys

from planner.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
