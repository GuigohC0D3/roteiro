"""Helpers HTTP mínimos (urllib) para JSON — GET, POST form e querystring."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request


class HttpError(Exception):
    """Erro de requisição HTTP com status e corpo (quando disponível)."""

    def __init__(self, status: int, body: str):
        super().__init__(f"HTTP {status}: {body[:200]}")
        self.status = status
        self.body = body


def _request(req: urllib.request.Request, timeout: float) -> dict:
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace") if e.fp else ""
        raise HttpError(e.code, body) from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise HttpError(0, str(e)) from e


def get_json(url: str, params: dict | None = None,
             headers: dict | None = None, timeout: float = 12) -> dict:
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers=headers or {}, method="GET")
    return _request(req, timeout)


def get_text(url: str, params: dict | None = None,
             headers: dict | None = None, timeout: float = 12) -> str:
    """GET que devolve o corpo cru (HTML/texto), não JSON."""
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers=headers or {}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace") if e.fp else ""
        raise HttpError(e.code, body) from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise HttpError(0, str(e)) from e


def post_form(url: str, data: dict, headers: dict | None = None,
              timeout: float = 12) -> dict:
    body = urllib.parse.urlencode(data).encode("utf-8")
    hdrs = {"Content-Type": "application/x-www-form-urlencoded", **(headers or {})}
    req = urllib.request.Request(url, data=body, headers=hdrs, method="POST")
    return _request(req, timeout)


def post_json(url: str, payload: dict, headers: dict | None = None,
              timeout: float = 120) -> dict:
    body = json.dumps(payload).encode("utf-8")
    hdrs = {"Content-Type": "application/json", **(headers or {})}
    req = urllib.request.Request(url, data=body, headers=hdrs, method="POST")
    return _request(req, timeout)


def post_json_stream(url: str, payload: dict, headers: dict | None = None,
                     timeout: float = 600):
    """POST que itera respostas NDJSON (uma por linha), como o streaming do Ollama.

    O `timeout` vale por leitura de socket: enquanto chegarem tokens dentro da
    janela, a geração não expira — ideal para máquinas lentas (CPU).
    """
    body = json.dumps(payload).encode("utf-8")
    hdrs = {"Content-Type": "application/json", **(headers or {})}
    req = urllib.request.Request(url, data=body, headers=hdrs, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            for line in resp:
                line = line.strip()
                if line:
                    yield json.loads(line.decode("utf-8"))
    except urllib.error.HTTPError as e:
        body_txt = e.read().decode("utf-8", "replace") if e.fp else ""
        raise HttpError(e.code, body_txt) from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise HttpError(0, str(e)) from e
