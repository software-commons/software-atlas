"""Command-line client. No network calls or scenario-selected file access."""
import argparse
import csv
import sys
from pathlib import Path

from commons_engine import Approval, DataError, Engine, encode, parse
from . import MappingPlan, evaluate


def read_input(path, limit=8 * 1024 * 1024):
    with Path(path).open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise DataError("Input exceeds size limit")
    return raw


def bind(packages, approvals):
    trust = {}
    for key, receipt, digest in approvals:
        if key in trust:
            raise DataError("Duplicate approval")
        trust[key] = Approval(read_input(receipt), expected_sha256=digest)
    engines = {}
    for key, domain, path in packages:
        if key in engines:
            raise DataError("Duplicate package")
        engines[key] = (domain, Engine.open(path, approval=trust.pop(key, None)))
    if trust:
        raise DataError("Approval has no corresponding package")
    return engines


def safe(value):
    # Avoid interpreting user text as spreadsheet formulas.
    return "'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")) else value


def export(report, stream):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["scenario_sha256", "scope", "trial", "alternative", "kind", "status", "leader",
                     "failed", "unknown", "currency", "monthly_minor", "transition_minor",
                     "total_minor", "preference_credit_minor", "adjusted_cost_minor"])
    for trial, result in sorted(report["trials"].items()):
        for key, row in sorted(result["alternatives"].items()):
            writer.writerow(map(safe, [report["sha256"], report["scope"], trial, key, row["kind"],
                                       row["status"], key in result["leaders"], ", ".join(row["failed"]),
                                       ", ".join(row["unknown"]), report["scenario"]["currency"],
                                       *(row.get(k) for k in ("monthly", "transition", "total",
                                                             "preferenceCredit", "adjustedCost"))]))


class _Once(argparse.Action):
    """Do not let a later argument replace an explicit input or destination."""

    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            raise argparse.ArgumentError(self, "supply only once")
        setattr(namespace, self.dest, values)


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False, description="Compare local scenarios and hypothetical improvements.")
    parser.add_argument("scenario", type=Path)
    parser.add_argument("--package", action="append", nargs=3, default=[], metavar=("TOKEN", "DOMAIN", "PATH"))
    parser.add_argument("--approval", action="append", nargs=3, default=[],
                        metavar=("TOKEN", "RECEIPT", "TRUSTED_SHA256"))
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--inspect-mapping", action=_Once, type=Path, help="read outcome labels without review decisions")
    group.add_argument("--mapping", action=_Once, nargs=2, metavar=("FILE", "TRUSTED_SHA256"))
    parser.add_argument("--format", action=_Once, choices=("summary", "json", "csv", "html", "sensitivity", "template"))
    parser.add_argument("--output", action=_Once, type=Path, help="Create a new report file without overwriting an existing file")
    args = parser.parse_args()
    for label, entries in (("package", args.package), ("approval", args.approval)):
        if len({row[0] for row in entries}) != len(entries):
            parser.error("Duplicate " + label + " token")
    try:
        mapping = None
        if args.inspect_mapping:
            mapping = MappingPlan(read_input(args.inspect_mapping))
        elif args.mapping:
            mapping = MappingPlan(read_input(args.mapping[0]), expected_sha256=args.mapping[1])
        report = evaluate(parse(read_input(args.scenario)), engines=bind(args.package, args.approval), mapping=mapping)
        if args.format == "json":
            data = encode(report)
        elif args.format == "template":
            from .mapping import template
            data = encode(template(report))
        elif args.format == "html":
            from .html_report import render
            data = render(report).encode("utf8")
        elif args.format == "sensitivity":
            from .sensitivity import sensitivity
            data = encode(sensitivity(report))
        elif args.format == "csv":
            import io
            table = io.StringIO()
            export(report, table)
            data = table.getvalue().encode("utf8")
        else:
            if args.output:
                parser.error("Choose html, json, csv, template or sensitivity for file output")
            print(report["scenario"]["id"], "|", report["scope"], "|", report["scenario"]["currency"],
                  "in minor units")
            for trial, result in report["trials"].items():
                print(f"\n{trial} | {result['selection']} | {', '.join(result['leaders']) or 'no feasible baseline'}")
                for key, row in sorted(result["alternatives"].items()):
                    cost = row.get("total", "unranked")
                    print(f"  {key} ({row['kind']})  {row['status']}  {cost}")
                    for field in ("failed", "unknown"):
                        if row[field]:
                            print(f"    {field}  {', '.join(row[field])}")
                for proposal, comparisons in result["hypotheticalComparisons"].items():
                    for base, delta in comparisons.items():
                        payback = delta["sustainedPaybackMonths"]
                        print(f"  {proposal} vs {base}  estimated monthly savings {delta['monthlySavings']}, "
                              f"net {delta['netSavings']}, sustained payback months "
                              f"{payback if payback is not None else 'never'}")
            print("\n" + " ".join(report["limitations"]))
            return
        if args.output:
            with args.output.open("xb") as stream:
                stream.write(data)
        else:
            sys.stdout.buffer.write(data)
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
