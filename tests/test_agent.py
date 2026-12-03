import json
import unittest
from unittest.mock import Mock, patch

from infra_bot.agent import Agent, ROOT, read_jsonl
from infra_bot.calculator import calculate
from infra_bot.recovery import verify_recovery
from infra_bot.routing import classify
from infra_bot.telegram import Telegram


class AgentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agent = Agent()

    def test_comparison_only_changes_examples(self):
        cases = read_jsonl(ROOT / "data/evaluation/comparison.jsonl")
        for case in cases:
            with self.subTest(case=case["id"]):
                prepared = self.agent.prepare(case["question"])
                self.assertEqual(prepared.decision.route, case["route"])
                model = Mock(model="test")
                model.generate.return_value = ("Respuesta", {})
                self.agent.respond(prepared, model=model, with_examples=False)
                self.agent.respond(prepared, model=model, with_examples=True)
                without, active = (item.args for item in model.generate.call_args_list)
                self.assertEqual(without[0], active[0])
                without_body = json.loads(without[1])
                active_body = json.loads(active[1])
                self.assertEqual(without_body.pop("ejemplos"), [])
                examples = active_body.pop("ejemplos")
                self.assertEqual(len(examples), 2)
                self.assertTrue(all(row["kind"] == prepared.decision.kind for row in examples))
                self.assertEqual(without_body, active_body)
                if prepared.tool:
                    self.assertEqual(
                        f'{prepared.tool["resultado"]} {prepared.tool["unidad"]}', case["expected"],
                    )

    def test_routes_and_citation_validation(self):
        self.assertEqual(classify("¿Qué es un SLA?", legacy=True).route, "herramienta")
        prepared = self.agent.prepare("¿Qué es un SLA?")
        self.assertEqual(prepared.decision.route, "rag")
        answer, _ = self.agent.render("Es un compromiso contractual [slo-sla].", prepared)
        self.assertIn("Google SRE Workbook", answer)
        _, replaced = self.agent.render("Fuente inventada [fuente-falsa].", prepared)
        self.assertTrue(replaced)
        comparison = self.agent.prepare(
            "Para un sistema de turnos, ¿qué diferencia hay entre un indicador medido y la meta de nivel de servicio que lo usa?"
        )
        answer, replaced = self.agent.render("El SLI mide y el SLO fija la meta [slo-sla, sli].", comparison)
        self.assertFalse(replaced)
        self.assertIn("[slo-sla] Google SRE Workbook", answer)
        self.assertIn("[sli] Google SRE Workbook", answer)
        budget = self.agent.prepare("/sla 99.9 30 dias")
        self.assertNotEqual(self.agent.select(prepared), self.agent.select(budget))
        same_kind = self.agent.prepare("/sla 96.3 17 horas")
        self.assertNotEqual(self.agent.select(budget), self.agent.select(same_kind))

    def test_bank_and_ground_truth(self):
        bank = self.agent.examples
        self.assertGreaterEqual(len(bank), 100)
        self.assertEqual(len(bank), len({row["id"] for row in bank}))
        known = {row["id"] for row in self.agent.corpus.chunks}
        for row in read_jsonl(ROOT / "data/evaluation/retrieval.jsonl"):
            self.assertIn(row["source"], known)

    def test_calculator_boundaries(self):
        self.assertEqual(calculate("/sla 100 30 dias", "presupuesto")["resultado"], "0")
        self.assertEqual(calculate("/sla 0 30 segundos", "presupuesto")["resultado"], "0.5")
        self.assertEqual(calculate("/uptime 1 h en 1 h", "medicion")["resultado"], "0")
        self.assertEqual(calculate("En 24 horas hubo 2 horas de caída", "medicion")["resultado"], "91.666667")
        self.assertIn("error", calculate("/uptime 2 h en 1 h", "medicion"))
        self.assertIn("error", calculate("/uptime 0 h en 0 h", "medicion"))
        self.assertIn("error", calculate("/sla -1 1 h", "presupuesto"))
        self.assertIn("error", calculate("/sla 99 3 meses", "presupuesto"))
        self.assertIn("error", calculate("/sla 99 6 meses y 2 dias", "presupuesto"))

    def test_recovery_dispatch_and_point_selection(self):
        prepared = self.agent.prepare(
            "/rpo@infrabot 30 | 2026-12-02T10:00-05:00 | "
            "2026-12-02T15:05Z, 2026-12-02T09:39-05:00, 2026-12-02T14:30Z"
        )
        self.assertEqual((prepared.decision.route, prepared.decision.kind), ("herramienta", "recuperacion"))
        self.assertEqual(prepared.tool["punto_recuperacion_utc"], "2026-12-02T14:39:00+00:00")
        self.assertEqual(prepared.tool["puntos_posteriores"], 1)
        self.assertEqual(prepared.tool["resultado"], "21")
        self.assertTrue(prepared.tool["cumple"])
        self.assertEqual(classify("¿Qué es el RPO?").route, "rag")
        self.assertEqual(len(self.agent.select(prepared)), 2)
        self.assertIn("Cumple", self.agent.preview(prepared))

    def test_recovery_edge_cases(self):
        at_limit = verify_recovery("/rpo 30 | 2026-12-02T15:00Z | 2026-12-02T14:30Z")
        self.assertTrue(at_limit["cumple"])
        beyond = verify_recovery("/rpo 30 | 2026-12-02T15:00:01Z | 2026-12-02T14:30Z")
        self.assertFalse(beyond["cumple"])
        self.assertEqual(beyond["exceso_min"], "0.016667")
        invalid = (
            "/rpo",
            "/rpo -1 | 2026-12-02T15:00Z | 2026-12-02T14:55Z",
            "/rpo 20 | 2026-12-02T15:00 | 2026-12-02T14:55Z",
            "/rpo 20 | 2026-12-02T15:00+00:99 | 2026-12-02T14:55Z",
            "/rpo 20 | 2026-12-02T15:00Z | 2026-12-02T15:05Z",
            "/rpo 20 | 2026-12-02T15:00Z | ",
        )
        for question in invalid:
            with self.subTest(question=question):
                self.assertIn("error", verify_recovery(question))

    @patch("infra_bot.telegram.write_trace")
    @patch.dict("os.environ", {"TELEGRAM_BOT_TOKEN": "123:test", "TELEGRAM_ALLOWED_USERS": "72"})
    def test_telegram_dispatch(self, write_trace):
        telegram = Telegram()
        telegram.call = Mock()
        model = Mock(model="test")
        model.generate.return_value = ("43.2 min", {})
        telegram.handle(
            {"chat": {"id": 72, "type": "private"}, "from": {"id": 72}, "text": "/sla 99.9 30 dias"},
            self.agent,
            model,
        )
        telegram.call.assert_any_call("sendMessage", chat_id=72, text="43.2 min")
        self.assertEqual(write_trace.call_args.args[0]["canal"], "telegram")
        self.assertNotIn("chat_id", write_trace.call_args.args[0])
