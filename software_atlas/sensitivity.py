"""Conditional volume sensitivity for an unchanged Atlas evaluation."""
from dataclasses import dataclass

from .model import MAXIMUM as _MAXIMUM, integer

_METRICS = ("netSavings", "preferenceAdjustedSavings")


@dataclass(frozen=True)
class _Line:
    fixed: int
    slope: int
    credit: int

    def intercept(self, metric):
        return self.fixed if metric == "netSavings" else self.fixed - self.credit

    def ranked(self, volume):
        return self.fixed - self.credit + self.slope * volume

    def overflow(self, capacity):
        """First feasible volume where Atlas would reject the amount."""
        if self.credit > _MAXIMUM or self.fixed > _MAXIMUM:
            return 0
        if self.slope:
            first = (_MAXIMUM - self.fixed) // self.slope + 1
            if first <= capacity:
                return first
        return None


def _profiles(report, trial):
    """Keep the original check outcomes. Only the capacity test varies with volume."""
    scenario = report["scenario"]
    table = report["trials"][trial["id"]]["alternatives"]
    horizon = scenario["horizon"]
    conditions, lines = {}, {}
    for option in scenario["alternatives"]:
        name = option["id"]
        # Trial failures can include a capacity failure at the original volume.
        # The check-level list excludes that test, even for a similarly named check.
        failed = list(report["checks"][name]["failed"])
        unknown = list(table[name]["unknown"])
        conditions[name] = dict(kind=option["kind"], capacity=option["capacity"],
                                failed=failed, unknown=unknown, overflowFrom=None)
        if failed or unknown:
            continue
        credit = sum(option["ratings"].get(k, 0) * w for k, w in trial["weights"].items())
        line = _Line(option["fixed"] * horizon + option["transition"],
                     option["perUnit"] * horizon, credit * horizon)
        lines[name] = line
        conditions[name]["overflowFrom"] = line.overflow(option["capacity"])
    return conditions, lines


def _spans(starts):
    """Turn sorted change points with an exclusive sentinel into inclusive intervals."""
    points = sorted(starts)
    for start, stop in zip(points, points[1:]):
        yield start, stop - 1


def _comparison_spans(low, high, base, proposals):
    """Split at the inclusive signed limits on preference-adjusted savings."""
    starts = {low, high + 1}
    affected = {}
    for name, (line, capacity) in proposals.items():
        end = min(high, capacity)
        if end < low:
            continue
        offset = base.ranked(0) - line.ranked(0)
        slope = base.slope - line.slope
        # The signed range is symmetric. Orient the difference upwards so
        # the first valid and first excessive volumes use the same formulas.
        if slope < 0:
            offset, slope = -offset, -slope
        if offset + slope * low >= -_MAXIMUM and offset + slope * end <= _MAXIMUM:
            continue
        affected[name] = (offset, slope, end)
        starts.add(end + 1)
        if slope:
            first = -((_MAXIMUM + offset) // slope)
            stop = (_MAXIMUM - offset) // slope + 1
            starts.update(v for v in (first, stop) if low < v <= end)
    for left, right in _spans(starts):
        invalid = [name for name, (offset, slope, end) in affected.items()
                   if left <= end and abs(offset + slope * left) > _MAXIMUM]
        yield left, right, invalid


def _baseline(conditions, lines):
    # Capacities and invalid amount regions partition the axis into fixed sets.
    starts = {0, _MAXIMUM + 1}
    existing, proposals = {}, {}
    for name, line in lines.items():
        data = conditions[name]
        if data["kind"] != "proposal":
            existing[name] = line
            starts.add(data["capacity"] + 1)
        else:
            proposals[name] = (line, data["capacity"])
        if data["overflowFrom"] is not None:
            starts.update((data["overflowFrom"], data["capacity"] + 1))

    intervals = []
    for low, high in _spans(starts):
        overflow = sorted(name for name, d in conditions.items()
                          if d["overflowFrom"] is not None and d["overflowFrom"] <= low <= d["capacity"])
        active = {name: line for name, line in existing.items()
                  if not overflow and low <= conditions[name]["capacity"]}
        while low <= high:
            stop = high + 1
            leaders = []
            selection = "out-of-range" if overflow else "abstain"
            if active:
                scores = {name: line.ranked(low) for name, line in active.items()}
                best = min(scores.values())
                leaders = sorted(name for name, score in scores.items() if score == best)
                selection = "tie" if len(leaders) > 1 else "conditional"
                # A flatter line can catch the leader. Using the largest tied
                # slope makes any tie with differing slopes a one-volume span.
                slope = max(active[key].slope for key in leaders)
                for name, line in active.items():
                    gain = slope - line.slope
                    if gain > 0:
                        gap = scores[name] - best
                        advance = max(1, (gap + gain - 1) // gain)
                        stop = min(stop, low + advance)
            # All tied leaders have the same ranked cost throughout this span.
            segments = (_comparison_spans(low, stop - 1, active[leaders[0]], proposals)
                        if leaders and proposals else [(low, stop - 1, [])])
            for left, right, invalid in segments:
                reasons = sorted(leaders + invalid) if invalid else overflow
                visible = [] if invalid else leaders
                if intervals and intervals[-1]["leaders"] == visible and intervals[-1]["overflow"] == reasons:
                    intervals[-1]["maximum"] = right
                else:
                    intervals.append(dict(minimum=left, maximum=right,
                                          selection="out-of-range" if reasons else selection,
                                          leaders=visible, overflow=reasons))
            low = stop
    return intervals


def _savings(intercept, slope, low, high):
    left = integer(intercept + slope * low, -_MAXIMUM)
    right = integer(intercept + slope * high, -_MAXIMUM)
    sign = "positive" if left > 0 else "negative" if left < 0 else "zero"
    return dict(atMinimum=left, atMaximum=right, sign=sign)


def _compare(low, high, leaders, proposal, lines):
    starts = {low, high + 1}
    deltas = {}
    for name in leaders:
        base = lines[name]
        slope = base.slope - proposal.slope
        deltas[name] = {}
        for metric in _METRICS:
            intercept = base.intercept(metric) - proposal.intercept(metric)
            deltas[name][metric] = (intercept, slope)
            if slope:
                # A root between integers changes sign at the next integer.
                # An integral root needs a separate zero interval.
                root, remainder = divmod(-intercept, slope)
                if not remainder and low < root <= high:
                    starts.add(root)
                if low < root + 1 <= high:
                    starts.add(root + 1)
    for left, right in _spans(starts):
        comparisons = {name: {metric: _savings(*coefficients, left, right)
                              for metric, coefficients in metrics.items()}
                       for name, metrics in deltas.items()}
        yield dict(minimum=left, maximum=right, status="estimate",
                   leaders=list(leaders), comparisons=comparisons)


def _proposal_intervals(name, data, baseline, lines):
    cap = data["capacity"]
    for span in baseline:
        left, right = span["minimum"], span["maximum"]
        cuts = {left, right + 1}
        if cap is not None and left <= cap < right:
            cuts.add(cap + 1)
        for low, high in _spans(cuts):
            if span["overflow"]:
                status = "out-of-range"
            elif data["failed"] or (cap is not None and low > cap):
                status = "excluded"
            elif data["unknown"]:
                status = "unresolved"
            elif not span["leaders"]:
                status = "no-baseline"
            else:
                yield from _compare(low, high, span["leaders"], lines[name], lines)
                continue
            yield dict(minimum=low, maximum=high, status=status,
                       leaders=list(span["leaders"]), comparisons={})


def _summarize(intervals):
    ranges = {metric: {"allLeaders": [], "anyLeader": []} for metric in _METRICS}
    changes, previous = [], {}
    for span in intervals:
        if span["status"] != "estimate":
            previous.clear()
            continue
        low, high = span["minimum"], span["maximum"]
        for metric in _METRICS:
            flags = [row[metric]["atMinimum"] >= 0 for row in span["comparisons"].values()]
            for group, met in (("allLeaders", all(flags)), ("anyLeader", any(flags))):
                key = metric, group
                if key in previous and previous[key] != met:
                    changes.append(dict(volume=low, metric=metric, against=group,
                                        direction="enter" if met else "leave"))
                previous[key] = met
                if met:
                    spans = ranges[metric][group]
                    if spans and spans[-1]["maximum"] + 1 == low:
                        spans[-1]["maximum"] = high
                    else:
                        spans.append(dict(minimum=low, maximum=high))
    return dict(intervals=intervals, breakEven=ranges, reversals=changes)


def sensitivity(report):
    """Return conditional integer-volume estimates from a trusted evaluate() report.

    Freeze each trial's weights, evidence outcomes, prices, capacities and horizon.
    Keep every eligible existing leader, including ties. Never rank a proposal.
    """
    if report.get("model") != "atlas/1" or report["scenario"]["format"] != "atlas/1":
        raise ValueError("Expected an Atlas version 1 evaluation")
    scenario = report["scenario"]
    trials = {}
    for trial in scenario["trials"]:
        conditions, lines = _profiles(report, trial)
        baseline = _baseline(conditions, lines)
        proposals = {key: _summarize(list(_proposal_intervals(key, data, baseline, lines)))
                     for key, data in conditions.items() if data["kind"] == "proposal"}
        trials[trial["id"]] = dict(volume=trial["volume"], weights=dict(trial["weights"]),
                                   conditions=conditions, baseline=baseline, proposals=proposals)
    return dict(model="atlas-sensitivity/1", scenarioSha256=report["sha256"], scope=report["scope"],
                **{key: report[key] for key in ("mapping_sha256", "evaluated_at") if key in report},
                basis="conditional estimates", unit=scenario["unit"], horizon=scenario["horizon"],
                currency=scenario["currency"], minimum=0, maximum=_MAXIMUM, trials=trials,
                limitations=["All volumes use the supplied checks, prices, ratings, capacities and horizon.",
                             "Other volumes are hypothetical. A changed trial needs a new evidence and mapping review.",
                             "Missing comparisons carry no estimate of a benefit or loss."])
