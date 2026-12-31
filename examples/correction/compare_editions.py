"""Rehearse one specific Task Index change without accepting any mapping."""
import argparse
from copy import deepcopy
from pathlib import Path
import sys

from commons_engine import DataError, Engine, VERSION, digest, encode, parse
from software_atlas import MappingPlan, evaluate
from software_atlas.mapping import template


HERE = Path(__file__).resolve().parent
OLD = "1.0.1"
NEW = "1.0.2"
PRODUCT = {
    OLD: "b9e65b90efa956be0a36b808b4ab4226876d5283e466e00fd92003b0bb763916",
    NEW: "37ba0116aaee665b7edef568686271b5404338b0d6cb65af06b1ce2208909723",
}
SCENARIO = {
    OLD: "a0525363f43cf23a230ab3565690230f00a8e1daed202787fee87f8eae9e1d95",
    NEW: "eb7f288cd4744d24d4be2cef77e4f7e2c94ea0a2e140b70b2c069123987e7c53",
}


def require(ok, message):
    if not ok:
        raise DataError(message)


def requests(scenario):
    for option in scenario["alternatives"]:
        for key, check in option["checks"].items():
            if check.get("package") == "task":
                yield option["id"], key, check


def scenarios():
    # Reconstruct the earlier input locally. Never edit the example on disk.
    current = parse((HERE / "scenario.json").read_bytes())
    require(digest(encode(current)) == SCENARIO[NEW], "Expected the correction exercise")
    prior = deepcopy(current)
    for _, _, check in requests(prior):
        check.update(edition=OLD, digest=PRODUCT[OLD])
    require(digest(encode(prior)) == SCENARIO[OLD], "Unexpected prior scenario")
    return {OLD: prior, NEW: current}


def load(path, edition):
    with path.open("rb") as stream:
        raw = stream.read(2_100_001)  # Both exact files are smaller than 2.1 MB.
    require(digest(raw) == PRODUCT[edition], f"Expected the exact Task {edition} knowledge.json")
    return Engine(parse(raw), sha256=PRODUCT[edition])


def compare(earlier, later):
    require(VERSION == "1.2.0", "Use the Atlas reader pin")
    inputs = scenarios()
    engines = {OLD: load(earlier, OLD), NEW: load(later, NEW)}
    reports = {}
    drafts = {}
    for edition in (OLD, NEW):
        report = evaluate(inputs[edition], engines={"task": ("task", engines[edition])})
        require(report["sha256"] == SCENARIO[edition], "Scenario mismatch")
        require(all(t["selection"] == "abstain" for t in report["trials"].values()),
                "Unexpected decision")
        reports[edition] = report
        drafts[edition] = template(report)
    stale = MappingPlan(encode(drafts[OLD]))
    stale.bind(inputs[OLD])
    try:
        stale.bind(inputs[NEW])
    except DataError:
        pass
    else:
        raise DataError("Earlier plan still applies")

    changes = []
    for option, key, _ in requests(inputs[NEW]):
        pair = {}
        for edition, report in reports.items():
            checks = report["checks"][option]
            result = checks["sources"][key]["result"]
            require(key in checks["unknown"] and result["status"] == "unqualified"
                    and result["identity"]["approval"] is None, "Unexpected Task disposition")
            pair[edition] = result
        before, after = pair[OLD], pair[NEW]
        require(all(before[k] == after[k] for k in ("operation", "operation_sha256", "input_sha256")),
                "Changed operation or inputs")
        require(all(len(answer["trace"]) == 1 for answer in pair.values()), "Unexpected dependencies")
        evidence = {v: digest(encode(a["trace"][0]["evidence"])) for v, a in pair.items()}
        changes.append(dict(option=option, requirement=key, operation=after["operation"],
                            operation_sha256=after["operation_sha256"], input_sha256=after["input_sha256"],
                            values={v: a["value"] for v, a in pair.items()}, evidence_sha256=evidence))
    return dict(reader=VERSION, scenarios=SCENARIO, documents=PRODUCT, decisions="abstain",
                task_status="unqualified", changes=changes, new_template=drafts[NEW])


def render(report):
    lines = [f"Task {OLD} to {NEW}  |  unqualified  |  both trials abstain",
             "Alternative         Operation   Earlier       Later         Evidence"]
    for change in report["changes"]:
        status = "same" if len(set(change["evidence_sha256"].values())) == 1 else "changed"
        values = change["values"]
        lines.append(f"{change['option']:20}{change['operation']:12}{values[OLD]:14}{values[NEW]:14}{status}")
    lines.append("Prior mapping rejected. Review the new requests before interpreting any answer.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("earlier", type=Path, help=f"Task {OLD} knowledge.json")
    parser.add_argument("later", type=Path, help=f"Task {NEW} knowledge.json")
    parser.add_argument("--json", action="store_true", help="include fingerprints and a fresh mapping template")
    args = parser.parse_args()
    try:
        report = compare(args.earlier, args.later)
    except OSError:
        parser.exit(1, "Cannot read both local inputs and the exercise.\n")
    except DataError as exc:
        parser.exit(1, f"Comparison stopped. {exc}\n")
    if args.json:
        sys.stdout.buffer.write(encode(report))
    else:
        print(render(report))


if __name__ == "__main__":
    main()
