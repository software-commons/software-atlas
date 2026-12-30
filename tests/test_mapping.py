"""Synthetic engine and mapping credentials exist in memory only for these tests."""
from copy import deepcopy
from datetime import datetime, timezone, timedelta
import unittest
from unittest.mock import patch

from commons_engine import Approval, DataError, Engine, VERSION, digest, encode

from software_atlas import MappingPlan, evaluate
from software_atlas.mapping import fingerprint, template

DOMAINS = "task context measurement capability software observation workflow workload".split()


def document(domain, value):
    kind = "boolean" if type(value) is bool else "string"
    return {"dataset": "fixture-" + domain, "edition": "1.0.0", "source": "f" * 40,
            "contract": "software-commons/1.0", "requires": ["rule"],
            "coverage": {"scope": "Test only", "limitations": ["Synthetic"], "exclusions": {"real": "test"}},
            "schema": {"id": "test", "edition": "1.0.0", "fields": {"answer": kind}},
            "rules": {"edition": "1.0.0", "operations": {"inspect": {
                "kind": "rule", "expression": {"field": "answer"}, "inputs": {}, "output": kind,
                "evidence": ["e"], "explanation": "Return the fixture outcome"}}},
            "evidence": {"e": {"status": "supported", "revision": "1", "locator": "fixture"}},
            "records": [{"id": "row", "label": "Test", "aliases": [], "links": [], "evidence": ["e"],
                         "facts": {"answer": {"value": value, "evidence": ["e"]}}}]}


def synthetic_approval(doc, replay=False):
    # No project record or production decision is used or stored.
    now = datetime.now(timezone.utc)

    def stamp(delta):
        return (now + timedelta(days=delta)).strftime("%Y-%m-%dT%H:%M:%SZ")

    raw = encode({"status": "approved", "dataset": doc["dataset"], "edition": doc["edition"],
                  "document": fingerprint(doc), "policy": "a" * 64, "report": "b" * 64,
                  "review": "c" * 64, "engine": VERSION, "from": stamp(-1), "until": stamp(1),
                  "evidence": fingerprint(doc["evidence"])})
    return Approval(raw, expected_sha256=digest(raw), replay_at=stamp(0) if replay else None)


def inputs(outcome="eligible"):
    current = dict(id="current", kind="current", fixed=10, perUnit=2, transition=0,
                   capacity=100, ratings={}, checks={}, source="Unit test")
    scenario = dict(format="atlas/1", id="fixture", date="2026-01-01", scope="evidence",
                    currency="USD", horizon=3, unit="job", alternatives=[current],
                    requirements=[dict(id=d, domain=d, question="Accept " + d) for d in DOMAINS],
                    trials=[dict(id="t", volume=10, weights={})])
    engines = {}
    rules = []
    for name in DOMAINS:
        doc = document(name, outcome if name == "task" else True)
        engine = Engine(doc, approval=synthetic_approval(doc))
        engines[name] = (name, engine)
        check = dict(state="index", package=name, operation="inspect", inputs={"id": "row"},
                     dataset=doc["dataset"], digest=engine.identity["sha256"], edition=doc["edition"])
        current["checks"][name] = check
        decision = {"receipts": [engine.identity["approval"]["receipt"]],
                    "from": "2026-02-01T00:00:00Z", "until": "2026-03-01T00:00:00Z",
                    "withdrawn": None, "rights": "f" * 64, "applicability": "e" * 64, "review": "1" * 64}
        rules.append(dict(option="current", requirement=name, request=fingerprint(check),
                          positive=["eligible"] if name == "task" else [True],
                          negative=["ineligible"] if name == "task" else [False],
                          unknown=["unknown", "conflicting"] if name == "task" else [],
                          reason="Test fixture", decision=decision))
    return scenario, engines, dict(format="atlas-mappings/1", scenario=fingerprint(scenario), rules=rules)


def load(data):
    raw = encode(data)
    return MappingPlan(raw, expected_sha256=digest(raw))


class MappingTests(unittest.TestCase):
    def setUp(self):
        clock = patch("software_atlas.mapping.now", return_value=datetime.fromisoformat("2026-02-01T00:00:00Z"))
        self.clock = clock.start()
        self.addCleanup(clock.stop)
        self.s, self.engines, self.data = inputs()

    def run_plan(self):
        return evaluate(self.s, engines=self.engines, mapping=load(self.data))

    def test_disjoint_mapping_intervals_cannot_combine(self):
        before = datetime.fromisoformat("2026-02-01T23:59:59Z")
        boundary = "2026-02-02T00:00:00Z"
        self.data["rules"][0]["decision"]["until"] = boundary
        self.data["rules"][1]["decision"]["from"] = boundary
        self.clock.side_effect = [before] + [datetime.fromisoformat(boundary)] * 8
        report = self.run_plan()
        self.clock.assert_called_once()
        self.assertEqual(report["evaluated_at"], before.isoformat())
        self.assertEqual(report["checks"]["current"]["unknown"], ["context"])
        self.assertEqual(report["trials"]["t"]["selection"], "abstain")

    def test_reader_approval_must_remain_valid_across_decision_time(self):
        reader = self.engines["task"][1]
        answer = reader.run("inspect", id="row")
        for other in (DataError("approval outside validity interval"), {**answer, "value": "other"}):
            with patch.object(reader, "run", side_effect=[answer, other]), self.assertRaises(DataError):
                self.run_plan()

    def test_sensitivity_preserves_mapping_and_decision_instant(self):
        from software_atlas.sensitivity import sensitivity
        report = self.run_plan()
        projected = sensitivity(report)
        for key in ("mapping_sha256", "evaluated_at"):
            self.assertEqual(projected[key], report[key])
        self.data["rules"][0]["decision"]["review"] = "2" * 64
        self.assertNotEqual(sensitivity(self.run_plan()), projected)

    def test_unnameable_outcomes_keep_templates_reloadable(self):
        self.s, self.engines, _ = inputs(" ")
        draft = template(evaluate(self.s, engines=self.engines))
        task = next(r for r in draft["rules"] if r["requirement"] == "task")
        self.assertFalse(task["unknown"])
        MappingPlan(encode(draft)).bind(self.s)

    def test_positive_negative_and_unlisted(self):
        for value, classification, eligible in (("eligible", "passed", True), ("ineligible", "failed", False),
                                                 ("unknown", "unknown", False), ("conflicting", "unknown", False),
                                                 ("cancelled", "unknown", False)):
            self.s, self.engines, self.data = inputs(value)
            report = self.run_plan()
            self.assertIn("task", report["checks"]["current"][classification])
            self.assertEqual(report["trials"]["t"]["leaders"], ["current"] if eligible else [])

    def test_approval_alone_is_not_a_mapping(self):
        report = evaluate(self.s, engines=self.engines)
        self.assertEqual(report["checks"]["current"]["unknown"], sorted(DOMAINS))
        self.assertEqual(report["trials"]["t"]["selection"], "abstain")
        self.assertEqual(report["checks"]["current"]["sources"]["task"]["state"], "qualified")

    def test_half_open_interval_and_withdrawal(self):
        for day, result in (("2026-01-31T23:59:59Z", "premature"), ("2026-02-01T00:00:00Z", None),
                            ("2026-02-28T23:59:59Z", None), ("2026-03-01T00:00:00Z", "expired")):
            self.clock.return_value = datetime.fromisoformat(day)
            check = self.run_plan()["checks"]["current"]["sources"]["task"]
            self.assertEqual(check["interpretation"]["gaps"], [result] if result else [])
        self.data["rules"][0]["decision"]["withdrawn"] = "2026-03-01T00:00:00Z"
        gaps = self.run_plan()["checks"]["current"]["sources"]["task"]["interpretation"]["gaps"]
        self.assertEqual(gaps, ["expired", "withdrawn"])

    def test_exact_release_and_historical_receipt(self):
        self.data["rules"][0]["decision"]["receipts"] = ["0" * 64]
        self.assertEqual(self.run_plan()["checks"]["current"]["unknown"], ["task"])
        doc = document("task", "eligible")
        engine = Engine(doc, approval=synthetic_approval(doc, replay=True))
        self.engines["task"] = ("task", engine)
        self.data["rules"][0]["decision"]["receipts"] = [engine.identity["approval"]["receipt"]]
        report = self.run_plan()["checks"]["current"]
        self.assertIn("reader-historical", report["sources"]["task"]["interpretation"]["gaps"])
        self.assertEqual(report["unknown"], ["task"])

    def test_inspection_mode_withholds_results(self):
        with self.assertRaisesRegex(DataError, "Inspection mode"):
            MappingPlan(encode(self.data))
        for rule in self.data["rules"]:
            rule["decision"] = None
        report = evaluate(self.s, engines=self.engines, mapping=MappingPlan(encode(self.data)))
        self.assertEqual(report["checks"]["current"]["unknown"], sorted(DOMAINS))
        task = report["checks"]["current"]["sources"]["task"]
        self.assertEqual(task["interpretation"]["meaning"], "positive")
        self.assertEqual(task["interpretation"]["gaps"], ["unreviewed-mapping"])

    def test_no_cross_scenario_or_cross_request_use(self):
        original = deepcopy(self.s)
        for mutate in [lambda s: s.update(unit="page"),
                       lambda s: s["requirements"][0].update(question="A different question"),
                       lambda s: s["trials"][0].update(volume=11),
                       lambda s: s["alternatives"][0]["checks"]["task"]["inputs"].update(id="other")]:
            self.s = deepcopy(original)
            mutate(self.s)
            with self.assertRaisesRegex(DataError, "another scenario"):
                self.run_plan()
        self.s = original
        self.data["rules"][0]["request"] = self.data["rules"][1]["request"]
        with self.assertRaisesRegex(DataError, "different index request"):
            self.run_plan()

    def test_bad_authority_and_ambiguous_rules(self):
        raw = encode(self.data)
        with self.assertRaisesRegex(DataError, "digest"):
            MappingPlan(raw + b" ", expected_sha256=digest(raw))
        for mutate in [lambda r: r["positive"].append("unknown"),
                       lambda r: r["positive"].append("ineligible"),
                       lambda r: r["positive"].append(True),
                       lambda r: r["positive"].append("unresolved"),
                       lambda r: r["decision"].pop("rights"),
                       lambda r: r["decision"].update(receipts=[]),
                       lambda r: r["decision"].update(until="2026-01-01T00:00:00Z")]:
            data = deepcopy(self.data)
            mutate(data["rules"][0])
            with self.assertRaises(ValueError):
                load(data)
        self.data["rules"].append(self.data["rules"][0])
        with self.assertRaisesRegex(DataError, "Duplicate mapping"):
            load(self.data)

    def test_missing_package_and_unsupported_claim_retained(self):
        del self.engines["context"]
        self.engines["task"] = ("task", Engine(document("task", "eligible")))
        report = self.run_plan()
        check = report["checks"]["current"]
        self.assertEqual(check["unknown"], ["context", "task"])
        self.assertEqual(check["sources"]["context"]["state"], "absent")
        self.assertIn("reader-unqualified", check["sources"]["task"]["interpretation"]["gaps"])
        self.assertEqual(report["trials"]["t"]["selection"], "abstain")

    def test_template_never_carries_a_decision(self):
        for report in (self.run_plan(), evaluate(self.s)):
            raw = encode(template(report))
            self.assertTrue(all(row["decision"] is None for row in template(report)["rules"]))
            plan = MappingPlan(raw)
            checked = evaluate(self.s, engines=self.engines, mapping=plan)
            self.assertEqual(checked["checks"]["current"]["unknown"], sorted(DOMAINS))
            self.assertEqual(checked["trials"]["t"]["selection"], "abstain")
