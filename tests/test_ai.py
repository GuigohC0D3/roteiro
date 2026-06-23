"""Testes do cliente de IA local (Ollama) — HTTP mockado, sem servidor real.

Roda com: python -m unittest discover -s tests
"""
import json
import unittest
from unittest.mock import patch

from planner import ai, cli
from planner.currency import FALLBACK_RATES_FROM_USD
from planner.http import HttpError
from planner.models import Money, Plan, TripRequest


def _ollama_reply(content: str) -> dict:
    """Formato de resposta do POST /api/chat do Ollama."""
    return {"message": {"role": "assistant", "content": content}}


class AvailabilityTests(unittest.TestCase):
    def test_available_true_when_tags_respond(self):
        with patch("planner.ai.get_json", return_value={"models": []}) as g:
            self.assertTrue(ai.available())
        g.assert_called_once()
        self.assertIn("/api/tags", g.call_args.args[0])

    def test_available_false_on_http_error(self):
        with patch("planner.ai.get_json", side_effect=HttpError(0, "down")):
            self.assertFalse(ai.available())

    def test_models_lists_names(self):
        reply = {"models": [{"name": "llama3.2"}, {"name": "mistral"}]}
        with patch("planner.ai.get_json", return_value=reply):
            self.assertEqual(ai.models(), ["llama3.2", "mistral"])

    def test_models_empty_on_error(self):
        with patch("planner.ai.get_json", side_effect=HttpError(0, "down")):
            self.assertEqual(ai.models(), [])


class ChatTests(unittest.TestCase):
    def test_chat_sends_payload_and_returns_content(self):
        with patch("planner.ai.post_json",
                   return_value=_ollama_reply("oi")) as p:
            out = ai._chat([{"role": "user", "content": "hi"}], "llama3.2",
                           fmt="json", temperature=0.1)
        self.assertEqual(out, "oi")
        url, payload = p.call_args.args[0], p.call_args.args[1]
        self.assertIn("/api/chat", url)
        self.assertEqual(payload["model"], "llama3.2")
        self.assertFalse(payload["stream"])
        self.assertEqual(payload["format"], "json")
        self.assertEqual(payload["options"]["temperature"], 0.1)

    def test_chat_omits_format_when_none(self):
        with patch("planner.ai.post_json", return_value=_ollama_reply("x")) as p:
            ai._chat([{"role": "user", "content": "hi"}], "llama3.2")
        self.assertNotIn("format", p.call_args.args[1])

    def test_chat_raises_on_http_error(self):
        with patch("planner.ai.post_json", side_effect=HttpError(500, "boom")):
            with self.assertRaises(ai.AIUnavailable):
                ai._chat([{"role": "user", "content": "hi"}], "llama3.2")

    def test_chat_raises_on_empty_content(self):
        with patch("planner.ai.post_json", return_value=_ollama_reply("   ")):
            with self.assertRaises(ai.AIUnavailable):
                ai._chat([{"role": "user", "content": "hi"}], "llama3.2")


class ParseRequestTests(unittest.TestCase):
    def test_parses_and_normalizes_json(self):
        payload = {
            "destination": "Paris", "depart_date": "2026-08-01", "nights": 5,
            "budget": 12000, "currency": "eur", "style": "LUXO",
            "interests": ["museus", "inexistente"], "lodging_paid": True,
        }
        with patch("planner.ai.post_json",
                   return_value=_ollama_reply(json.dumps(payload))) as p:
            data = ai.parse_request("Paris em agosto, 5 noites, museus, luxo")
        # JSON mode acionado e temperatura baixa
        self.assertEqual(p.call_args.args[1]["format"], "json")
        self.assertEqual(data["destination"], "Paris")
        self.assertEqual(data["origin"], "GRU")          # default aplicado
        self.assertEqual(data["currency"], "EUR")        # normalizado
        self.assertEqual(data["style"], "luxo")
        self.assertEqual(data["interests"], ["museus"])  # inválido removido
        self.assertTrue(data["lodging_paid"])

    def test_invalid_interests_fall_back_to_all(self):
        payload = {"destination": "Lima", "interests": ["nada"]}
        with patch("planner.ai.post_json",
                   return_value=_ollama_reply(json.dumps(payload))):
            data = ai.parse_request("Lima")
        self.assertEqual(set(data["interests"]),
                         set(["turismo", "natureza", "museus", "gastronomia", "historia"]))

    def test_raises_on_invalid_json(self):
        with patch("planner.ai.post_json",
                   return_value=_ollama_reply("não é json")):
            with self.assertRaises(ai.AIUnavailable):
                ai.parse_request("qualquer coisa")


class NarrateTests(unittest.TestCase):
    def _plan(self) -> Plan:
        req = TripRequest(
            origin="GRU", destination="Roma", depart_date="2026-09-10",
            return_date="2026-09-14", travelers=2, budget=9000.0,
            currency="BRL", style="medio", interests=["historia"])
        p = Plan(request=req, money=Money(FALLBACK_RATES_FROM_USD, base="USD"))
        p.itinerary = [
            {"label": "Dia 1 — 10/09",
             "items": [{"name": "Coliseu", "kind": "historic", "rating": 5}]},
            {"label": "Dia 2 — 11/09", "items": []},
        ]
        return p

    def test_narrate_returns_content_and_passes_real_places(self):
        # narrate usa streaming: NDJSON em pedaços, com flag final done.
        chunks = [{"message": {"content": "# narr"}, "done": False},
                  {"message": {"content": "ativa"}, "done": True}]
        with patch("planner.ai.post_json_stream", return_value=iter(chunks)) as p:
            out = ai.narrate(self._plan())
        self.assertEqual(out, "# narrativa")
        user_msg = p.call_args.args[1]["messages"][-1]["content"]
        self.assertIn("Coliseu", user_msg)     # local real incluído no prompt
        self.assertIn("dia livre", user_msg)   # dia sem itens

    def test_narrate_propagates_unavailable(self):
        with patch("planner.ai.post_json_stream", side_effect=HttpError(0, "down")):
            with self.assertRaises(ai.AIUnavailable):
                ai.narrate(self._plan())


class GenerateFullTests(unittest.TestCase):
    def test_appends_disclaimer(self):
        # generate_full usa streaming: NDJSON em pedaços com done final.
        chunks = [{"message": {"content": "## Rot"}, "done": False},
                  {"message": {"content": "eiro"}, "done": True}]
        with patch("planner.ai.post_json_stream", return_value=iter(chunks)):
            out = ai.generate_full("mochilão pela Tailândia")
        self.assertTrue(out.startswith("## Roteiro"))
        self.assertIn("gerado 100% por IA", out)


class CliIntegrationTests(unittest.TestCase):
    def test_req_from_prompt_builds_trip_request(self):
        fields = {
            "origin": "GRU", "destination": "Paris", "depart_date": "2026-08-01",
            "nights": 5, "travelers": 1, "budget": 12000.0, "currency": "EUR",
            "style": "luxo", "interests": ["museus"], "lodging_paid": False,
        }
        with patch("planner.cli.ai.parse_request", return_value=fields):
            req = cli.req_from_prompt("Paris em agosto")
        self.assertIsInstance(req, TripRequest)
        self.assertEqual(req.destination, "Paris")
        self.assertEqual(req.return_date, "2026-08-06")  # depart + 5 noites
        self.assertEqual(req.nights, 5)


if __name__ == "__main__":
    unittest.main()
