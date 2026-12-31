# Would guided review cover its costs?

A developer proposes prompts that help a reviewer locate a flagged value
and confirm the edit. Could the team save more by changing how it uses its
existing review queue? Start with the [post-import exercise](baseline.md).
Use the [Atlas environment](../../GUIDE.md) with Engine 1.2.0 from the
Atlas root. Both commands work offline without any index checkouts.

```sh
python -I -B examples/correction/development.py replay
python -I -B examples/correction/development.py simulate
```

## Why replay withholds the comparison

`replay` preserves the five historical attempts, all 40 reader requests,
the five open clock questions and both trials. It adds one proposal,
`guided-review`, with nine explicitly hypothetical answers. Even granting
every proposed feature, **no existing alternative qualifies**. Both
trials abstain. Neither trial has a savings estimate.

To inspect available inputs, use the same `--document LABEL FILE` pairs
and [exact file pins](baseline-inputs.json) as the baseline. For example,
if you may inspect the local Task candidate, run the following command.

```sh
python -I -B examples/correction/development.py replay --document task ../task-index/knowledge/knowledge.json --json
```

Task 1.0.2 is a candidate. Context 1.0.0 remains on hold and accepts only
the `context-replay` label for historical inspection. The other five
documents are fixtures. No document supplies a decision. Measurement stays
open even with all seven files. The proposal changes the scenario digest,
so earlier mapping drafts cannot carry over. Neither mode accepts approvals
or mappings.

## What would have to be true?

`simulate` describes **new, invented attempts** using the same questions,
cost sheet and capacities. It accepts no index documents. Suppose all nine
requirements hold, including consistent clocks and completed corrections,
with two exceptions. Plain copy permits manual edits but lacks batch write
access. The cancelled retry ends before confirmation. The simulation
assumes the supervisor queue now records a completed correction and the
two logs agree. All historical conflicts and missing observations stay open.

The proposal costs an estimated $82 a month plus $0.10 per flagged row
and a one-time $72 transition. Its monthly capacity is 450 rows and its
ease rating is 5 out of 10. The supervisor queue is an adoption change.
It costs $61 a month plus $0.21 per row and $24 to switch. It can handle
420 rows per month and scores 7 for ease.

| Monthly rows | Existing leader | Six-month expense for leader | Proposal expense | Net savings | After preferences |
| ---: | --- | ---: | ---: | ---: | ---: |
| 200 | supervisor-queue | $642 | $684 | −$42 | −$42 |
| 400 | supervisor-queue | $894 | $804 | $90 | $84 |

At 200 rows the proposal saves just $1 per month before transition. Its
extra $48 takes 48 months to recover at constant rates, beyond the six-month
horizon. At 400 rows the $23 monthly saving covers the difference in three
months. In this second trial each ease point is worth $0.50 per month.
The queue's two-point advantage reduces the six-month preference-adjusted
savings by $6. The cash expenses stay the same.

## Try to reverse the result

Add trials with monthly rows and cents per ease point per month. Repeat
`--trial` as needed. Supply `--unit-cost` and `--withdraw` at most once each.
The proposal always stays outside the selection of existing leaders.

```sh
python -I -B examples/correction/development.py simulate --trial 263 0 --trial 264 0
python -I -B examples/correction/development.py simulate --trial 400 1300 --trial 400 1400 --trial 451 0
python -I -B examples/correction/development.py simulate --unit-cost 14
python -I -B examples/correction/development.py simulate --withdraw supervisor-queue
python -I -B examples/correction/development.py simulate --withdraw guided-review
```

* At 263 rows the proposal costs $0.42 more. At 264 it costs $0.24 less.
  The displayed break-even ranges include both endpoints and recompute
  the leaders and monthly capacity at each volume under fixed premises.
* A weight of 1,300 ties the queue with `dual-log`. The proposal saves
  $90 against the queue and $168 against the product. After preferences
  it falls short by $66 against both. At 1,400 the product alone leads.
  At 451 rows the proposal exceeds capacity and cannot be compared.
* Raising the proposed unit cost from 13 to 14 cents changes month-end
  cash savings from $18 to a loss of $6. Try both amounts.
* Withdraw the queue's completion premise and the product takes its place
  at month-end. Withdraw the proposal's premise instead and the estimate
  disappears. Missing support cannot establish a zero benefit.

Add `--json` to either command for the full Atlas `report` and
[volume analysis](../../sensitivity.md) in `sensitivity`. Inspect
`report.scenario` for input sources, `report.checks` for individual gaps
and `hypotheticalComparisons` in each trial for exact differences in US
cents. Replay also includes the manifest and supplied labels. Keep results
local. A different volume or premise needs fresh review before actual use.

The estimates establish no observed benefit, release approval or product
endorsement. Credit Software Commons Software Atlas contributors for the
new exercise. Keep the [baseline attribution and source limits](baseline.md#sources-and-reuse)
and [project notices](../../NOTICE), including individual credits.
