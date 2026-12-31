"""Inspect a historical exercise across eight domains. No receipt or mapping is accepted."""
import argparse
from pathlib import Path
import sys

from commons_engine import DataError, Engine, VERSION, digest, encode, parse
from software_atlas import evaluate


HERE = Path(__file__).resolve().parent
SOURCE = "eb7f288cd4744d24d4be2cef77e4f7e2c94ea0a2e140b70b2c069123987e7c53"
MANIFEST = "8134f24c9c3feeda30ea98ea5e8f3b46a04ab27fe11d5ad8ff9673ae899856a6"
CLOCK = "No verified rule establishes whether elapsed time includes all waits."
QUESTIONS = {
    "capability": ("satisfy-contract", "Can this caller meet the write and batch conditions for one effect?"),
    "observation": ("comparable-series", "Are the two seven-day observation windows comparable under the fixture rule?"),
    "software": ("match-product", "Does the stated build match the specified desktop editor identity?"),
    "workflow": ("allow-handoff", "Is a handoff to review allowed at this attempt?"),
    "workload": ("serve-mix", "Can these limits cover the specified users, exception slots and payload?"),
}


def require(ok, message):
    if not ok:
        raise DataError(message)


def pinned(name, expected):
    value = parse((HERE / name).read_bytes())
    require(digest(encode(value)) == expected, f"Unexpected {name}")
    return value


def conditions(option):
    """Independent, fictional premises for the five fixture questions."""
    simple = option == "plain-copy"
    retry = option == "cancelled-retry"
    record = "conflict" if option == "dual-log" else "premise"
    return {
        "capability": dict(id=record, minimum=1, maximum=40, requireUnique=True, canWrite=not simple),
        "observation": dict(id=record, metric="elapsed-ms", population="operators",
                            method="clock", start=13 if simple else 14, duration=7),
        "software": dict(id=record, provider="forge", kind="plugin" if simple else "application",
                         namespace="desktop", package="editor", build=3 if retry else 8),
        "workflow": dict(id=record, sender="intake", recipient="intake" if simple else "review",
                         prior="check", attempt=3 if retry else 1),
        "workload": dict(id=record, users=8, exceptions=2 if simple else 4, bytes=2048 if retry else 4096),
    }


def scenario():
    """Reuse the original synthetic costs and attempts after import, with a new scope."""
    inputs = pinned("baseline-inputs.json", MANIFEST)
    case = pinned("scenario.json", SOURCE)
    case.update(id="post-import-baseline", scope="evidence")
    original = [r for r in case["requirements"] if r["domain"] in {"task", "context", "measurement"}]
    case["requirements"] = sorted(original + [
        dict(id=operation, domain=domain, question=question)
        for domain, (operation, question) in QUESTIONS.items()
    ], key=lambda row: row["domain"])
    for option in case["alternatives"]:
        checks = {key: option["checks"][key] for key in ("matched-setting", "can-correct", "correction-finished")}
        checks["same-clock"] = dict(state="unknown", value=None, source=CLOCK)
        for domain, arguments in conditions(option["id"]).items():
            pin = inputs[domain]
            operation = QUESTIONS[domain][0]
            checks[operation] = dict(state="index", package=domain, dataset=pin["dataset"],
                                     edition=pin["edition"], digest=pin["sha256"],
                                     operation=operation, inputs=arguments)
        option["checks"] = checks
    return case


def documents(files, pins):
    paths = {}
    for label, path in files:
        domain = "context" if label == "context-replay" else label
        require(domain in pins and label != "context", "Unknown document. Context requires context-replay.")
        require(domain not in paths, f"Duplicate document for {domain}")
        paths[domain] = Path(path)
    engines = {}
    for domain, path in paths.items():
        pin = pins[domain]
        with path.open("rb") as stream:
            data = stream.read(pin["size"] + 1)
        require(digest(data) == pin["raw_sha256"], f"Expected the pinned {domain} knowledge.json")
        engines[domain] = (domain, Engine(parse(data), sha256=pin["sha256"]))
    return engines


def compare(files):
    require(VERSION == "1.2.0", "Use the Atlas reader pin")
    pins = pinned("baseline-inputs.json", MANIFEST)
    engines = documents(files, pins)
    report = evaluate(scenario(), engines=engines)
    for check in report["checks"].values():
        require(not check["passed"] and not check["failed"] and len(check["unknown"]) == 9,
                "Unexpected evidence decision")
        for trace in check["sources"].values():
            if "result" in trace:
                require(trace["state"] in {"unqualified", "unresolved", "conflicting"}
                        and trace["result"]["identity"]["approval"] is None, "Unexpected approval")
    for trial in report["trials"].values():
        require(trial["selection"] == "abstain" and not trial["leaders"], "Unexpected ranking")
    return dict(scope="Historical exercise only. Context is on hold. No approved inputs or mappings.",
                reader=VERSION, supplied=sorted(engines), manifest=pins, report=report)


def cell(trace):
    if trace["state"] == "unknown":
        return "open"
    if trace["state"] == "absent":
        return "missing"
    answer = trace["result"]
    if answer["status"] != "unqualified":
        return answer["status"]
    return "U/" + {True: "yes", False: "no", None: "null"}.get(answer["value"], answer["value"])


def render(result):
    report = result["report"]
    options = [row["id"] for row in report["scenario"]["alternatives"]]

    def line(label, values):
        return f"{label:<22}" + " ".join(f"{v:>16}" for v in values)

    lines = [result["scope"], f"Supplied {len(result['supplied'])} of 7 documents. No option can be ranked.",
             "U/ means unqualified. Other reader statuses appear directly.",
             "missing = document omitted. open = " + CLOCK, "", line("Domain", options)]
    for requirement in report["scenario"]["requirements"]:
        key = requirement["id"]
        label = requirement["domain"]
        if label == "task":
            label += " / eligible" if key == "can-correct" else " / assess"
        lines.append(line(label, [cell(report["checks"][o]["sources"][key]) for o in options]))
    lines += ["", "Synthetic monthly capacity can exclude an option even with evidence gaps."]
    for name, trial in report["trials"].items():
        lines.append(line(name + " / " + trial["selection"],
                          [trial["alternatives"][o]["status"] for o in options]))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--document", action="append", nargs=2, metavar=("LABEL", "FILE"), default=[],
                        help="supply one locally authorized knowledge.json per label")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true", help="include the full Atlas report and document pins")
    mode.add_argument("--scenario", action="store_true", help="emit the synthetic scenario alone")
    args = parser.parse_args()
    try:
        if args.scenario:
            if args.document:
                parser.error("The scenario is independent of local documents. Omit --document.")
            sys.stdout.buffer.write(encode(scenario()))
            return
        result = compare(args.document)
        if args.json:
            sys.stdout.buffer.write(encode(result))
        else:
            print(render(result))
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
