"""Exercise a synthetic invoice route and trace its unqualified dependencies offline."""
import argparse
from copy import deepcopy
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from commons_engine import digest, encode, parse
from software_atlas import evaluate

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import path_plan
import path_transfer
from transaction import Ledger, LostReply, Refusal, ROUTE, encode_csv, sample

EXAMPLES = {
    "invoices": "bbfcf6bd310cb42013add130a442a9a2ef8e489c8d014afaca2f928dd41d187f",
    "improvement": "64aad372a365e882e030543ed7300d637868b3eede18ba31542a2e44e5135a75",
}


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def trial_at(age, fixtures):
    """Issue a real write, lose its reply, then ask whether the same request is safe."""
    check(type(age) is int and 0 <= age <= 10**12, "Invalid elapsed ticks")
    case = path_transfer.scenario()
    check((case["sender"], case["receiver"], case["operation"]) == ROUTE, "Unexpected route")
    originals = sample(case["count"])
    wire = encode_csv(originals)
    with TemporaryDirectory() as tmp:
        location = Path(tmp)
        db = Ledger(location)
        try:
            db.submit(originals, wire, "write-7", 0, permitted=case["permitted"], fault="lost-reply")
        except LostReply:
            pass
        else:
            raise ValueError("Reply-loss simulation failed")
        db = Ledger(location)
        prior = db.snapshot()
        check(len(prior["receipts"]) == 1 and len(prior["lines"]) == len(originals), "Lost commit")
        receipt = prior["receipts"][0]
        inputs = case | dict(age=age, sameKey=receipt[0] == case["attempt"],
                             sameBody=receipt[1] == digest(wire), committed=True, replyLost=True)
        simulated = path_transfer.evaluate(fixtures, inputs)
        group = simulated["groups"]["retry"]
        # Exercise the database boundary independently of the model, even for negative cases.
        try:
            outcome = db.submit(originals, wire, "write-7", age)["state"]
        except Refusal as exc:
            outcome = str(exc)
        final = db.snapshot()
        check(final["lines"] == prior["lines"] and len(final["receipts"]) == 1, "Duplicate effects")
        check(final["lines"] == sorted((*r.fields(), "write-7") for r in originals), "Lost a field")
        if outcome != "replayed":
            check(final == prior, "Refusal changed the ledger")
        check((outcome, group["status"]) in {("replayed", "conditional"),
                                            ("reconcile-before-retry", "blocked")}, "Different retry outcomes")
        return dict(age=age, link=simulated["findings"]["retry"]["value"],
                    duplicate_hazard=simulated["findings"]["duplicate-possible"]["value"],
                    combined=group, database=outcome, wire_sha256=receipt[1], rows=receipt[4],
                    total_minor=receipt[5], effects=len(final["receipts"]),
                    model_sha256=digest(encode(simulated)))


def fault_trials(fixtures):
    trials = {}
    cases = {
        "reverse": (dict(sender="ledger-3", receiver="book-2"), {}, "wrong-direction-or-operation"),
        "loss": (dict(preservesKey=False), {}, "source-mismatch"),
        "denied-with-withdrawal": (dict(permitted=False), {"execute": "withdrawn"}, "permission-required"),
        "maximum": (dict(count=50), {}, "committed"),
        "too-large": (dict(count=51), {}, "above-capacity"),
        "withdrawal-only": ({}, {"execute": "withdrawn"}, "committed"),
    }
    for label, (delta, events, expected) in cases.items():
        inputs = path_transfer.scenario() | delta
        rows = sample(inputs["count"])
        payload = rows if inputs["preservesKey"] else (replace(rows[0], invoice_id="1"), *rows[1:])
        simulation = path_transfer.evaluate(fixtures, inputs, events=events)
        with TemporaryDirectory() as tmp:
            db = Ledger(Path(tmp))
            try:
                result = db.submit(rows, encode_csv(payload), inputs["attempt"], 0,
                                   route=(inputs["sender"], inputs["receiver"], inputs["operation"]),
                                   permitted=inputs["permitted"])["state"]
            except Refusal as exc:
                result = str(exc)
            check(result == expected, "Unexpected transport result for " + label)
            snapshot = db.snapshot()
            check(len(snapshot["lines"]) == (len(rows) if result == "committed" else 0), "Wrong row count")
            check(len(snapshot["receipts"]) == int(result == "committed"), "Wrong receipt count")
            trials[label] = dict(database=result, rows=len(snapshot["lines"]), events=events, changes=delta,
                                 model=simulation["groups"]["send"], model_sha256=digest(encode(simulation)))
    return trials


def read_example(kit, name):
    key = "examples/" + name + ".json"
    if kit.is_dir():
        with (kit / key).open("rb") as fh:
            raw = fh.read(256 * 1024 + 1)
    else:
        with ZipFile(kit) as archive:
            check(archive.namelist().count(key) == 1, "Expected a unique " + key)
            with archive.open(key) as fh:
                raw = fh.read(256 * 1024 + 1)
    check(digest(raw) == EXAMPLES[name], "Unexpected scenario bytes for " + name)
    return parse(raw)


def compare_examples(kit, fixtures, findings):
    """Compare independent assumptions with an unapproved direct index request."""
    check(version("software-commons-atlas") == "0.1.0.dev2", "Use the matching Atlas environment")
    operation = "transfer"
    engine = fixtures.engines[operation]
    identity = engine.identity
    request = dict(state="index", package=operation, dataset=identity["dataset"],
                   edition=identity["edition"], digest=identity["sha256"], operation=operation,
                   inputs=findings[operation]["inputs"])
    summary = {}
    for name in EXAMPLES:
        original = read_example(kit, name)
        trials = {}
        for label in ("assumed-fit", "assumed-loss", "inspection", "evidence"):
            scenario = deepcopy(original)
            choice = next(row for row in scenario["alternatives"] if row["id"] == "verified-path")
            if label == "assumed-loss":
                choice["checks"]["handoff"] = dict(state="assumption", value=False,
                                                     source="What if the connector strips leading zeros?")
            if label in ("inspection", "evidence"):
                choice["checks"]["handoff"] = request
            if label == "evidence":
                scenario["scope"] = "evidence"
            report = evaluate(scenario, engines={operation: ("integration", engine)})
            current = report["trials"]["stated"]
            check_data = report["checks"]["verified-path"]
            if label in ("inspection", "evidence"):
                trace = check_data["sources"]["handoff"]
                check("handoff" in check_data["unknown"], "Unapproved transfer qualified")
                check(trace["result"] == findings[operation]["response"], "Different reader responses")
            if label == "evidence":
                check(all(t["selection"] == "abstain" for t in report["trials"].values()),
                      "No baseline is qualified")
            trials[label] = dict(leaders=current["leaders"], selection=current["selection"],
                                 route=current["alternatives"]["verified-path"]["status"],
                                 scope=report["scope"], unknown=check_data["unknown"],
                                 failed=check_data["failed"], report_sha256=digest(encode(report)),
                                 comparisons=current["hypotheticalComparisons"])
        summary[name] = trials
    return summary


def run(kit, examples):
    request = path_plan.load_json(HERE / "example.json")
    graph = path_plan.plan(kit, request)
    fixtures = path_transfer.load(examples)
    controls = path_transfer.controls(fixtures)
    route = path_transfer.evaluate(fixtures, path_transfer.scenario())
    domains = sorted({row["pin"]["repository"] for row in route["findings"].values()})
    check(set(domains) <= set(graph["order"]), "A tested operation has no active owner")
    check(graph["blocked"] and not graph["qualified"] and not route["qualified"], "Unexpected qualification")
    cases = [trial_at(tick, fixtures) for tick in (0, 40, 59, 60, 70, 119, 120)]
    return dict(format="atlas-transfer-rehearsal/1", qualified=False, inputs=EXAMPLES,
                dependency_plan=graph, route=route, controls=controls, owners=domains,
                retries=cases, transfers=fault_trials(fixtures),
                comparisons=compare_examples(kit, fixtures, route["findings"]))


def describe(result):
    print("INVOICE TRANSFER   |   Local synthetic exercise   |   No qualified decisions")
    print("book-2 -> ledger-3   |   post   |   CSV to SQLite")
    print()
    print("Age    Link permits    Duplicate hazard    Database response            Effects")
    for row in result["retries"]:
        print(f"{row['age']:>3}    {str(row['link']):<16}{str(row['duplicate_hazard']):<20}"
              f"{row['database']:<29}{row['effects']}")
    print("\nTransfer                   Database                       Model")
    for key, row in result["transfers"].items():
        print(f"{key:<27}{row['database']:<31}{row['model']['status']}")
    print("\nAtlas selection at the stated volume")
    for key, row in result["comparisons"]["invoices"].items():
        print(f"{key:<27}{', '.join(row['leaders']) or 'abstain':<31}connector {row['route']}")
    graph = result["dependency_plan"]
    gaps = graph["roots"]["integration-index"]["failures"]
    print(f"\n{len(gaps)} unreviewed paths to the endpoint. All controls are local.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path, help="Atlas archive or extracted kit")
    parser.add_argument("examples", type=Path, help="Exact index-examples.zip")
    parser.add_argument("--json", action="store_true", help="Emit the complete machine-readable trace")
    parser.add_argument("--check", action="store_true", help="Compare with the recorded scenario digest")
    args = parser.parse_args()
    try:
        report = run(args.kit, args.examples)
        raw = encode(report)
        if args.check:
            expected = path_plan.load_json(HERE / "expected.json")
            check(digest(raw) == expected["sha256"], "Rehearsal digest differs")
        if args.json:
            sys.stdout.buffer.write(raw)
        else:
            describe(report)
            print("Trace SHA-256", digest(raw))
    except (OSError, ValueError, BadZipFile) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
