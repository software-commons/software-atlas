"""Expected results for the integrated route. No live credentials or product inputs."""
import os
from pathlib import Path
from unittest import TestCase

import replay


class CombinedTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = replay.run(Path(os.environ["ATLAS_KIT"]), Path(os.environ["INDEX_EXAMPLES"]))

    def test_link_and_hazard_boundaries_are_independent(self):
        for bad in (None, True, "0", -1, 0.5, 10**12 + 1):
            with self.assertRaisesRegex(ValueError, "Invalid elapsed ticks"):
                replay.trial_at(bad, None)
        rows = self.result["retries"]
        self.assertEqual([r["age"] for r in rows], [0, 40, 59, 60, 70, 119, 120])
        self.assertEqual([r["link"] for r in rows], [True] * 6 + [False])
        self.assertEqual([r["duplicate_hazard"] for r in rows], [False] * 3 + [True] * 4)
        self.assertEqual([r["database"] for r in rows], ["replayed"] * 3 + ["reconcile-before-retry"] * 4)
        self.assertEqual([r["combined"]["status"] for r in rows], ["conditional"] * 3 + ["blocked"] * 4)
        self.assertEqual({(r["effects"], r["rows"], r["total_minor"]) for r in rows}, {(1, 20, 200210)})

    def test_real_commit_remains_unqualified(self):
        result = self.result
        self.assertFalse(result["qualified"])
        plan = result["dependency_plan"]
        self.assertTrue(plan["blocked"])
        self.assertEqual(len(plan["nodes"]), 9)
        self.assertEqual(sum(len(r["inputs"]) for r in plan["nodes"].values()), 15)
        self.assertEqual(len(result["owners"]), 6)
        self.assertEqual(len(result["route"]["findings"]), 20)
        withdrawn = result["transfers"]["withdrawal-only"]
        self.assertEqual(withdrawn["database"], "committed")
        self.assertEqual(withdrawn["model"]["unresolved"], ["execute"])
        self.assertEqual(withdrawn["model"]["status"], "unresolved")

    def test_failures_and_unknowns_remain_separate(self):
        rows = self.result["transfers"]
        mixed = rows["denied-with-withdrawal"]
        self.assertEqual(mixed["database"], "permission-required")
        self.assertIn("transfer", mixed["model"]["failed"])
        self.assertIn("execute", mixed["model"]["unresolved"])
        for name in ("reverse", "loss", "too-large", "denied-with-withdrawal"):
            self.assertEqual(rows[name]["rows"], 0)
            self.assertEqual(rows[name]["model"]["status"], "blocked")
        self.assertEqual(rows["maximum"]["rows"], 50)

    def test_selection_never_promotes_the_model(self):
        for trials in self.result["comparisons"].values():
            for label, winner, route in [
                ("assumed-fit", ["verified-path"], "eligible"),
                ("assumed-loss", ["single"], "excluded"),
                ("inspection", ["single"], "unresolved"),
                ("evidence", [], "unresolved"),
            ]:
                self.assertEqual(trials[label]["leaders"], winner)
                self.assertEqual(trials[label]["route"], route)
            self.assertIn("handoff", trials["inspection"]["unknown"])
            self.assertIn("handoff", trials["assumed-loss"]["failed"])
            self.assertEqual(trials["evidence"]["selection"], "abstain")

    def test_development_recomputes_against_the_right_target(self):
        trials = self.result["comparisons"]["improvement"]
        def gain(name, leader):
            return trials[name]["comparisons"]["new-routing"][leader]["netSavings"]
        self.assertEqual(gain("assumed-fit", "verified-path"), 490000)
        self.assertEqual(gain("assumed-loss", "single"), 1056000)
        self.assertEqual(gain("inspection", "single"), 1056000)
        self.assertEqual(trials["evidence"]["comparisons"]["new-routing"], {})
