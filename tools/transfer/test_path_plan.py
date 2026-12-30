"""Regression tests against the actual Atlas archive, with no review data."""

import os
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import path_plan as consumer

KIT = Path(os.environ.get("ATLAS_KIT", "atlas-offline.zip"))
EXAMPLE = HERE / "example.json"
ENDPOINT = "integration-index"
CAP = "capability-index"
SW = "software-index"
RT = "runtime-index"
API = "software-interface-index"


class ConsumerTests(unittest.TestCase):
    def setUp(self):
        self.req = consumer.load_json(EXAMPLE)

    def run_plan(self):
        return consumer.plan(KIT, self.req)

    def test_endpoint_and_independent_paths(self):
        report = self.run_plan()
        nodes = report["nodes"]
        self.assertEqual(set(nodes), set(self.req["scopes"]))
        self.assertEqual(len(nodes), 9)
        self.assertEqual(report["terminals"], ["data-model-index"])
        self.assertEqual(sum(len(n["inputs"]) for n in nodes.values()), 15)
        self.assertEqual(set(nodes[ENDPOINT]["inputs"]),
                         {CAP, SW, "failure-index", "format-index", "platform-index", RT, API})
        self.assertEqual(nodes[ENDPOINT]["inactive"], ["protocol-index"])
        self.assertEqual(set(nodes[RT]["inputs"]), {SW, "language-index", "platform-index"})
        self.assertEqual(set(nodes[API]["inputs"]), {CAP, SW})
        self.assertEqual(list(nodes[SW]["inputs"]), [CAP])
        self.assertEqual(nodes[CAP]["inputs"], {})
        self.assertFalse(nodes[CAP]["blocked"])
        self.assertTrue(report["blocked"])
        failures = report["roots"][ENDPOINT]["failures"]
        paths = {tuple(f["path"]) for f in failures}
        self.assertEqual(len(failures), 17)
        self.assertEqual(len(paths), len(failures))
        for path in [(CAP, SW, RT, ENDPOINT), (CAP, SW, API, ENDPOINT),
                     (CAP, "failure-index", ENDPOINT), (CAP, ENDPOINT),
                     ("data-model-index", "format-index", ENDPOINT)]:
            self.assertIn(path, paths)
        self.assertTrue(all(f["reasons"] == ["missing", "unreviewed"] for f in failures))
        for node in [report, *nodes.values()]:
            self.assertFalse(node["published"] or node["qualified"])

    def test_every_registered_group_matches_direct_planner(self):
        # Every input of every group, including non-example consumers, is requested.
        planner, raw = consumer._verified(KIT)
        groups = planner.register(raw)
        self.assertEqual(len(groups), 21)
        self.assertEqual(sum(map(len, groups.values())), 102)
        scopes = {
            name: dict(output=output, inputs={},
                       conditions={k: True for k, edge in edges.items() if edge["gate"] == "C"})
            for (name, output), edges in groups.items()
        }
        self.req.update(roots=sorted(scopes), scopes=scopes)
        report = self.run_plan()
        self.assertEqual(set(report["nodes"]), set(scopes))
        for name, node in report["nodes"].items():
            with self.subTest(consumer=name):
                scope = scopes[name]
                identity = dict(consumer=name, output=scope["output"], register=consumer.REGISTER)
                request = dict(**identity, inputs={}, conditions=scope["conditions"])
                expected = planner.plan(raw, request, dict(**identity, reviews={}), self.req["at"])
                self.assertEqual({k: node[k] for k in expected}, expected)
                for owner in node["inputs"]:
                    if owner in scopes:
                        self.assertLess(report["order"].index(owner), report["order"].index(name))
                    else:
                        self.assertIn(owner, report["terminals"])

    def test_missing_or_unreachable_scope(self):
        for consumer_name in self.req["scopes"]:
            with self.subTest(removed=consumer_name):
                changed = deepcopy(self.req)
                del changed["scopes"][consumer_name]
                with self.assertRaisesRegex(ValueError, "missing scope"):
                    consumer.plan(KIT, changed)
        self.req["scopes"][ENDPOINT]["conditions"][RT] = False
        with self.assertRaisesRegex(ValueError, "unreachable"):
            self.run_plan()
        del self.req["scopes"][RT], self.req["scopes"]["language-index"]
        report = self.run_plan()
        self.assertNotIn(RT, report["nodes"])
        self.assertIn("platform-index", report["nodes"])
        self.assertFalse(any(RT in f["path"] for f in report["roots"][ENDPOINT]["failures"]))

    def test_all_nested_conditional_answers_required(self):
        for name, scope in self.req["scopes"].items():
            for key in scope["conditions"]:
                with self.subTest(consumer_name=name, conditional=key):
                    malformed = deepcopy(self.req)
                    del malformed["scopes"][name]["conditions"][key]
                    with self.assertRaisesRegex(ValueError, "every conditional"):
                        consumer.plan(KIT, malformed)
        self.req["scopes"][SW]["conditions"][CAP] = False
        with self.assertRaisesRegex(ValueError, "every conditional"):
            self.run_plan()

    def test_typos_non_booleans_review_fields_and_bad_pins_rejected(self):
        for kind in ("owner", "output", "condition", "boolean", "terminal", "inactive",
                     "bad input", "review", "duplicate root", "unknown root", "date"):
            req = deepcopy(self.req)
            scope = req["scopes"][ENDPOINT]
            if kind == "owner":
                req["scopes"]["runtimes-index"] = req["scopes"].pop(RT)
            elif kind == "output":
                scope["output"] = "endpoint links"
            elif kind == "condition":
                scope["conditions"]["runtimes-index"] = scope["conditions"].pop(RT)
            elif kind == "boolean":
                scope["conditions"][RT] = 1
            elif kind == "terminal":
                req["scopes"]["data-model-index"] = {}
            elif kind == "inactive":
                scope["inputs"]["protocol-index"] = {}
            elif kind == "bad input":
                scope["inputs"][CAP] = None
            elif kind == "review":
                scope["reviews"] = {}
            elif kind == "duplicate root":
                req["roots"].append(ENDPOINT)
            elif kind == "unknown root":
                req["roots"] = ["unknown"]
            else:
                req["at"] = "2026-12-30"
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                consumer.plan(KIT, req)

    def test_other_roots_unchanged(self):
        original = self.run_plan()
        name = "perception-index"
        self.req["roots"].append(name)
        self.req["scopes"][name] = dict(output="signal, channel, threshold protocol", inputs={},
                                        conditions={"measurement-index": False})
        before = self.run_plan()
        self.assertEqual(before["roots"][name], {"blocked": False, "failures": []})
        self.assertEqual(before["roots"][ENDPOINT], original["roots"][ENDPOINT])
        self.req["scopes"][CAP]["conditions"]["measurement-index"] = True
        after = self.run_plan()
        self.assertEqual(after["nodes"][name], before["nodes"][name])
        self.assertEqual(after["nodes"]["format-index"], before["nodes"]["format-index"])
        paths = [f["path"] for f in after["roots"][ENDPOINT]["failures"]]
        self.assertIn(["measurement-index", CAP, SW, RT, ENDPOINT], paths)
        self.assertIn(["measurement-index", CAP, SW, API, ENDPOINT], paths)

    def test_verified_bytes_only(self):
        members = list(consumer._members(KIT))
        for i in range(len(members)):
            changed = members.copy()
            if i == 0:
                changed[i] = b"{}"
            else:
                changed[i] += b" "
            with self.subTest(member=i), patch.object(consumer, "_members", return_value=changed):
                with self.assertRaisesRegex(ValueError, "mismatch"):
                    self.run_plan()

    def test_register_and_traversal_reject_cycles(self):
        planner, raw = consumer._verified(KIT)
        # Parser-only negative control. No altered register is supplied to plan.
        header = b"| --- | --- | --- | --- | --- | --- |\n"
        cycle = b"| Integration | Capability | operation definition | R | back edge | test |\n"
        with self.assertRaisesRegex(ValueError, "cycle"):
            planner.register(raw.replace(header, header + cycle, 1))
        links = {ENDPOINT: [RT], RT: [SW], SW: [CAP], CAP: [ENDPOINT]}
        with self.assertRaisesRegex(ValueError, "dependency cycle"):
            consumer._order([ENDPOINT], links.__getitem__)

    def test_determinism_request_integrity_and_strict_json(self):
        original = deepcopy(self.req)
        report = self.run_plan()
        self.assertEqual(self.req, original)
        report["roots"][ENDPOINT]["failures"].clear()
        self.assertEqual(len(report["nodes"][ENDPOINT]["failures"]), 17)
        self.assertEqual(len(self.run_plan()["roots"][ENDPOINT]["failures"]), 17)
        for invalid in (b'{"a":true,"a":false}', b'{"a":NaN}'):
            with self.assertRaises(ValueError):
                consumer._decode(invalid)

    def test_standalone_command(self):
        args = [sys.executable, "-I", "-S", "-B", str(HERE / "path_plan.py"), str(KIT), str(EXAMPLE)]
        outcome = subprocess.run(args, capture_output=True, timeout=30, check=True)
        self.assertEqual(json.loads(outcome.stdout), self.run_plan())


if __name__ == "__main__":
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        KIT = Path(sys.argv.pop(1)).resolve()
    unittest.main()
