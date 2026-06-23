"""IA local gratuita via Ollama (http://localhost:11434) — sem chave de API.

Três papéis:
  1. parse_request  — interpreta um pedido em texto livre e extrai os campos.
  2. narrate        — escreve a narrativa dia a dia sobre as atrações reais.
  3. generate_full  — gera um roteiro inteiro só pela IA (sem OSM/câmbio).

Instale o Ollama (https://ollama.com) e baixe um modelo, ex.: `ollama pull qwen2.5:3b`.
Config por ambiente: OLLAMA_HOST (default localhost:11434), OLLAMA_MODEL.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date, timedelta

from .data import VALID_CURRENCIES, VALID_INTERESTS, VALID_STYLES
from .http import HttpError, get_json, post_json, post_json_stream

HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
DEFAULT_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")
# Timeout por leitura (s). Generoso por padrão: CPU sem GPU gera ~6 tok/s.
TIMEOUT = float(os.environ.get("OLLAMA_TIMEOUT", "600"))

# Amostragem: top_p estável + penalidade de repetição reduzem o texto
# "estranho"/repetitivo de modelos pequenos; num_ctx maior evita perda de
# coerência em roteiros longos (o default do Ollama, 2048, costuma truncar).
TOP_P = float(os.environ.get("OLLAMA_TOP_P", "0.9"))
REPEAT_PENALTY = float(os.environ.get("OLLAMA_REPEAT_PENALTY", "1.15"))
NUM_CTX = int(os.environ.get("OLLAMA_NUM_CTX", "4096"))


class AIUnavailable(Exception):
    """Ollama não está acessível ou o modelo respondeu de forma inválida."""


def available() -> bool:
    """True se o servidor Ollama responde em HOST."""
    try:
        get_json(f"{HOST}/api/tags", timeout=3)
        return True
    except HttpError:
        return False


def models() -> list[str]:
    try:
        data = get_json(f"{HOST}/api/tags", timeout=3)
    except HttpError:
        return []
    return [m.get("name", "") for m in data.get("models", [])]


def _chat(messages: list[dict], model: str, *, fmt: str | None = None,
          temperature: float = 0.4, timeout: float | None = None,
          stream: bool = False, echo: bool = False) -> str:
    """Conversa com o Ollama. Se `stream`, lê token a token (e ecoa se `echo`)."""
    timeout = TIMEOUT if timeout is None else timeout
    payload: dict = {
        "model": model, "messages": messages, "stream": stream,
        "options": {
            "temperature": temperature, "top_p": TOP_P,
            "repeat_penalty": REPEAT_PENALTY, "num_ctx": NUM_CTX,
        },
    }
    if fmt:
        payload["format"] = fmt

    if stream:
        parts: list[str] = []
        try:
            for chunk in post_json_stream(f"{HOST}/api/chat", payload,
                                          timeout=timeout):
                piece = (chunk.get("message") or {}).get("content", "")
                if piece:
                    parts.append(piece)
                    if echo:
                        print(piece, end="", file=sys.stderr, flush=True)
                if chunk.get("done"):
                    break
        except HttpError as e:
            raise AIUnavailable(_unavailable_msg(e)) from e
        if echo:
            print(file=sys.stderr)
        content = "".join(parts).strip()
    else:
        try:
            data = post_json(f"{HOST}/api/chat", payload, timeout=timeout)
        except HttpError as e:
            raise AIUnavailable(_unavailable_msg(e)) from e
        content = (data.get("message") or {}).get("content", "").strip()

    if not content:
        raise AIUnavailable("Resposta vazia do modelo.")
    return content


def _unavailable_msg(e: HttpError) -> str:
    if "timed out" in str(e).lower():
        return (f"Ollama expirou ({e}). O modelo é lento nesta máquina; "
                "aumente OLLAMA_TIMEOUT ou use um modelo menor (ex.: "
                "OLLAMA_MODEL=qwen2.5:1.5b).")
    return f"Ollama indisponível ({e}). Verifique se o app/serviço está rodando."


# ---------------------------------------------------------------------------
# 1. Interpretar pedido em texto livre  →  campos do TripRequest
# ---------------------------------------------------------------------------
def parse_request(text: str, model: str | None = None,
                  today: date | None = None) -> dict:
    """Extrai campos estruturados de um pedido em linguagem natural.

    Retorna dict pronto para montar TripRequest (datas via `nights`).
    Levanta AIUnavailable se o Ollama falhar.
    """
    today = today or date.today()
    default_dep = (today + timedelta(days=30)).isoformat()
    system = (
        "Você extrai parâmetros de viagem de um pedido em português. "
        f"Hoje é {today.isoformat()}. Converta datas relativas (ex.: 'em agosto', "
        "'próximo mês') para datas absolutas YYYY-MM-DD. "
        "Responda APENAS com um objeto JSON, sem texto extra, com as chaves:\n"
        '  origin (cidade ou código IATA; "GRU" se não informado),\n'
        "  destination (cidade ou IATA),\n"
        f"  depart_date (YYYY-MM-DD; use {default_dep} se não informado),\n"
        "  nights (inteiro de noites),\n"
        "  travelers (inteiro, 1 se não informado),\n"
        "  budget (número, só o valor),\n"
        f"  currency (um de {VALID_CURRENCIES}),\n"
        f"  style (um de {VALID_STYLES}),\n"
        f"  interests (lista, subconjunto de {VALID_INTERESTS}),\n"
        "  lodging_paid (boolean; true se voos/hospedagem já estão pagos)."
    )
    raw = _chat(
        [{"role": "system", "content": system},
         {"role": "user", "content": text}],
        model or DEFAULT_MODEL, fmt="json", temperature=0.1)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise AIUnavailable(f"JSON inválido do modelo: {raw[:160]}") from e
    return _normalize(data, default_dep)


def _normalize(d: dict, default_dep: str) -> dict:
    """Aplica defaults e valida os campos extraídos pela IA."""
    style = str(d.get("style", "medio")).lower()
    currency = str(d.get("currency", "BRL")).upper()
    interests = [str(i).lower() for i in (d.get("interests") or [])
                 if str(i).lower() in VALID_INTERESTS]

    def _int(v, default):
        try:
            return int(float(v))
        except (TypeError, ValueError):
            return default

    def _float(v, default):
        try:
            return float(str(v).replace(",", "."))
        except (TypeError, ValueError):
            return default

    return {
        "origin": str(d.get("origin") or "GRU").strip(),
        "destination": str(d.get("destination") or "").strip(),
        "depart_date": str(d.get("depart_date") or default_dep).strip(),
        "nights": max(0, _int(d.get("nights"), 5)),
        "travelers": max(1, _int(d.get("travelers"), 1)),
        "budget": _float(d.get("budget"), 8000.0),
        "currency": currency if currency in VALID_CURRENCIES else "BRL",
        "style": style if style in VALID_STYLES else "medio",
        "interests": interests or list(VALID_INTERESTS),
        "lodging_paid": bool(d.get("lodging_paid", False)),
    }


# ---------------------------------------------------------------------------
# 2. Enriquecer o roteiro real com narrativa
# ---------------------------------------------------------------------------
def narrate(plan, model: str | None = None) -> str:
    """Escreve a narrativa dia a dia em Markdown sobre as atrações reais.

    Não inventa locais fora da lista; agrega dicas e contexto cultural.
    """
    r = plan.request
    dest = plan.dest_place.name if plan.dest_place else r.destination
    days = []
    for day in plan.itinerary:
        names = [it["name"] for it in day["items"]] or ["dia livre"]
        days.append(f"{day['label']}: " + ", ".join(names))
    roteiro = "\n".join(days)

    system = (
        "Você é um guia de viagens experiente. Escreva em português do Brasil "
        "natural e fluente, em Markdown bem formatado.\n"
        "REGRAS:\n"
        "- Use APENAS os locais fornecidos — NÃO invente atrações, endereços, "
        "nomes de restaurantes/hotéis nem preços.\n"
        "- Se não souber um detalhe específico, fale de forma genérica em vez de "
        "inventar.\n"
        "- Seja concreto e direto; não repita ideias nem encha linguiça.\n"
        "Formato para CADA dia:\n"
        "- Subtítulo `### 📅 Dia N — <tema curto>`.\n"
        "- Um parágrafo (3 a 5 frases) ligando os locais do dia.\n"
        "- Uma linha `> 💡 **Dica:** ...` prática e plausível (transporte, melhor "
        "horário ou tipo de comida da região).\n"
        "Emojis com moderação e bom gosto (🏛️ 🍷 🌅 🚇 📸). Comece direto no "
        "conteúdo, sem título principal."
    )
    user = (
        f"Destino: {dest}. Estilo: {r.style}. Viajantes: {r.travelers}. "
        f"Interesses: {', '.join(r.interests)}.\nRoteiro real:\n{roteiro}"
    )
    return _chat(
        [{"role": "system", "content": system},
         {"role": "user", "content": user}],
        model or DEFAULT_MODEL, temperature=0.45, stream=True, echo=True)


# ---------------------------------------------------------------------------
# 3. Roteiro 100% gerado pela IA (sem dados reais)
# ---------------------------------------------------------------------------
def generate_full(text: str, model: str | None = None) -> str:
    """Gera um roteiro completo em Markdown apenas com a IA local."""
    system = (
        "Você é um planejador de viagens experiente. A partir do pedido do "
        "usuário, gere um roteiro completo em português do Brasil natural e "
        "fluente, em Markdown bem estruturado, com emojis nos títulos de seção.\n"
        "REGRAS DE QUALIDADE:\n"
        "- Cite apenas atrações reais e conhecidas do destino. Se não tiver "
        "certeza de um nome específico, descreva de forma genérica (ex.: 'o "
        "centro histórico') em vez de inventar.\n"
        "- NÃO invente endereços. Para custos, use faixas amplas e realistas, "
        "deixando claro que são estimativas.\n"
        "- Seja conciso e concreto; evite repetições e frases de efeito vazias.\n"
        "Estrutura obrigatória:\n"
        "  `# ✈️ <Destino>` (título principal)\n"
        "  `## 🌎 Visão Geral` — 2 a 3 frases.\n"
        "  `## 🗺️ Roteiro Dia a Dia` — para cada dia um `### 📅 Dia N — <tema>`, "
        "um parágrafo e uma linha `> 💡 **Dica:** ...`.\n"
        "  `## 🏨 Hospedagem` e `## 🚇 Transporte` — recomendações práticas.\n"
        "  `## 💰 Estimativa de Custos` — tabela Markdown (| Item | Valor aprox. |)."
    )
    body = _chat(
        [{"role": "system", "content": system},
         {"role": "user", "content": text}],
        model or DEFAULT_MODEL, temperature=0.45, stream=True, echo=True)
    disclaimer = (
        "\n\n---\n_⚠️ Roteiro gerado 100% por IA local (Ollama) — locais, preços e "
        "horários podem estar imprecisos. Confira antes de reservar._"
    )
    return body + disclaimer
