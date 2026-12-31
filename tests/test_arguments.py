"""Reject ambiguous CLI parameters before reading any inputs."""
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from software_atlas import __main__ as cli


class ArgumentTests(unittest.TestCase):
    def refused(self, arguments):
        errors = StringIO()
        with (patch.object(sys, "argv", ["software-atlas", "scenario.json", *arguments]),
              patch.object(cli, "read_input") as read, patch.object(cli, "bind") as bind,
              patch.object(Path, "open") as opened, redirect_stderr(errors),
              self.assertRaises(SystemExit) as stopped):
            cli.main()
        self.assertEqual(stopped.exception.code, 2)
        read.assert_not_called()
        bind.assert_not_called()
        opened.assert_not_called()
        return errors.getvalue()

    def test_singular_options(self):
        for a, b in [
            (["--mapping", "a", "0" * 64], ["--mapping", "b", "1" * 64]),
            (["--format", "summary"], ["--format=json"]),
            (["--output", ""], ["--output=b"]),
            (["--inspect-mapping", "a"], ["--inspect-mapping=b"]),
        ]:
            for left, right in [(a, a), (a, b), (b, a), (b, b)]:
                with self.subTest(option=left[0]):
                    self.assertIn("supply only once", self.refused(left + right))

    def test_token_lists(self):
        for flag in ("--package", "--approval"):
            first = [flag, "a", "one", "x"]
            second = [flag, "b", "two", "y"]
            third = [flag, "a", "three", "z"]
            for last in (first, third):
                self.assertIn("Duplicate", self.refused(first + second + last))
                self.assertIn("Duplicate", self.refused(last + second + first))

    def test_matching_and_distinct_tokens_reach_the_reader(self):
        args = ["software-atlas", "scenario.json", "--package", "a", "software", "first",
                "--approval", "a", "first.receipt", "0" * 64, "--package", "b", "task", "second",
                "--approval", "b", "second.receipt", "1" * 64]
        with (patch.object(sys, "argv", args), patch.object(cli, "read_input", return_value=b"{}"),
              patch.object(cli, "bind", side_effect=StopIteration) as bind, self.assertRaises(StopIteration)):
            cli.main()
        bind.assert_called_once_with([["a", "software", "first"], ["b", "task", "second"]],
                                     [["a", "first.receipt", "0" * 64], ["b", "second.receipt", "1" * 64]])

    def test_full_names_and_mapping_choice(self):
        for short in ("--form=json", "--out=report", "--inspect=a", "--m=a", "--pack=a", "--appr=a"):
            self.refused([short])
        self.refused(["--inspect-mapping", "a", "--mapping", "b", "1" * 64])

    def test_report_targets(self):
        root = Path(__file__).resolve().parents[1]
        cmd = [sys.executable, "-B", "-m", "software_atlas", "examples/invoices.json", "--format", "json"]
        with tempfile.TemporaryDirectory() as temp:
            first = Path(temp, "a")
            second = Path(temp, "b")
            call = subprocess.run([*cmd, "--output", first, "--output", second],
                                  cwd=root, capture_output=True, timeout=30)
            self.assertEqual((call.returncode, call.stdout), (2, b""))
            self.assertIn(b"supply only once", call.stderr)
            self.assertEqual(list(Path(temp).iterdir()), [])
