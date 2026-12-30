"""Exercise the public CLI and API with no network, products or approvals."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from commons_engine import digest, parse
from software_atlas import MappingPlan, evaluate
from software_atlas.__main__ import main, read_input
from software_atlas.html_report import render
from software_atlas.mapping import template

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
EXERCISE = EXAMPLES / "correction"


class IntegrationTests(unittest.TestCase):
    def test_inspection_without_packages_keeps_all_questions(self):
        scenario = parse((EXERCISE / "scenario.json").read_bytes())
        raw = (EXERCISE / "mapping.json").read_bytes()
        report = evaluate(scenario, mapping=MappingPlan(raw))
        self.assertEqual(report["mapping_sha256"], digest(raw))
        self.assertEqual(len(report["trials"]), 2)
        for trial in report["trials"].values():
            self.assertEqual(trial["selection"], "abstain")
            self.assertEqual(trial["leaders"], [])
        rules = template(report)["rules"]
        self.assertEqual(len(rules), 25)
        self.assertEqual(len(parse(raw)["rules"]), 25)
        for row in rules:
            req = row["requirement"]
            check = report["checks"][row["option"]]
            self.assertIn(req, check["unknown"])
            self.assertEqual(check["sources"][req]["interpretation"]["gaps"], ["missing-package"])
            self.assertIsNone(row["decision"])
            self.assertFalse(row["positive"] or row["negative"] or row["unknown"])
        html = render(report)
        self.assertIn(report["mapping_sha256"], html)
        self.assertEqual(html.count("Withheld · <bdi>missing-package</bdi>"), 25)

    def test_adjusted_and_cash_windows_are_distinct(self):
        html = render(evaluate(parse((EXAMPLES / "improvement.json").read_bytes())))
        self.assertIn("8,358–18,000", html)
        self.assertIn("12,035–18,000", html)
        self.assertIn("14,612", html)

    def test_export_creates_a_new_file_once(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "résumé.html"
            args = ["atlas", str(EXAMPLES / "archive.json"), "--format", "html", "--output", str(path)]
            with patch("sys.argv", args):
                main()
                self.assertIn("<html", path.read_text(encoding="utf8"))
                path.write_bytes(b"Preserve my report")
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                    main()
                self.assertEqual(exc.exception.code, 2)
                self.assertEqual(path.read_bytes(), b"Preserve my report")

    def test_input_limit_is_inclusive(self):
        path = EXAMPLES / "invoices.json"
        size = path.stat().st_size
        self.assertEqual(read_input(path, size), path.read_bytes())
        with self.assertRaisesRegex(ValueError, "exceeds size limit"):
            read_input(path, size - 1)
