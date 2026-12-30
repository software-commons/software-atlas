"""Atlas scenario format 1. Keep estimates and checked index answers distinct."""
from datetime import date
import re

from commons_engine import DataError, Engine, digest, encode, parse
from . import mapping as mapping_rules
from .mapping import MappingPlan, interpret

BASE = {"capability", "context", "measurement", "observation", "software",
        "task", "workflow", "workload"}
DOMAINS = BASE | set(("algorithm cognition-and-affect computer-architecture computing-concept "
                      "data-model engineering-practice failure format instructional-method "
                      "integration interaction-pattern language license motor-control perception "
                      "platform protocol runtime software-design software-interface specification").split())
KINDS = {"current", "simpler", "product", "combination", "adoption", "proposal"}
MISSING = {"absent", "incompatible", "disputed", "stale", "withdrawn", "unknown"}
MAXIMUM = 9_007_199_254_740_991


def require(ok, message):
    if not ok:
        raise DataError(message)


def fields(value, names, where):
    require(type(value) is dict and set(value) == set(names.split()), f"Invalid fields at {where}")


def text(value):
    require(type(value) is str and value.strip() and value.isprintable(), "Expected nonempty text")
    return value


def integer(value, minimum=0):
    require(type(value) is int and minimum <= value <= MAXIMUM, "Integer outside range")
    return value


def unique(rows, label):
    require(type(rows) is list and rows, f"Missing {label}")
    result = {}
    for row in rows:
        require(type(row) is dict, f"Invalid {label}")
        key = text(row.get("id"))
        require(key not in result, f"Duplicate {label} {key}")
        result[key] = row
    return result


def evidence(item, domain, engines, rule):
    """Never let a scenario supply its own certified outcome or choose files to open."""
    if item is None:
        return None, {"state": "absent"}
    require(type(item) is dict, "Expected evidence object")
    state = text(item.get("state"))
    if state == "index":
        fields(item, "state package dataset edition digest operation inputs", domain)
        token = text(item["package"])
        for key in ("dataset", "edition", "operation"):
            text(item[key])
        require(re.fullmatch("[0-9a-f]{64}", text(item["digest"])), "Invalid document digest")
        require(type(item["inputs"]) is dict, "Expected operation inputs")
        if token not in engines:
            return None, {"state": "absent", "request": item,
                          "interpretation": {"meaning": "unavailable", "gaps": ["missing-package"], "rule": rule}}
        owner, engine = engines[token]
        require(isinstance(engine, Engine), "Expected a trusted host engine")
        identity = engine.identity
        require(owner == domain and identity["dataset"] == item["dataset"] and
                identity["edition"] == item["edition"] and identity["sha256"] == item["digest"],
                f"Owner, release or digest mismatch for {token}")
        answer = engine.run(item["operation"], **item["inputs"])
        return None, {"state": answer["status"], "request": item, "result": answer}
    fields(item, "state value source", domain)
    text(item["source"])
    require(state in MISSING | {"assumption", "hypothesis"}, "Unverified evidence state")
    if state in MISSING:
        require(item["value"] is None, "Unusable evidence must have a null value")
    else:
        require(type(item["value"]) is bool, "Expected true or false")
    return item["value"], item


def validate(scenario):
    fields(scenario, "format id date scope currency horizon unit requirements alternatives trials", "scenario")
    require(scenario["format"] == "atlas/1", "Unsupported scenario version")
    text(scenario["id"])
    require(text(scenario["scope"]) in {"simulation", "evidence"}, "Invalid scope")
    require(re.fullmatch("[A-Z]{3}", text(scenario["currency"])), "Expected currency code")
    require(date.fromisoformat(text(scenario["date"])).isoformat() == scenario["date"], "Use YYYY-MM-DD")
    integer(scenario["horizon"], 1)
    text(scenario["unit"])
    requirements = unique(scenario["requirements"], "requirement")
    domains = set()
    for row in requirements.values():
        fields(row, "id domain question", "requirement")
        text(row["question"])
        require(text(row["domain"]) in DOMAINS, "Unknown domain")
        domains.add(row["domain"])
    require(BASE <= domains, "Missing domains " + ", ".join(sorted(BASE - domains)))
    choices = unique(scenario["alternatives"], "alternative")
    for key, option in choices.items():
        fields(option, "id kind checks fixed perUnit transition capacity ratings source", key)
        require(text(option["kind"]) in KINDS, "Unknown option kind")
        require(option["kind"] != "combination" or "integration" in domains,
                "Combinations require an integration check")
        text(option["source"])
        for field in ("fixed", "perUnit", "transition", "capacity"):
            if option[field] is not None:
                integer(option[field])
        require(type(option["ratings"]) is dict, "Expected ratings")
        for rating, value in option["ratings"].items():
            text(rating)
            require(integer(value) <= 10, "Ratings must be from zero to ten")
        require(type(option["checks"]) is dict and set(option["checks"]) <= requirements.keys(),
                "Unexpected check")
    require(any(o["kind"] == "current" for o in choices.values()), "Include the current approach")
    trials = unique(scenario["trials"], "trial")
    for trial in trials.values():
        fields(trial, "id volume weights", "trial")
        integer(trial["volume"])
        require(type(trial["weights"]) is dict, "Invalid weights")
        for key, amount in trial["weights"].items():
            text(key)
            integer(amount)
    return requirements, choices, trials


def assess(option, readings, engines, scope, mappings, clock):
    passed, failures, unknown, sources = [], [], [], {}
    for key, (value, trace) in readings.items():
        if "result" in trace:
            binding = mappings.get((option["id"], key))
            value, trace["interpretation"] = interpret(trace["result"], binding, clock)
            if value is not None:
                # Bracket the shared instant with reader checks of every decisive
                # receipt, including any dependencies that appear only in traces.
                item = trace["request"]
                _, engine = engines[item["package"]]
                replay = engine.run(item["operation"], **item["inputs"])
                require(encode(replay) == encode(trace["result"]), "Reader changed during evaluation")
        sources[key] = trace
        if trace["state"] == "hypothesis":
            require(option["kind"] == "proposal", "Only proposals may use hypothetical features")
        if trace["state"] == "assumption" and scope != "simulation":
            value = None
        if value is False:
            failures.append(key)
        elif value is None:
            unknown.append(key)
        else:
            passed.append(key)
    return {"passed": sorted(passed), "failed": sorted(failures),
            "unknown": sorted(unknown), "sources": sources}


def cost(option, checks, trial, horizon):
    failed = list(checks["failed"])
    gaps = list(checks["unknown"])
    if option["capacity"] is None:
        gaps.append("monthly capacity")
    elif option["capacity"] < trial["volume"]:
        failed.append("monthly capacity")
    for key in ("fixed", "perUnit", "transition"):
        if option[key] is None:
            gaps.append("cost." + key)
    for key, weight in trial["weights"].items():
        if weight and key not in option["ratings"]:
            gaps.append("rating." + key)
    result = {"failed": failed, "unknown": gaps, "kind": option["kind"]}
    if failed or gaps:
        result["status"] = "excluded" if failed else "unresolved"
        return result
    monthly = integer(option["fixed"] + option["perUnit"] * trial["volume"])
    total = integer(monthly * horizon + option["transition"])
    credit = integer(sum(option["ratings"].get(k, 0) * w for k, w in trial["weights"].items()) * horizon)
    result.update(status="eligible", monthly=monthly, transition=option["transition"], total=total,
                  preferenceCredit=credit, adjustedCost=total-credit)
    return result


def improvement(candidate, baseline, proposal, incumbent, horizon):
    monthly = incumbent["monthly"] - proposal["monthly"]
    extra = proposal["transition"] - incumbent["transition"]
    # Savings over H months = intercept + slope * volume.
    intercept = (baseline["fixed"] - candidate["fixed"]) * horizon - extra
    slope = (baseline["perUnit"] - candidate["perUnit"]) * horizon
    if slope > 0:
        volume = {"minimum": max(0, -(intercept // slope))}
    elif slope < 0:
        volume = {"maximum": intercept // -slope} if intercept >= 0 else {"never": True}
    else:
        volume = {"all": True} if intercept >= 0 else {"never": True}
    # Credits can make a ranking cost negative, so two valid costs can
    # differ by more than the largest portable amount.
    adjusted = integer(incumbent["adjustedCost"] - proposal["adjustedCost"], -MAXIMUM)
    return {"monthlySavings": monthly, "extraTransition": extra,
            "netSavings": incumbent["total"] - proposal["total"],
            "preferenceAdjustedSavings": adjusted,
            "sustainedPaybackMonths": None if monthly < 0 or (monthly == 0 and extra > 0)
            else 0 if extra <= 0 else (extra + monthly - 1) // monthly,
            "costBreakEvenVolume": volume,
            "commonCapacity": min(candidate["capacity"], baseline["capacity"])}


def evaluate(scenario, *, engines=None, mapping=None):
    """Evaluate local inputs. Host mappings and approved readers are separate from the scenario."""
    scenario = parse(encode(scenario))
    requirements, choices, trials = validate(scenario)
    require(mapping is None or isinstance(mapping, MappingPlan), "Expected a host mapping plan")
    rules, mapping_digest = mapping.bind(scenario) if mapping is not None else ({}, None)
    engines = dict(engines or {})
    readings = {k: {q: evidence(o["checks"].get(q), req["domain"], engines, rules.get((k, q)))
                    for q, req in requirements.items()} for k, o in choices.items()}
    clock = mapping_rules.now() if any(r["decision"] is not None for r in rules.values()) else None
    findings = {k: assess(o, readings[k], engines, scenario["scope"], rules, clock)
                for k, o in choices.items()}
    results = {}
    for name, trial in trials.items():
        table = {k: cost(o, findings[k], trial, scenario["horizon"]) for k, o in choices.items()}
        eligible = [k for k, r in table.items() if r["status"] == "eligible" and r["kind"] != "proposal"]
        best = min((table[k]["adjustedCost"] for k in eligible), default=None)
        leaders = sorted(k for k in eligible if table[k]["adjustedCost"] == best)
        status = "abstain" if not leaders else "tie" if len(leaders) > 1 else "conditional"
        comparisons = {}
        for key, option in choices.items():
            if option["kind"] == "proposal":
                comparisons[key] = {
                    incumbent: improvement(option, choices[incumbent], table[key],
                                           table[incumbent], scenario["horizon"])
                    for incumbent in leaders if table[key]["status"] == "eligible"}
        results[name] = dict(alternatives=table, selection=status, leaders=leaders,
                             hypotheticalComparisons=comparisons)
    return {"model": "atlas/1", "scenario": scenario, "sha256": digest(encode(scenario)),
            **({"mapping_sha256": mapping_digest} if mapping_digest else {}),
            **({"evaluated_at": clock.isoformat()} if clock is not None else {}),
            "checks": findings, "trials": results, "scope": scenario["scope"],
            "limitations": ["Limited to the supplied alternatives, time horizon and assumptions.",
                            "No population estimate or observed benefit is inferred.",
                            "Break-even volumes assume unchanged terms and require a new feasibility check."]}
