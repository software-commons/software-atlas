# Find every break-even window

Use `sensitivity(report)` to vary monthly volume while keeping each trial's horizon, preference weights, prices, ratings, capacity limits and check results fixed. The function reads an unchanged local Atlas evaluation. It does not load packages, rerun evidence checks or change the report. Treat the output as **conditional estimates** and keep the original report for the sources behind each assumption.

```python
from pathlib import Path
from commons_engine import parse
from software_atlas import evaluate
from software_atlas.sensitivity import sensitivity

scenario = parse(Path("examples/improvement.json").read_bytes())
report = evaluate(scenario)
analysis = sensitivity(report)
trial = analysis["trials"]["training-limited"]
project = trial["proposals"]["new-routing"]
print(trial["baseline"])
print(project["breakEven"]["netSavings"]["allLeaders"])
print(project["breakEven"]["preferenceAdjustedSavings"]["allLeaders"])
```

In this synthetic example, cash savings over twelve months become nonnegative at **8,358 invoices per month**. After allowing for the team's familiarity preference, the threshold rises to **12,035**. The leading existing alternative changes again at 14,612. Both windows end at 18,000, the capacity ceiling. Recheck peak demand, service levels and applicability before using a different volume.

## Read the intervals

The export retains the scenario hash and, if present, the mapping hash and decision instant. Only the original trial volume was evaluated against the mapped questions. Every other volume is hypothetical and needs fresh review.

* The monthly volume range runs from zero through 9,007,199,254,740,991. All endpoints are inclusive. Costs and savings are in minor currency units over the entire horizon, including one-time transitions.
* `conditions` retains failed checks, unknown inputs and capacity by alternative. A missing rating matters only when its weight is positive. Above a known capacity, even a previously eligible alternative is excluded. The original trial volume is a reference point. Alternatives excluded there solely for capacity can return at lower volumes.
* `baseline` identifies every existing leader at each volume, ranked by total expense less preference credit. Ties retain all leaders. Proposals never compete for baseline selection. An empty set of eligible existing alternatives yields `abstain`. The baseline remains available when there are no proposals.
* Each proposal's `intervals` shows both savings measures against every leader. Positive means that the proposal costs less. `netSavings` compares cash expenses against those same leaders. `preferenceAdjustedSavings` includes the credit. Each measure has a constant sign within the interval. Its two endpoint values determine the interior values by linear interpolation.
* `breakEven` collects the ranges with nonnegative savings, including exact ties. `allLeaders` requires that condition against every tied leader. `anyLeader` requires it against at least one. Leaders tied after preferences can have different cash costs. `reversals` marks the first volume entering or leaving each condition across consecutive comparable volumes.
* An `excluded` or `unresolved` proposal and a `no-baseline` interval have no estimated savings. If an otherwise eligible amount would exceed ±9,007,199,254,740,991, the entire affected interval is `out-of-range`. The baseline lists the responsible IDs. For an out-of-range difference between two ranking costs, these include the proposal and every tied leader. Analysis resumes as soon as all required amounts fit, including after a change in leader or capacity. Reversals never bridge a gap. An empty break-even list can mean comparisons were unavailable, so inspect the interval statuses.

## How the calculation works

Each alternative has a straight cost line. The intercept is transition expense plus horizon times fixed expense. Its slope is horizon times unit expense. Subtracting horizon times the weighted ratings shifts the intercept for ranking.

The algorithm splits at capacity and arithmetic limits. Within each resulting range, it finds the current leaders and jumps to the first whole volume at which another line can catch them. A tie between different slopes lasts one volume. For each proposal and each leader, the algorithm then splits at the integer neighbors of both savings roots, retaining any exact zero separately. Integer division keeps boundaries exact even near the largest permitted volume. Work depends on alternatives, crossings and output intervals. It never scans every possible volume.
