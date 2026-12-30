"""Trace registered dependency paths without supplying review decisions."""

import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType
from zipfile import BadZipFile, ZipFile

GOVERNANCE = "10026ed11cac7c27d96c6030121f6c55f38a16ea"
PLANNER = "1e4dbbb0bea27931955c8ae4b0b5c2eb761a1af3baa40127956ed7da7476f648"
REGISTER = "104b709b963bd8b54e95a9c05c5e9701eb4cb9eddef9d7d6666108fde8eadca4"
MAX_JSON = 1_048_576
MAX_MEMBER = 65_536


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _unique(pairs):
    data = dict(pairs)
    _require(len(data) == len(pairs), "duplicate JSON key")
    return data


def _constant(value):
    raise ValueError("nonfinite JSON constant")


def _decode(raw):
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_constant)
    except RecursionError as exc:
        raise ValueError("excessive JSON nesting") from exc


def load_json(path):
    """Read a bounded UTF-8 request with duplicate-key rejection."""
    with Path(path).open("rb") as fh:
        raw = fh.read(MAX_JSON + 1)
    _require(len(raw) <= MAX_JSON, "request too large")
    return _decode(raw)


def _members(kit):
    names = ["review/pins.json", "review/bindings.py", "review/DEPENDENCY_ARCHITECTURE.md"]
    kit = Path(kit)
    if kit.is_dir():
        for name in names:
            with (kit / name).open("rb") as fh:
                raw = fh.read(MAX_MEMBER + 1)
            _require(len(raw) <= MAX_MEMBER, f"oversized member {name}")
            yield raw
        return
    with ZipFile(kit) as archive:
        for name in names:
            matches = [row for row in archive.infolist() if row.filename == name]
            _require(len(matches) == 1, f"expected exactly one {name}")
            _require(matches[0].file_size <= MAX_MEMBER, f"oversized member {name}")
            yield archive.read(matches[0])


def _verified(kit):
    """Verify the executable and register against independent pins before loading either."""
    metadata, code, raw = _members(kit)
    pins = _decode(metadata)
    _require(type(pins) is dict and pins.get("governance") == GOVERNANCE and
             pins.get("register") == REGISTER and pins.get("planner") == PLANNER, "kit pin mismatch")
    _require(hashlib.sha256(code).hexdigest() == PLANNER, "planner digest mismatch")
    _require(hashlib.sha256(raw).hexdigest() == REGISTER, "register digest mismatch")
    planner = ModuleType("offline_kit_bindings")
    planner.__file__ = str(Path(kit).resolve() / "review/bindings.py")
    exec(compile(code, planner.__file__, "exec", dont_inherit=True), planner.__dict__)
    _require(planner.fingerprint_of(raw) == REGISTER, "unexpected register fingerprint")
    return planner, raw


def _fields(obj, names, label):
    _require(type(obj) is dict and set(obj) == set(names), f"wrong fields in {label}")


def _order(roots, visit):
    """Compute owner-first order once per visited scope, retaining a diagnostic cycle."""
    done, order, stack = set(), [], []

    def expand(key):
        if key in stack:
            cycle = stack[stack.index(key):] + [key]
            raise ValueError("dependency cycle " + " -> ".join(cycle))
        if key in done:
            return
        stack.append(key)
        for owner in sorted(visit(key)):
            expand(owner)
        stack.pop()
        done.add(key)
        order.append(key)

    for key in roots:
        expand(key)
    return order


def _paths(consumer, node, nodes):
    failures = []
    for owner, edge in sorted(node["inputs"].items()):
        if edge["failures"]:
            failures.append(dict(path=[owner, consumer], reasons=edge["failures"].copy()))
        if owner in nodes:
            for failure in nodes[owner]["failures"]:
                failures.append(dict(path=[*failure["path"], consumer],
                                     reasons=failure["reasons"].copy()))
    return failures


def plan(kit_path, request):
    """Replay every reachable output in the pinned register. Never accept reviews."""
    _fields(request, {"roots", "at", "scopes"}, "path request")
    roots, scopes, at = request["roots"], request["scopes"], request["at"]
    _require(type(roots) is list and roots and all(type(k) is str for k in roots)
             and len(set(roots)) == len(roots), "roots must be distinct consumers")
    _require(type(scopes) is dict and all(type(k) is str for k in scopes), "invalid scopes")
    planner, raw = _verified(kit_path)
    planner.instant(at)
    edges = planner.register(raw)
    outputs = dict(edges.keys())
    _require(len(outputs) == len(edges), "ambiguous output groups require a new scope format")
    _require(set(roots) <= outputs.keys(), "unknown root consumer")
    _require(set(scopes) <= outputs.keys(), "unknown consumer scope")
    direct = {}
    terminals = set()

    def visit(consumer):
        _require(consumer in scopes, f"missing scope for {consumer}")
        scope = scopes[consumer]
        _fields(scope, {"output", "conditions", "inputs"}, consumer)
        _require(scope["output"] == outputs[consumer], f"wrong output for {consumer}")
        identity = dict(consumer=consumer, output=scope["output"], register=REGISTER)
        single = dict(**identity, conditions=scope["conditions"], inputs=scope["inputs"])
        try:
            # The kit determines activation, pins, reasons, and immediate failures.
            result = planner.plan(raw, single, dict(**identity, reviews={}), at)
        except ValueError as exc:
            raise ValueError(f"{consumer} / {exc}") from exc
        for owner, edge in result["inputs"].items():
            if edge["pin"] is not None:
                _require(edge["pin"]["dataset"] == owner, f"input dataset mismatch for {owner}")
        direct[consumer] = copy.deepcopy(result)
        active = result["inputs"].keys()
        terminals.update(active - outputs.keys())
        return active & outputs.keys()

    order = _order(roots, visit)
    _require(set(order) == set(scopes), "unreachable consumer scope")
    nodes = {}
    for consumer in order:
        node = direct[consumer]
        node["direct_blocked"] = node["blocked"]
        node["failures"] = _paths(consumer, node, nodes)
        node["blocked"] = bool(node["failures"])
        nodes[consumer] = node
    summary = {
        consumer: dict(blocked=nodes[consumer]["blocked"],
                       failures=copy.deepcopy(nodes[consumer]["failures"]))
        for consumer in roots
    }
    return dict(governance=GOVERNANCE, register=REGISTER, planner=PLANNER, at=at,
                roots=summary, order=order, terminals=sorted(terminals), nodes=nodes,
                blocked=any(r["blocked"] for r in summary.values()), qualified=False, published=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path, help="Atlas archive or extracted directory")
    parser.add_argument("request", type=Path)
    args = parser.parse_args()
    try:
        report = plan(args.kit, load_json(args.request))
    except (ValueError, OSError, BadZipFile, RuntimeError) as exc:
        parser.error(str(exc))
    json.dump(report, sys.stdout, sort_keys=True, indent=2)
    print()


if __name__ == "__main__":
    main()
