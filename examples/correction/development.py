"""Compare a proposed review aid with existing routes after import."""
import argparse
from collections import Counter
from pathlib import Path
import runpy
import sys

from commons_engine import VERSION, encode
from software_atlas import evaluate
from software_atlas.sensitivity import sensitivity


# Load only the companion source in this checkout, including under python -I.
BASE = runpy.run_path(str(Path(__file__).resolve().with_name("baseline.py")))
PROPOSAL = "guided-review"
PREMISES = {
    "satisfy-contract": "The caller can write a batch of 1 through 40 with one effect.",
    "matched-setting": "The work takes place in the specified lab setting.",
    "same-clock": "Elapsed time includes all waits through final disposition.",
    "comparable-series": "Seven-day windows are adjacent with the same population and method.",
    "match-product": "The desktop application and build match the exercise identity.",
    "can-correct": "The reviewer knows the right value and locates the error.",
    "correction-finished": "The reviewer enters and confirms the correction.",
    "allow-handoff": "The first attempt sends a checked row from intake to review.",
    "serve-mix": "The route supports eight users, three exception slots and 4096 bytes.",
}


def checks(proposed):
    state = "hypothesis" if proposed else "assumption"
    return {key: dict(state=state, value=True, source="Invented premise. " + text)
            for key, text in PREMISES.items()}


def scenario(unit_cost):
    case = BASE["scenario"]()
    BASE["require"]({r["id"] for r in case["requirements"]} == PREMISES.keys(), "Unexpected questions")
    case["id"] = "post-import-proposal"
    case["alternatives"].append(dict(
        id=PROPOSAL, kind="proposal", checks=checks(True), capacity=450, ratings={"ease": 5},
        fixed=8200, perUnit=unit_cost, transition=7200,
        source="Hypothetical prompts to locate and confirm one correction. All estimates are invented.",
    ))
    return case


def result(report, scope, **metadata):
    return dict(scope=scope, reader=VERSION, report=report, sensitivity=sensitivity(report), **metadata)


def replay(files):
    """All existing checks and document restrictions come from the historical exercise."""
    require = BASE["require"]
    require(VERSION == "1.2.0", "Use the Atlas reader pin")
    pins = BASE["pinned"]("baseline-inputs.json", BASE["MANIFEST"])
    engines = BASE["documents"](files, pins)
    report = evaluate(scenario(10), engines=engines)
    for name, row in report["checks"].items():
        if name == PROPOSAL:
            continue
        require(len(row["unknown"]) == 9 and not row["passed"] and not row["failed"],
                "Unexpected evidence decision")
        for trace in row["sources"].values():
            if "result" in trace:
                require(trace["state"] in {"unqualified", "unresolved", "conflicting"}
                        and trace["result"]["identity"]["approval"] is None, "Unexpected approval")
    for trial in report["trials"].values():
        require(trial["selection"] == "abstain" and not trial["leaders"]
                and trial["hypotheticalComparisons"] == {PROPOSAL: {}}, "Unexpected comparison")
    return result(report, "Historical replay only. Context is on hold. No approvals or mappings.",
                  supplied=sorted(engines), manifest=pins)


def simulate(unit_cost=10, trials=(), withdraw=None):
    """New fictional attempts. Never read index documents or reuse a reader answer."""
    case = scenario(unit_cost)
    case.update(id="guided-review-simulation", scope="simulation")
    options = {o["id"]: o for o in case["alternatives"]}
    for name, option in options.items():
        if name != PROPOSAL:
            option["checks"] = checks(False)
    options["plain-copy"]["checks"]["satisfy-contract"].update(
        value=False, source="Assume the caller cannot write batches. The reviewer can still edit by hand.")
    options["cancelled-retry"]["checks"]["correction-finished"].update(
        value=False, source="Assume the attempt ends before confirmation.")
    if withdraw:
        options[withdraw]["checks"]["correction-finished"] = dict(
            state="withdrawn", value=None, source="The scenario author withdrew the completion premise.")
    for i, (volume, weight) in enumerate(trials, 1):
        case["trials"].append(dict(id=f"trial-{i}", volume=volume, weights={"ease": weight}))
    report = evaluate(case)
    return result(report, "Independent simulation. All results depend on invented assumptions.")


def money(cents):
    dollars, change = divmod(abs(cents), 100)
    return ("-$" if cents < 0 else "$") + f"{dollars:,}.{change:02}"


def render(data):
    report = data["report"]
    case = report["scenario"]
    lines = [data["scope"]]
    if report["scope"] == "evidence":
        counts = Counter(t["state"] for k, row in report["checks"].items() if k != PROPOSAL
                         for t in row["sources"].values())
        lines += [f"Existing routes | {len(data['supplied'])} of {len(data['manifest'])} documents | "
                  + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())),
                  "Each existing route has nine open questions, including the clock. No savings estimate."]
    for name, row in report["checks"].items():
        if row["sources"]["correction-finished"]["state"] == "withdrawn":
            lines.append(f"Completion premise withdrawn for {name}.")
    offer = next(o for o in case["alternatives"] if o["id"] == PROPOSAL)
    lines.append(f"Hypothetical {PROPOSAL} | {money(offer['fixed'])}/month | "
                 f"{money(offer['perUnit'])} per row | "
                 f"{money(offer['transition'])} transition | {case['horizon']} months")
    for trial in case["trials"]:
        key = trial["id"]
        row = report["trials"][key]
        weight = trial["weights"].get("ease", 0)
        leaders = ", ".join(row["leaders"]) or "no existing leader"
        lines += ["", f"{key} | {trial['volume']} rows/month | ease {money(weight)} per point/month",
                  f"  {row['selection']} | {leaders}"]
        for name, option in row["alternatives"].items():
            reasons = option["failed"] + (option["unknown"] if report["scope"] == "simulation" else [])
            if reasons:
                lines.append(f"  {name} {option['status']} | " + ", ".join(reasons))
        comparisons = row["hypotheticalComparisons"][PROPOSAL]
        if not comparisons:
            lines.append(f"  {PROPOSAL} | no comparison")
            continue
        for leader, delta in comparisons.items():
            payback = delta["sustainedPaybackMonths"]
            when = "never" if payback is None else f"{payback} months"
            lines.append(f"  vs {leader} | net savings {money(delta['netSavings'])} | "
                         f"after preferences {money(delta['preferenceAdjustedSavings'])} | payback {when}")
        ranges = data["sensitivity"]["trials"][key]["proposals"][PROPOSAL]["breakEven"]
        for metric, label in [("netSavings", "cash"), ("preferenceAdjustedSavings", "after preferences")]:
            spans = [f"{s['minimum']} to {s['maximum']}" for s in ranges[metric]["allLeaders"]]
            lines.append(f"  Break-even or better ({label}) vs all leaders, rows/month | "
                         + (", ".join(spans) or "no qualifying range"))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modes = parser.add_subparsers(dest="mode", required=True)
    history = modes.add_parser("replay", help="inspect open evidence questions", allow_abbrev=False)
    history.add_argument("--document", action="append", nargs=2, metavar=("LABEL", "FILE"), default=[],
                         help="use an authorized local knowledge.json from the baseline manifest")
    model = modes.add_parser("simulate", help="vary independent synthetic inputs", allow_abbrev=False)
    model.add_argument("--unit-cost", type=int, action="append", default=[], metavar="CENTS",
                       help="proposal cents per flagged row, once (default 10)")
    model.add_argument("--trial", type=int, nargs=2, action="append", default=[], metavar=("ROWS", "WEIGHT"),
                       help="add a monthly volume and cents per ease point per month")
    model.add_argument("--withdraw", action="append", default=[], choices=("supervisor-queue", PROPOSAL),
                       help="withdraw the completion premise for this route")
    for mode in (history, model):
        mode.add_argument("--json", action="store_true", help="include the complete report and sensitivity")
    args = parser.parse_args()
    try:
        if args.mode == "replay":
            data = replay(args.document)
        else:
            if len(args.unit_cost) > 1 or len(args.withdraw) > 1:
                model.error("Supply --unit-cost and --withdraw at most once each")
            data = simulate(args.unit_cost[0] if args.unit_cost else 10, args.trial,
                            args.withdraw[0] if args.withdraw else None)
        if args.json:
            sys.stdout.buffer.write(encode(data))
        else:
            print(render(data))
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
