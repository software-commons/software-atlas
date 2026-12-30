"""Command-line client. No network calls or scenario-selected file access."""
import argparse
import csv
import sys
from pathlib import Path

from commons_engine import Approval, DataError, Engine, encode, parse
from . import evaluate


def bind(packages, approvals):
    trust = {}
    for key, receipt, digest in approvals:
        if key in trust:
            raise DataError("Duplicate approval")
        trust[key] = Approval(Path(receipt).read_bytes(), expected_sha256=digest)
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


def main():
    parser = argparse.ArgumentParser(description="Compare local scenarios and hypothetical improvements.")
    parser.add_argument("scenario", type=Path)
    parser.add_argument("--package", action="append", nargs=3, default=[], metavar=("TOKEN", "DOMAIN", "PATH"))
    parser.add_argument("--approval", action="append", nargs=3, default=[],
                        metavar=("TOKEN", "RECEIPT", "TRUSTED_SHA256"))
    parser.add_argument("--format", choices=("summary", "json", "csv"), default="summary")
    args = parser.parse_args()
    try:
        report = evaluate(parse(args.scenario.read_bytes()), engines=bind(args.package, args.approval))
        if args.format == "json":
            sys.stdout.buffer.write(encode(report))
        elif args.format == "csv":
            export(report, sys.stdout)
        else:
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
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
