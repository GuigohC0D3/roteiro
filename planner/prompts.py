"""Helpers de entrada no terminal: perguntas validadas e menus numerados."""
from __future__ import annotations


def ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    return input(f"{prompt}{suffix}: ").strip() or default


def ask_int(prompt: str, default: int, lo: int = 1, hi: int = 10**9) -> int:
    while True:
        try:
            v = int(ask(prompt, str(default)))
            if lo <= v <= hi:
                return v
        except ValueError:
            pass
        print(f"  ✗ Digite um número inteiro entre {lo} e {hi}.")


def ask_float(prompt: str, default: float) -> float:
    while True:
        try:
            v = float(ask(prompt, str(default)).replace(",", "."))
            if v > 0:
                return v
        except ValueError:
            pass
        print("  ✗ Digite um valor numérico positivo.")


def choose(prompt: str, options: list[tuple[str, str]], default: int = 1) -> str:
    """Menu numerado. options = [(valor, descrição)]. Retorna o valor escolhido."""
    print(f"\n{prompt}")
    for i, (_, desc) in enumerate(options, 1):
        mark = " (padrão)" if i == default else ""
        print(f"  {i}) {desc}{mark}")
    while True:
        try:
            idx = int(ask("Escolha o número", str(default)))
            if 1 <= idx <= len(options):
                return options[idx - 1][0]
        except ValueError:
            pass
        print(f"  ✗ Escolha entre 1 e {len(options)}.")


def choose_multi(prompt: str, options: list[tuple[str, str]]) -> list[str]:
    """Múltipla escolha separada por vírgula. Enter = todos."""
    print(f"\n{prompt}")
    for i, (_, desc) in enumerate(options, 1):
        print(f"  {i}) {desc}")
    while True:
        raw = ask("Números separados por vírgula (Enter = todos)", "")
        if not raw:
            return [v for v, _ in options]
        try:
            idxs = [int(x) for x in raw.split(",") if x.strip()]
            if idxs and all(1 <= i <= len(options) for i in idxs):
                return [options[i - 1][0] for i in idxs]
        except ValueError:
            pass
        print(f"  ✗ Use números de 1 a {len(options)}, ex.: 1,3,4")
