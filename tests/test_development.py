"""Exercise both development paths offline. CI needs no external knowledge documents."""
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

from commons_engine import DataError, encode
from software_atlas import MappingPlan
from software_atlas.mapping import template


SCRIPT = Path(__file__).resolve().parents[1] / "examples" / "correction" / "development.py"
example = runpy.run_path(str(SCRIPT))
replay = example["replay"]
simulate = example["simulate"]
render = example["render"]
OFFER = "guided-review"
QUEUE = "supervisor-queue"


class DevelopmentTests(unittest.TestCase):
    def test_hypotheses_cannot_create_a_baseline(self):
        original = example["BASE"]["compare"]([])["report"]
        data = replay([])
        report = data["report"]
        case = report["scenario"]
        self.assertEqual(case["scope"], "evidence")
        self.assertEqual(case["alternatives"][:-1], original["scenario"]["alternatives"])
        self.assertEqual(case["requirements"], original["scenario"]["requirements"])
        self.assertEqual(case["trials"], original["scenario"]["trials"])
        self.assertEqual(set(report["checks"]) - {OFFER}, set(original["checks"]))
        for name, row in original["checks"].items():
            self.assertEqual(report["checks"][name], row)
            self.assertEqual(len(row["unknown"]), 9)
        offer = report["checks"][OFFER]
        self.assertEqual(len(offer["passed"]), 9)
        self.assertTrue(all(s["state"] == "hypothesis" for s in offer["sources"].values()))
        for key, trial in report["trials"].items():
            self.assertEqual(trial["selection"], "abstain")
            self.assertEqual(trial["leaders"], [])
            self.assertEqual(trial["alternatives"][OFFER]["status"], "eligible")
            self.assertEqual(trial["hypotheticalComparisons"], {OFFER: {}})
            for name, row in original["trials"][key]["alternatives"].items():
                self.assertEqual(trial["alternatives"][name], row)
            projected = data["sensitivity"]["trials"][key]["proposals"][OFFER]
            self.assertTrue(all(r["status"] != "estimate" for r in projected["intervals"]))
        self.assertIn("40 absent, 5 unknown", render(data))
        self.assertEqual(render(data).count("no comparison"), 2)
        self.assertNotIn("net savings", render(data))
        with self.assertRaisesRegex(DataError, "another scenario"):
            MappingPlan(encode(template(original))).bind(case)
        rules = template(report)["rules"]
        self.assertEqual(len(rules), 40)
        self.assertTrue(all(r["decision"] is None for r in rules))

    def test_independent_assumptions_and_break_even(self):
        data = simulate(trials=[(263, 0), (264, 0)])
        report = data["report"]
        self.assertEqual(report["scope"], "simulation")
        self.assertNotIn("manifest", data)
        with self.assertRaisesRegex(DataError, "No index requests"):
            template(report)
        for name, checks in report["checks"].items():
            expected = "hypothesis" if name == OFFER else "assumption"
            self.assertEqual(len(checks["sources"]), 9)
            for trace in checks["sources"].values():
                self.assertEqual(set(trace), {"state", "value", "source"})
                self.assertEqual(trace["state"], expected)
        trials = report["trials"]
        for key, cash, adjusted in [
            ("routine", -4200, -4200), ("month-end", 9000, 8400),
            ("trial-1", -42, -42), ("trial-2", 24, 24),
        ]:
            trial = trials[key]
            self.assertEqual(trial["leaders"], [QUEUE])
            delta = trial["hypotheticalComparisons"][OFFER][QUEUE]
            self.assertEqual((delta["netSavings"], delta["preferenceAdjustedSavings"]), (cash, adjusted))
        by_volume = data["sensitivity"]["trials"]["month-end"]["proposals"][OFFER]["breakEven"]
        self.assertEqual(by_volume["netSavings"]["allLeaders"], [{"minimum": 264, "maximum": 450}])
        self.assertEqual(by_volume["preferenceAdjustedSavings"]["allLeaders"], [{"minimum": 273, "maximum": 450}])
        self.assertIn("net savings -$0.42", render(data))
        self.assertIn("payback 48 months", render(data))

    def test_every_tied_leader_and_capacity_limit(self):
        data = simulate(trials=[(400, 1300), (400, 1400), (450, 0), (451, 0), (551, 0)])
        trials = data["report"]["trials"]
        tie = trials["trial-1"]
        self.assertEqual(tie["leaders"], ["dual-log", QUEUE])
        delta = tie["hypotheticalComparisons"][OFFER]
        self.assertEqual({k: (r["netSavings"], r["preferenceAdjustedSavings"]) for k, r in delta.items()},
                         {"dual-log": (16800, -6600), QUEUE: (9000, -6600)})
        self.assertEqual(trials["trial-2"]["leaders"], ["dual-log"])
        self.assertEqual(trials["trial-3"]["alternatives"][OFFER]["status"], "eligible")
        self.assertEqual(trials["trial-4"]["alternatives"][OFFER]["failed"], ["monthly capacity"])
        self.assertEqual(trials["trial-4"]["hypotheticalComparisons"][OFFER], {})
        self.assertEqual(trials["trial-5"]["selection"], "abstain")
        self.assertEqual(render(data).count("after preferences -$66.00"), 2)

    def test_cost_and_withdrawal_controls(self):
        for cost, expected in [(13, 1800), (14, -600)]:
            trial = simulate(unit_cost=cost)["report"]["trials"]["month-end"]
            self.assertEqual(trial["hypotheticalComparisons"][OFFER][QUEUE]["netSavings"], expected)
        for target in (QUEUE, OFFER):
            data = simulate(withdraw=target)
            trial = data["report"]["trials"]["month-end"]
            row = trial["alternatives"][target]
            self.assertEqual(row["unknown"], ["correction-finished"])
            self.assertEqual(row["status"], "unresolved")
            self.assertIn(f"withdrawn for {target}", render(data))
            if target == QUEUE:
                self.assertEqual(trial["leaders"], ["dual-log"])
            else:
                self.assertEqual(trial["leaders"], [QUEUE])
                self.assertEqual(trial["hypotheticalComparisons"][OFFER], {})

    def test_cli_and_mode_boundaries(self):
        def call(*args):
            return subprocess.run([sys.executable, "-I", "-B", SCRIPT, *args], capture_output=True, timeout=30)

        for args, data in [
            (["replay"], replay([])),
            (["simulate", "--unit-cost=0", "--trial", "263", "0", "--trial", "264", "0"],
             simulate(unit_cost=0, trials=[(263, 0), (264, 0)])),
            (["simulate", "--unit-cost", "14", "--trial", "400", "1300", "--withdraw", QUEUE],
             simulate(unit_cost=14, trials=[(400, 1300)], withdraw=QUEUE)),
        ]:
            proc = call(*args, "--json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout, encode(data))
            self.assertEqual(call(*args).stdout.decode().splitlines(), render(data).splitlines())
        doc = ["--document", "task", SCRIPT]
        for args in [
            ["replay", *doc], ["replay", *doc, *doc], ["replay", "--document", "context", SCRIPT],
            ["replay", "--document", "measurement", SCRIPT], ["replay", "--mapping", SCRIPT],
            ["replay", "--approval", SCRIPT], ["replay", "--trial", "400", "0"], ["simulate", *doc],
            ["simulate", "--trial", "0", "-1"], ["simulate", "--unit-cost", "1.5"],
            ["simulate", "--unit-cost", "9007199254740991"], ["simulate", "--wit", QUEUE],
            ["simulate", "--unit-cost=0", "--unit-cost", "10"],
            ["simulate", "--unit-cost", "14", "--unit-cost=0", "--json"],
            ["simulate", "--unit-cost", "0", "--unit-cost", "0"],
            ["simulate", "--withdraw", QUEUE, "--withdraw=" + OFFER],
            ["simulate", "--withdraw=" + OFFER, "--withdraw", OFFER, "--json"],
        ]:
            refusal = call(*args)
            self.assertEqual((refusal.returncode, refusal.stdout), (2, b""), args)
            self.assertNotIn(b"Traceback", refusal.stderr)
