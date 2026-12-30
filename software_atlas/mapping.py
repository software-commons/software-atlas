"""Host-scoped interpretations for index answers. No approval is discovered in data."""
from datetime import datetime, timezone
import re

from commons_engine import DataError, digest, encode, parse

NONDECISIVE = {"unknown", "unresolved", "invalid", "conflicting", "insufficient", "withdrawn",
               "unavailable", "inapplicable", "stale", "disputed", "unsupported", "retired"}


def require(ok, message):
    if not ok:
        raise DataError(message)


def fields(row, names):
    require(type(row) is dict and row.keys() == set(names.split()), "Expected fields " + names)


def fingerprint(value):
    return digest(encode(value))


def pin(value):
    require(type(value) is str and re.fullmatch("[0-9a-f]{64}", value), "Invalid SHA-256 pin")
    return value


def utc(value):
    require(type(value) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value),
            "Use UTC with whole seconds")
    return datetime.fromisoformat(value)


def now():
    return datetime.now(timezone.utc)


def validate_decision(decision):
    fields(decision, "receipts from until withdrawn rights applicability review")
    receipts = decision["receipts"]
    require(type(receipts) is list and receipts and receipts == sorted({pin(x) for x in receipts}),
            "Supply the sorted set of approved receipt digests")
    for name in ("rights", "applicability", "review"):
        pin(decision[name])
    require(utc(decision["from"]) < utc(decision["until"]), "Invalid mapping interval")
    if decision["withdrawn"] is not None:
        utc(decision["withdrawn"])


def validate_rule(rule):
    fields(rule, "option requirement request positive negative unknown reason decision")
    for name in ("option", "requirement", "reason"):
        value = rule[name]
        require(type(value) is str and value.strip() and value.isprintable(), "Expected mapping text")
    pin(rule["request"])
    seen = set()
    for category in ("positive", "negative", "unknown"):
        values = rule[category]
        require(type(values) is list, "Expected an outcome list")
        for value in values:
            require(type(value) is bool or type(value) is str and value.strip() and value.isprintable(),
                    "Only Boolean and named outcomes can be interpreted")
            require(value not in seen, "Duplicate or ambiguous outcome")
            require(category == "unknown" or type(value) is bool or value.strip().casefold() not in NONDECISIVE,
                    "Nondecisive outcomes must remain unknown")
            seen.add(value)
    require(len(set(map(type, seen))) <= 1, "Provide a single outcome type per rule")
    if rule["decision"] is not None:
        validate_decision(rule["decision"])


class MappingPlan:
    """A host-supplied file with a trusted digest, or inspection-only rules."""

    def __init__(self, raw, *, expected_sha256=None):
        require(type(raw) is bytes, "Expected mapping bytes")
        if expected_sha256 is not None:
            require(pin(expected_sha256) == digest(raw), "Unexpected mapping digest")
        self._raw = raw
        self._trusted = expected_sha256
        self._validate()

    def _validate(self):
        require(self._trusted is None or self._trusted == digest(self._raw), "Mapping changed")
        plan = parse(self._raw)
        fields(plan, "format scenario rules")
        require(plan["format"] == "atlas-mappings/1", "Unsupported mapping format")
        pin(plan["scenario"])
        require(type(plan["rules"]) is list and 0 < len(plan["rules"]) <= 4096, "Invalid rule count")
        rules = {}
        for row in plan["rules"]:
            validate_rule(row)
            require(row["decision"] is None or self._trusted is not None,
                    "Inspection mode cannot load review decisions")
            key = row["option"], row["requirement"]
            require(key not in rules, "Duplicate mapping")
            rules[key] = row
        return plan["scenario"], rules

    def bind(self, scenario):
        expected, rules = self._validate()
        require(expected == fingerprint(scenario), "Mapping refers to another scenario")
        requests = {(option["id"], key): item for option in scenario["alternatives"]
                    for key, item in option["checks"].items() if type(item) is dict and item.get("state") == "index"}
        for key, row in rules.items():
            require(key in requests and row["request"] == fingerprint(requests[key]),
                    "Mapping refers to a different index request")
        return rules, digest(self._raw)


def interpret(answer, rule, clock):
    """Keep what an operation returned separate from whether it can be used."""
    value = answer["value"]
    require(value is None or type(value) in (bool, str), "Map only Boolean or named operation outcomes")
    gaps = []
    if answer["status"] != "qualified":
        gaps.append("reader-" + answer["status"])
    if rule is None:
        return None, dict(meaning="unmapped", gaps=gaps + ["missing-mapping"])
    category = next((group for group in ("positive", "negative", "unknown")
                     if value in rule[group]), "unknown" if value is None else "unmapped")
    if category in ("unknown", "unmapped"):
        gaps.append("outcome-" + category)
    decision = rule["decision"]
    if decision is None:
        gaps.append("unreviewed-mapping")
    else:
        if clock < utc(decision["from"]):
            gaps.append("premature")
        if clock >= utc(decision["until"]):
            gaps.append("expired")
        if decision["withdrawn"] is not None and clock >= utc(decision["withdrawn"]):
            gaps.append("withdrawn")
        identities = [answer["identity"]] + [part["identity"] for part in answer["trace"]]
        receipts = set()
        for identity in identities:
            approval = identity["approval"]
            if approval and approval["replay_at"] is None:
                receipts.add(approval["receipt"])
            else:
                gaps.append("no-current-receipt")
        if sorted(receipts) != decision["receipts"]:
            gaps.append("receipt-mismatch")
    details = dict(meaning=category, gaps=sorted(set(gaps)), rule=rule)
    return (None if gaps else category == "positive"), details


def template(report):
    """Draft inspection-only rules from an evaluation, without inferring any meaning."""
    rules = []
    for option, checks in report["checks"].items():
        for requirement, trace in checks["sources"].items():
            request = trace.get("request")
            if request is None:
                continue
            value = trace.get("result", {}).get("value")
            if isinstance(value, str) and (not value.strip() or not value.isprintable()):
                value = None
            rules.append(dict(option=option, requirement=requirement, request=fingerprint(request),
                              positive=[], negative=[], unknown=[] if value is None else [value],
                              reason="Uninterpreted. Check the exact operation and record scope.", decision=None))
    require(rules, "No index requests in this scenario")
    plan = dict(format="atlas-mappings/1", scenario=report["sha256"], rules=rules)
    MappingPlan(encode(plan)).bind(report["scenario"])
    return plan
