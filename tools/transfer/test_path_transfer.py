"""Offline checks using the same installed reader as the local consumer."""
from copy import deepcopy
from itertools import product
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from commons_engine import digest, encode
from path_transfer import ARCHIVE, controls, evaluate, load, scenario


HERE = Path(__file__).resolve().parent
ARCHIVE_PATH = Path(os.environ.get("INDEX_EXAMPLES", "index-examples.zip"))


class TransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixtures = load(ARCHIVE_PATH)
        cls.original = evaluate(cls.fixtures, scenario())

    def run_example(self, events=None, **changes):
        return evaluate(self.fixtures, scenario() | changes, events=events)

    def test_pin_reader_and_original_cases(self):
        result = controls(self.fixtures)
        self.assertEqual(result["archive_sha256"], ARCHIVE)
        self.assertEqual(result["reader"], "1.2.0")
        self.assertFalse(result["qualified"])
        self.assertEqual(len(result["annotated"]), 20)
        self.assertEqual(sum(result["annotated"].values()), 137)
        self.assertEqual(len(result["trials"]), 16)
        self.assertEqual(result["baseline_sha256"], digest(encode(self.original)))
        for op, record in self.original["findings"].items():
            response = record["response"]
            self.assertIsNone(response["identity"]["approval"])
            self.assertEqual(response["status"], "unqualified")
            self.assertEqual(response["identity"]["sha256"], record["pin"]["document"])
            self.assertEqual(response["operation"], op)
            self.assertEqual(response["input_sha256"], digest(encode(record["inputs"])))
            self.assertIs(record["value"], op != "duplicate-possible")

    def test_fixed_direction_shared_count_and_signature(self):
        self.assertEqual(self.original["status"], "conditional")
        backwards = self.run_example(sender="ledger-3", receiver="book-2")
        self.assertEqual(set(backwards["failed"]), {"transfer", "bind-call-signature"})
        for n in (0, 1, 20, 50, 51, 100, 101):
            r = self.run_example(count=n)
            self.assertEqual(r["status"], "conditional" if 1 <= n <= 50 else "blocked")
            for op in ("accept-request", "transfer"):
                self.assertEqual(r["findings"][op]["inputs"]["count"], n)
                self.assertIs(r["findings"][op]["value"], 1 <= n <= 50)
            self.assertIs(r["findings"]["satisfy-contract"]["value"], 1 <= n <= 100)
        self.assertEqual(self.run_example(parameters=["entries"])["failed"], ["bind-call-signature"])
        self.assertEqual(self.run_example(operation="export")["status"], "blocked")

    def test_selected_mode_and_independent_diagnostics(self):
        r = self.run_example(mode="interpreter")
        self.assertTrue(r["findings"]["execute"]["value"])
        self.assertEqual(r["failed"], ["adapter-mode-enabled"])
        for change, failed in [(dict(build=6), "adapter-mode-enabled"),
                               (dict(day=90), "offered"), (dict(seats=13), "plan-support"),
                               (dict(runtimeRevision=5), "bundled-library"),
                               (dict(platformRevision=8), "deployment-listed"),
                               (dict(interfaceRevision=6), "bind-call-signature")]:
            self.assertEqual(self.run_example(**change)["failed"], [failed])
        r = self.run_example(day=35, written=0, affected=41, flag="--other", continuous=False)
        self.assertEqual(r["status"], "conditional")
        self.assertEqual(r["groups"]["recovery"]["failed"], ["recover-checkpoint"])
        self.assertTrue(all(v is False for v in r["groups"]["diagnostics"]["values"].values()))

    def test_windows_are_distinct(self):
        for age, same_key, same_body in product((0, 59, 60, 61, 119, 120, 121), (False, True), (False, True)):
            r = self.run_example(age=age, sameKey=same_key, sameBody=same_body)
            f = r["findings"]
            self.assertIs(f["retry"]["value"], same_key and same_body and age < 120)
            self.assertIs(f["duplicate-possible"]["value"], not same_key or age >= 60)
            self.assertEqual(r["groups"]["retry"]["status"],
                             "conditional" if same_key and same_body and age < 60 else "blocked")
            self.assertEqual(r["groups"]["send"], self.original["groups"]["send"])
        zero = self.run_example(presence="value", supplied=0, resolved=0)
        self.assertTrue(zero["findings"]["resolve-retry-count"]["value"])
        self.assertEqual(zero["groups"]["retry"]["failed"], ["retry-budget-positive"])
        for change in [dict(committed=False, rejected=True), dict(replyLost=False),
                       dict(eventTick=8), dict(rejected=True)]:
            self.assertEqual(self.run_example(**change)["groups"]["retry"]["status"], "blocked")

    def test_absence_is_local_and_not_a_negative(self):
        fields = scenario()
        del fields["host"]
        result = evaluate(self.fixtures, fields)
        self.assertEqual(result["status"], "unresolved")
        self.assertFalse(result["failed"])
        self.assertEqual(set(result["unresolved"]), {"deployment-listed", "execute", "adapter-mode-enabled"})
        for op in result["unresolved"]:
            self.assertEqual(result["findings"][op]["missing"], ["host"])
        self.assertEqual(self.run_example(age=None)["groups"]["retry"]["unresolved"],
                         ["retry", "duplicate-possible"])

    def test_withdrawn_stale_unknown_conflicting_and_missing(self):
        base = self.original["findings"]
        for event in ("withdrawn", "stale", "unknown", "conflicting", "missing"):
            r = self.run_example({"transfer": event})
            self.assertEqual(r["unresolved"], ["transfer"])
            self.assertEqual(r["status"], "unresolved")
            self.assertEqual(r["groups"]["retry"]["unresolved"], ["transfer"])
            self.assertEqual(r["groups"]["recovery"], self.original["groups"]["recovery"])
            self.assertEqual([k for k, entry in r["findings"].items() if entry != base[k]], ["transfer"])
            record = r["findings"]["transfer"]
            self.assertIsNone(record["value"])
            self.assertEqual(record["event"], event)
            observed = record["response"]
            if event == "missing":
                self.assertIsNone(observed)
            elif event == "stale":
                self.assertEqual(observed, base["transfer"]["response"])
            elif event == "conflicting":
                self.assertEqual(observed["status"], "conflicting")
            else:
                self.assertEqual(observed["status"], "unresolved")
                self.assertNotEqual(observed["identity"]["sha256"], record["pin"]["document"])
        r = self.run_example({"execute": "withdrawn"}, permitted=False)
        self.assertEqual((r["status"], r["failed"], r["unresolved"]),
                         ("blocked", ["transfer"], ["execute"]))
        self.assertEqual(encode(self.run_example()), encode(self.original))

    def test_load_refuses_changed_bytes(self):
        with TemporaryDirectory() as root:
            changed = Path(root) / "changed.zip"
            changed.write_bytes(ARCHIVE_PATH.read_bytes() + b"changed")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                load(changed)

    def test_boundaries_and_no_shared_mutation(self):
        original = scenario()
        supplied = deepcopy(original)
        r = evaluate(self.fixtures, supplied)
        r["findings"]["transfer"]["pin"]["revision"] = "changed"
        r["findings"]["execute"]["response"]["identity"]["edition"] = "changed"
        r["inputs"]["enabled"].clear()
        self.assertEqual(supplied, original)
        self.assertEqual(self.run_example(), self.original)
        for bad in [dict(count=True), dict(age=-1), dict(enabled=[3]),
                    dict(authorized=True), dict(count=1.0), dict(mode=""), dict(resolved=2**54)]:
            with self.assertRaises(ValueError):
                self.run_example(**bad)
        for bad in [{"retry": "trusted"}, {"unknown-op": "missing"}, []]:
            with self.assertRaises(ValueError):
                self.run_example(bad)


if __name__ == "__main__":
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        ARCHIVE_PATH = Path(sys.argv.pop(1))
    unittest.main()
