"""Run offline without circulating either Task candidate."""
from copy import deepcopy
from pathlib import Path
import runpy
import tempfile
import unittest

from commons_engine import DataError, encode
from software_atlas import MappingPlan, evaluate
from software_atlas.mapping import template


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "correction"
example = runpy.run_path(str(EXAMPLE / "compare_editions.py"))
OLD, NEW = example["OLD"], example["NEW"]


class EditionTests(unittest.TestCase):
    def setUp(self):
        self.pair = example["scenarios"]()

    def test_only_the_ten_task_pins_change(self):
        prior = deepcopy(self.pair[OLD])
        count = 0
        for option in prior["alternatives"]:
            for check in option["checks"].values():
                if check.get("dataset") == "task-index":
                    self.assertEqual(check["edition"], OLD)
                    self.assertEqual(check["digest"], example["PRODUCT"][OLD])
                    self.assertIn(check["operation"], {"eligible", "assess"})
                    check.update(edition=NEW, digest=example["PRODUCT"][NEW])
                    count += 1
        self.assertEqual(count, 10)
        self.assertEqual(encode(prior), encode(self.pair[NEW]))

    def test_changed_requests_need_a_fresh_plan(self):
        earlier, later = (evaluate(self.pair[v]) for v in (OLD, NEW))
        for report in (earlier, later):
            self.assertEqual([t["selection"] for t in report["trials"].values()], ["abstain"] * 2)
        old, new = template(earlier), template(later)
        for draft, report, other in ((old, earlier, later), (new, later, earlier)):
            self.assertEqual(len(draft["rules"]), 25)
            self.assertTrue(all(row["decision"] is None for row in draft["rules"]))
            raw = encode(draft)
            plan = MappingPlan(raw)
            plan.bind(report["scenario"])
            with self.assertRaisesRegex(DataError, "another scenario"):
                plan.bind(other["scenario"])
            copied = dict(draft, scenario=other["sha256"])
            with self.assertRaisesRegex(DataError, "different index request"):
                MappingPlan(encode(copied)).bind(other["scenario"])
        for row in old["rules"]:
            match = next(r for r in new["rules"] if (r["option"], r["requirement"])
                         == (row["option"], row["requirement"]))
            self.assertEqual(row["request"] != match["request"],
                             row["requirement"] in {"can-correct", "correction-finished"})

    def test_current_proposed_meanings_cannot_apply_to_the_old_scenario(self):
        plan = MappingPlan((EXAMPLE / "mapping.json").read_bytes())
        plan.bind(self.pair[NEW])
        with self.assertRaisesRegex(DataError, "another scenario"):
            plan.bind(self.pair[OLD])

    def test_missing_or_substitute_documents_stop_before_interpretation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "knowledge.json"
            with self.assertRaises(FileNotFoundError):
                example["compare"](path, path)
            for payload in (b"", b'{"edition":"1.0.1"}', b"x" * 2_100_001):
                path.write_bytes(payload)
                for edition in (OLD, NEW):
                    with self.assertRaisesRegex(DataError, "exact Task"):
                        example["load"](path, edition)
