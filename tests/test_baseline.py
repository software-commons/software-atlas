"""Baseline exercise tests. Public CI never fetches a candidate or supplies a decision."""
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

from commons_engine import DataError, digest, encode, parse
from software_atlas import MappingPlan
from software_atlas.mapping import template


HERE = Path(__file__).resolve().parents[1] / "examples" / "correction"
SCRIPT = HERE / "baseline.py"
example = runpy.run_path(str(SCRIPT))
BASE = {"capability", "context", "measurement", "observation", "software",
        "task", "workflow", "workload"}


class BaselineTests(unittest.TestCase):
    def setUp(self):
        self.data = example["compare"]([])
        self.report = self.data["report"]
        self.case = self.report["scenario"]

    def test_scope_and_original_attempts(self):
        source = parse((HERE / "scenario.json").read_bytes())
        self.assertEqual(digest(encode(source)), example["SOURCE"])
        self.assertEqual(self.report["sha256"], "99b72db98ff6c11ecc88901287f163da9a8750b853352d11dd79a2d2175b23d7")
        self.assertEqual(self.case["scope"], "evidence")
        self.assertEqual({row["domain"] for row in self.case["requirements"]}, BASE)
        self.assertEqual(len(self.case["requirements"]), 9)
        self.assertEqual(self.case["trials"], source["trials"])
        self.assertEqual(len(self.case["alternatives"]), 5)
        for option, prior in zip(self.case["alternatives"], source["alternatives"]):
            self.assertEqual(dict(option, checks={}), dict(prior, checks={}))
            for key in ("can-correct", "correction-finished", "matched-setting"):
                self.assertEqual(option["checks"][key], prior["checks"][key])
            self.assertEqual(option["checks"]["same-clock"]["state"], "unknown")
            self.assertIsNone(option["checks"]["same-clock"]["value"])

    def test_each_request_binds_the_matching_input(self):
        pins = self.data["manifest"]
        self.assertEqual(set(pins), BASE - {"measurement"})
        self.assertEqual(pins["context"]["scope"], "historical-replay")
        self.assertEqual(pins["task"]["scope"], "candidate")
        self.assertEqual(sum(row["scope"] == "fixture" for row in pins.values()), 5)
        for choice in self.case["alternatives"]:
            for row in self.case["requirements"]:
                check = choice["checks"][row["id"]]
                if row["domain"] == "measurement":
                    self.assertNotIn("package", check)
                    continue
                self.assertEqual(check["state"], "index")
                self.assertEqual(check["package"], row["domain"])
                pin = pins[row["domain"]]
                self.assertEqual(check["digest"], pin["sha256"])
                self.assertEqual(check["edition"], pin["edition"])
                self.assertEqual(check["dataset"], pin["dataset"])

    def test_omissions_withhold_ranks_and_preserve_capacity_failures(self):
        self.assertEqual(self.data["supplied"], [])
        for checks in self.report["checks"].values():
            self.assertFalse(checks["failed"] or checks["passed"])
            self.assertEqual(len(checks["unknown"]), 9)
            for key, trace in checks["sources"].items():
                if key != "same-clock":
                    self.assertEqual(trace["interpretation"]["gaps"], ["missing-package"])
        for name, trial in self.report["trials"].items():
            self.assertEqual(trial["selection"], "abstain")
            self.assertEqual(trial["leaders"], [])
            for option, row in trial["alternatives"].items():
                excluded = name == "month-end" and option in {"desk-review", "cancelled-retry"}
                self.assertEqual(row["failed"], ["monthly capacity"] if excluded else [])
                self.assertEqual(row["status"], "excluded" if excluded else "unresolved")
                self.assertEqual(len(row["unknown"]), 9)
                self.assertNotIn("adjustedCost", row)

    def test_previous_mapping_is_inapplicable(self):
        previous = MappingPlan((HERE / "mapping.json").read_bytes())
        with self.assertRaisesRegex(DataError, "another scenario"):
            previous.bind(self.case)
        fresh = template(self.report)
        self.assertEqual(len(fresh["rules"]), 40)
        self.assertTrue(all(r["decision"] is None for r in fresh["rules"]))

    def test_document_boundaries(self):
        path = HERE / "baseline-inputs.json"
        for token in ("context", "measurement", "format", "platform"):
            with self.assertRaisesRegex(DataError, "Unknown document"):
                example["compare"]([(token, path)])
        for token in ("task", "context-replay", "workflow"):
            with self.assertRaisesRegex(DataError, "Duplicate document"):
                example["compare"]([(token, path), (token, path)])
            with self.assertRaisesRegex(DataError, "Expected the pinned"):
                example["compare"]([(token, path)])

    def test_table_keeps_a_named_outcome_distinct_from_a_reader_status(self):
        for state, value, label in [
            ("unqualified", True, "U/yes"), ("unqualified", False, "U/no"),
            ("unqualified", "conflicting", "U/conflicting"), ("conflicting", None, "conflicting"),
            ("unqualified", "unknown", "U/unknown"), ("unresolved", None, "unresolved"),
        ]:
            trace = dict(state=state, result=dict(status=state, value=value))
            self.assertEqual(example["cell"](trace), label)
        table = example["render"](self.data)
        self.assertEqual(table.count("missing"), 41)  # 40 requests plus the key.
        self.assertEqual(table.count("excluded"), 2)
        self.assertIn("Context is on hold", table)

    def test_cli_runs_without_inputs_and_rejects_an_ambiguous_request(self):
        def run(*args):
            return subprocess.run([sys.executable, "-I", "-B", SCRIPT, *args], capture_output=True, timeout=30)

        for args, expected in [(("--json",), self.data), (("--scenario",), self.case)]:
            entered = run(*args)
            self.assertEqual(entered.returncode, 0, entered.stderr)
            self.assertEqual(entered.stdout, encode(expected))
        for args in [("--doc", "task", "none"), ("--scenario", "--document", "task", "none"),
                     ("--document", "task", "one", "--document", "task", "two")]:
            refused = run(*args)
            self.assertEqual((refused.returncode, refused.stdout), (2, b""))
            self.assertNotIn(b"Traceback", refused.stderr)
