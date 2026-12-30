"""Disconnected, unqualified invoice transfer exercise over pinned synthetic inputs."""
import argparse
from copy import deepcopy
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile

from commons_engine import Engine, VERSION, digest, encode, parse


ARCHIVE = "cc2bf57333fb22e8fbce9ecf19bb65c72890cc9ce8f64aa66ca95afa973eef06"
MODEL = "synthetic-invoice-path/1"
EVENTS = {"missing", "unknown", "conflicting", "withdrawn", "stale"}

# The left side names a reader argument. The right side names a scenario field.
# Fields without an equals sign use the same name on both sides.
ROUTES = {
    "offered": ("software", "release plan region day"),
    "plan-support": ("software", "release plan operation=sourceAction seats"),
    "apply-list-schedule": ("software", "plan region currency taxBasis period day purpose"),
    "execute": ("runtime", "engine edition host mode"),
    "bundled-library": ("runtime", "library revision=runtimeRevision"),
    "adapter-mode-enabled": ("integration", "adapter engine host enabled modules build"),
    "deployment-listed": ("integration", "adapter host path revision=platformRevision"),
    "transfer": ("integration", "sender receiver operation permitted preservesKey count"),
    "bind-call-signature": ("integration", "destination=receiver command=operation parameters "
                                            "unboundRequired revision=interfaceRevision"),
    "retry": ("integration", "link sameKey sameBody age"),
    "identify-contract": ("capability", "declaration operation=contract revision=contractRevision "
                                        "inputKind=kind effect acceptanceTests"),
    "accept-request": ("capability", "operation=ingress kind output authorized=canWrite count"),
    "satisfy-contract": ("capability", "minimum=count maximum=count requireUnique canWrite"),
    "resolve-retry-count": ("software-interface", "signature presence supplied resolved"),
    "allow-overwrite": ("software-interface", "flag canWrite revision=interfaceRevision"),
    "partial-import": ("software-interface", "exitCode written total=count"),
    "distinguish-timeout": ("failure", "attempt timedOut eventTick committed rejected"),
    "duplicate-possible": ("failure", "replyLost delay=age sameKey"),
    "recover-checkpoint": ("failure", "start continuous state"),
    "bound-incidence": ("failure", "cohort start=windowStart end=windowEnd complete exposed affected distinct"),
}
SEND = ("offered", "plan-support", "execute", "bundled-library", "adapter-mode-enabled",
        "deployment-listed", "transfer", "bind-call-signature", "identify-contract",
        "accept-request", "satisfy-contract")
RETRY = ("retry", "resolve-retry-count", "distinguish-timeout", "duplicate-possible")
RECOVERY = ("recover-checkpoint",)
DIAGNOSTICS = ("allow-overwrite", "partial-import", "apply-list-schedule", "bound-incidence")


def scenario():
    """Return new scenario data. Repeated names indicate deliberately shared inputs."""
    return dict(
        sender="book-2", receiver="ledger-3", operation="post", permitted=True,
        preservesKey=True, count=20, release="2.1", plan="team", region="north",
        day=8, sourceAction="export", seats=2, currency="cr", taxBasis="included",
        period="monthly", purpose="list", adapter="sync-2", engine="vm-4", host="abi-a",
        mode="jit", enabled=["interpreter", "jit"], modules=["stream"], build=9,
        edition="lang-2", library="text", runtimeRevision=3, path="native", platformRevision=6,
        parameters=["order-id", "entries", "memo"], unboundRequired=0, interfaceRevision=4,
        declaration="contract", contract="post-invoice", contractRevision=3, kind="invoice",
        effect="ledger-entry", acceptanceTests=4, ingress="import", output="receipt",
        canWrite=True, requireUnique=True, link="post-v1", sameKey=True, sameBody=True, age=40,
        signature="send-v2", presence="omitted", supplied=0, resolved=3,
        attempt="write-7", timedOut=True, eventTick=15, committed=True, rejected=False,
        replyLost=True, start=35, continuous=True, state="s2",
        flag="--replace", exitCode=3, written=4, cohort="queue-east", windowStart=10,
        windowEnd=17, complete=True, exposed=40, affected=1, distinct=True,
    )


@dataclass(frozen=True)
class FixtureSet:
    engines: dict
    pins: dict
    documents: dict
    cases: dict


def load(archive_path):
    """Read only the exact local ZIP. No extraction or code from the ZIP."""
    if VERSION != "1.2.0":
        raise ValueError("Use the isolated Commons Engine 1.2.0 reader")
    with Path(archive_path).open("rb") as stream:
        raw = stream.read(2 * 1024 * 1024)
    if digest(raw) != ARCHIVE:
        raise ValueError("Fixture archive digest mismatch")
    engines, pins, documents, cases = {}, {}, {}, {}
    with ZipFile(BytesIO(raw)) as archive:
        inventory = parse(archive.read("inventory.json"))
        for op, (domain, _) in ROUTES.items():
            repo = domain + "-index"
            project = inventory["projects"][repo]
            manifest = project["operations"][op]
            path = f"{repo}/{op}/"
            document = archive.read(path + "knowledge.json")
            example = archive.read(path + "cases.json")
            if digest(document) != manifest["json_sha256"] or digest(example) != manifest["cases_sha256"]:
                raise ValueError("Fixture bytes differ from inventory")
            engine = Engine(parse(document), sha256=manifest["document"])
            if engine.identity["dataset"] != repo + "-fixture-" + op:
                raise ValueError("Unexpected dataset")
            engines[op] = engine
            documents[op] = document
            cases[op] = parse(example)
            pins[op] = dict(manifest, repository=repo, revision=project["head"], path=path,
                            original_reader=inventory["engine"], original_commit=inventory["commit"])
    return FixtureSet(engines, pins, documents, cases)


def _check(inputs, events):
    template = scenario()
    if type(inputs) is not dict or not inputs.keys() <= template.keys():
        raise ValueError("Unexpected scenario fields")
    if type(events) is not dict or not events.keys() <= ROUTES.keys() or not all(
            type(v) is str and v in EVENTS for v in events.values()):
        raise ValueError("Unknown operation or change")
    for key, value in inputs.items():
        if value is None:
            continue
        if type(value) is not type(template[key]):
            raise ValueError("Wrong input type for " + key)
        if type(value) in (list, str):
            names = [value] if type(value) is str else value
            if len(names) > 100 or any(type(v) is not str or not v.strip() or len(v) > 256
                                       or not v.isprintable() for v in names):
                raise ValueError("Expected bounded, nonempty names")
        if type(value) is int and (value < 0 or value > 9_007_199_254_740_991):
            raise ValueError("Invalid nonnegative integer")


def _find(fixtures, op, inputs, event):
    _, spec = ROUTES[op]
    sources = {k.split("=")[0]: k.split("=")[-1] for k in spec.split()}
    args = {key: inputs.get(source) for key, source in sources.items()}
    if op == "adapter-mode-enabled":
        # Enabled alternatives cannot stand in for the selected runtime mode.
        sources["enabled"] = ["enabled", "mode"]
        mode = inputs.get("mode")
        if args["enabled"] is not None and mode is not None:
            args["enabled"] = [mode] if mode in args["enabled"] else []
        else:
            args["enabled"] = None
    args["id"] = "conflict" if event == "conflicting" else "premise"
    missing = sorted(k for k, value in args.items() if value is None)
    engine = fixtures.engines[op]
    response = None
    if event in ("withdrawn", "unknown"):
        # A private test derivative. Its identity remains distinct from the pinned input.
        document = parse(fixtures.documents[op])
        document["evidence"]["premise"]["status"] = event
        engine = Engine(document)
    if not missing and event != "missing":
        response = engine.run(op, **args)
        if response["status"] == "qualified" or response["identity"]["approval"] is not None:
            raise ValueError("Only unapproved fixture results are allowed")
    # A stale use is a consumer-side exclusion. Retain the original observation.
    value = None if event or missing else response["value"]
    status = event or ("missing-input" if missing else response["status"])
    return dict(pin=fixtures.pins[op], sources=sources, inputs=args, missing=missing,
                event=event, status=status, value=value, response=response)


def _group(findings, keys, checks=None):
    checks = checks or {}
    required = {op: op != "duplicate-possible" for op in keys}
    known = {op: findings[op]["value"] for op in keys}
    failed = [k for k, v in known.items() if v is not None and v is not required[k]]
    failed.extend(k for k, v in checks.items() if v is False)
    unresolved = [k for k, v in {**known, **checks}.items() if v is None]
    return dict(status="blocked" if failed else "unresolved" if unresolved else "conditional",
                failed=failed, unresolved=unresolved, required=required, scenario_checks=checks)


def evaluate(fixtures, inputs, *, events=None):
    """Simulate a direction, replay controls and independent diagnostic checks."""
    events = {} if events is None else events
    _check(inputs, events)
    findings = {op: _find(fixtures, op, inputs, events.get(op)) for op in ROUTES}
    send = _group(findings, SEND)
    budget = inputs.get("resolved")
    checks = {
        "retry-budget-positive": None if budget is None else budget > 0,
        "first-commit-observed": inputs.get("committed"),
        "reply-was-lost": inputs.get("replyLost"),
    }
    retry = _group(findings, SEND + RETRY, checks)
    recovery = _group(findings, RECOVERY)
    diagnostics = dict(status="observations", failed=[],
                       unresolved=[k for k in DIAGNOSTICS if findings[k]["value"] is None],
                       values={k: findings[k]["value"] for k in DIAGNOSTICS})
    groups = dict(send=send, retry=retry, recovery=recovery, diagnostics=diagnostics)
    # Detach all nested input and reader objects, even when a caller changes an earlier result.
    return deepcopy(dict(model=MODEL, qualified=False, reader=VERSION, archive_sha256=ARCHIVE,
                         inputs=inputs, inputs_sha256=digest(encode(inputs)), events=events,
                         status=send["status"], failed=send["failed"], unresolved=send["unresolved"],
                         groups=groups, findings=findings,
                         limits=["Synthetic direction and explicit operation mappings only.",
                                 "The link retry window and duplicate hazard are separate conditions.",
                                 "A negative hazard screen cannot establish exactly-once delivery.",
                                 "No execution, authorization, certification or live compatibility follows."]))


def controls(fixtures):
    """Check the original annotated cases and the composed counterexamples."""
    verified = {}
    for op, rows in fixtures.cases.items():
        for row in rows:
            answer = fixtures.engines[op].run(op, **row["inputs"])
            observed = {k: answer[k] for k in ("status", "value")}
            if row["operation"] != op or encode(observed) != encode(row["expect"]):
                raise ValueError("Case changed for " + op)
        verified[op] = len(rows)

    baseline = evaluate(fixtures, scenario())
    trials = {}
    for case, change, events, group, expected in [
        ("directed", {}, {}, "send", "conditional"),
        ("reverse", dict(sender="ledger-3", receiver="book-2"), {}, "send", "blocked"),
        ("maximum", dict(count=50), {}, "send", "conditional"),
        ("too-many", dict(count=51), {}, "send", "blocked"),
        ("key-lost", dict(preservesKey=False), {}, "send", "blocked"),
        ("permission-and-gap", dict(permitted=False), {"execute": "withdrawn"}, "send", "blocked"),
        ("stale", {}, {"transfer": "stale"}, "send", "unresolved"),
        ("dispute", {}, {"transfer": "conflicting"}, "send", "unresolved"),
        ("missing", {}, {"accept-request": "missing"}, "send", "unresolved"),
        ("unknown", {}, {"adapter-mode-enabled": "unknown"}, "send", "unresolved"),
        ("retry-59", dict(age=59), {}, "retry", "conditional"),
        ("retry-60", dict(age=60), {}, "retry", "blocked"),
        ("retry-119", dict(age=119), {}, "retry", "blocked"),
        ("retry-120", dict(age=120), {}, "retry", "blocked"),
        ("body-change", dict(sameBody=False), {}, "retry", "blocked"),
        ("log-gap", dict(continuous=False), {}, "recovery", "blocked"),
    ]:
        report = evaluate(fixtures, scenario() | change, events=events)
        result = report["groups"][group]
        if result["status"] != expected:
            raise ValueError("Unexpected outcome for " + case)
        affected = [op for op, item in report["findings"].items() if item != baseline["findings"][op]]
        trials[case] = dict(group=group, status=result["status"], failed=result["failed"],
                            unresolved=result["unresolved"], changed=sorted(affected),
                            changes=change, events=events, result_sha256=digest(encode(report)))
    return dict(qualified=False, reader=VERSION, archive_sha256=ARCHIVE,
                baseline_sha256=digest(encode(baseline)), annotated=verified, trials=trials)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--controls", action="store_true")
    args = parser.parse_args()
    try:
        fixtures = load(args.archive)
        result = controls(fixtures) if args.controls else evaluate(fixtures, scenario())
        sys.stdout.buffer.write(encode(result))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
