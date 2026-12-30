import copy
import csv
import io
from pathlib import Path
import unittest

from commons_engine import DataError, Engine, encode, parse
from software_atlas import evaluate
from software_atlas.__main__ import export


def load(name):
    return parse((Path(__file__).resolve().parents[1] / "examples" / (name + ".json")).read_bytes())


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.scenario = load("improvement")

    def test_cost_reversal_and_preferences(self):
        results = evaluate(self.scenario)["trials"]
        stated = results["stated"]
        self.assertEqual(stated["leaders"], ["verified-path"])
        delta = stated["hypotheticalComparisons"]["new-routing"]["verified-path"]
        self.assertEqual(delta["monthlySavings"], 70000)
        self.assertEqual(delta["netSavings"], 490000)
        self.assertEqual(delta["sustainedPaybackMonths"], 5)
        self.assertEqual(delta["costBreakEvenVolume"], {"minimum": 9959})
        self.assertEqual(results["training-limited"]["leaders"], ["drop-reentry"])
        other = results["lower-volume"]["hypotheticalComparisons"]["new-routing"]["drop-reentry"]
        self.assertLess(other["monthlySavings"], 0)
        self.assertIsNone(other["sustainedPaybackMonths"])

    def test_exclusions_and_gaps_coexist(self):
        result = evaluate(load("invoices"))["trials"]["stated"]
        bad = result["alternatives"]["lossy-link"]
        self.assertEqual(bad["failed"], ["handoff", "preservation"])
        self.assertEqual(bad["unknown"], ["peak"])
        self.assertNotIn("adjustedCost", bad)
        self.assertEqual(result["alternatives"]["untested-link"]["status"], "unresolved")
        self.assertFalse(result["hypotheticalComparisons"])

    def test_compatible_addition_and_tie(self):
        duplicate = copy.deepcopy(self.scenario["alternatives"][-2])
        duplicate["id"] = "equivalent"
        self.scenario["alternatives"].append(duplicate)
        result = evaluate(self.scenario)["trials"]["stated"]
        self.assertEqual(result["selection"], "tie")
        self.assertEqual(result["leaders"], ["equivalent", "verified-path"])
        self.assertEqual(len(result["hypotheticalComparisons"]["new-routing"]), 2)

    def test_downstream_withdrawal(self):
        archive = load("archive")
        results = evaluate(archive)["trials"]
        self.assertEqual(results["weekly-batches"]["leaders"], ["script"])
        self.assertEqual(results["backlog"]["leaders"], ["batch-tool"])
        for item in archive["alternatives"]:
            item["checks"].pop("scope")
        result = evaluate(archive)["trials"]["backlog"]
        self.assertEqual(result["selection"], "abstain")
        self.assertEqual(result["alternatives"]["vendor-pair"]["unknown"], ["scope", "units"])
        self.assertEqual(result["alternatives"]["manual"]["unknown"], ["scope", "series"])

    def test_unverified_checks_do_not_become_observations(self):
        self.scenario["scope"] = "evidence"
        row = evaluate(self.scenario)["trials"]["stated"]
        self.assertEqual(row["selection"], "abstain")
        self.assertFalse(row["hypotheticalComparisons"]["new-routing"])

    def test_missing_cost_and_unknown_capacity(self):
        option = self.scenario["alternatives"][-2]
        option.update(capacity=None, transition=None)
        result = evaluate(self.scenario)["trials"]["stated"]
        self.assertEqual(result["alternatives"][option["id"]]["unknown"],
                         ["monthly capacity", "cost.transition"])
        self.assertNotIn(option["id"], result["leaders"])

    def test_malformed_or_ambiguous_scenarios(self):
        for change in [
            lambda s: s.update(date="2026-02-29"),
            lambda s: s.update(horizon=True),
            lambda s: s["alternatives"].append(s["alternatives"][0]),
            lambda s: s["requirements"].pop(0),
            lambda s: s["alternatives"][0]["checks"]["units"].update(state="qualified"),
            lambda s: s["alternatives"][0]["checks"]["units"].update(state="hypothesis"),
            lambda s: s["trials"][0].update(weights={"ease": -1}),
        ]:
            scenario = copy.deepcopy(self.scenario)
            change(scenario)
            with self.assertRaises(ValueError):
                evaluate(scenario)

    def test_export_keeps_scope(self):
        self.scenario["alternatives"][0]["id"] = "=claimed"
        stream = io.StringIO()
        export(evaluate(self.scenario), stream)
        rows = list(csv.DictReader(io.StringIO(stream.getvalue())))
        self.assertEqual(len(rows), 21)
        self.assertTrue(all(row["scope"] == "simulation" for row in rows))
        self.assertIn("'=claimed", {row["alternative"] for row in rows})

    def test_pinned_reader_refuses_mismatches_and_unqualified_answer(self):
        engine = Engine({
            "dataset": "synthetic", "edition": "1.0.0", "contract": "software-commons/1.0",
            "source": "1" * 40, "requires": ["rule"],
            "coverage": {"scope": "tests", "limitations": ["fixture"], "exclusions": {"use": "fixture"}},
            "schema": {"id": "test", "edition": "1.0.0", "fields": {"active": "boolean"}},
            "rules": {"edition": "1.0.0", "operations": {"available": {
                "kind": "rule", "expression": {"field": "active"}, "inputs": {}, "output": "boolean",
                "evidence": ["e"], "explanation": "Synthetic availability"}}},
            "evidence": {"e": {"status": "supported", "revision": "1", "locator": "fixture"}},
            "records": [{"id": "option", "label": "Example", "aliases": [], "links": [],
                         "evidence": ["e"], "facts": {"active": {"value": True, "evidence": ["e"]}}}]})
        checks = self.scenario["alternatives"][0]["checks"]
        checks["availability"] = dict(state="index", package="local", dataset="synthetic",
                                      edition="1.0.0", digest=engine.identity["sha256"],
                                      operation="available", inputs={"id": "option"})
        self.assertIn("availability", evaluate(self.scenario)["checks"]["current"]["unknown"])
        engines = {"local": ("software", engine)}
        result = evaluate(self.scenario, engines=engines)["checks"]["current"]
        self.assertEqual(result["sources"]["availability"]["state"], "unqualified")
        self.assertIn("availability", result["unknown"])
        checks["availability"]["edition"] = "2.0.0"
        with self.assertRaises(DataError):
            evaluate(self.scenario, engines=engines)

    def test_replay(self):
        first = evaluate(self.scenario)
        self.assertEqual(encode(first), encode(evaluate(first["scenario"])))
