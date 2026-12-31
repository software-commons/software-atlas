# Compare alternatives locally

Atlas runs offline. Use Python 3.11 or later with pip, setuptools and wheel. Obtain
[Commons Engine 1.2.0](https://github.com/software-commons/commons-engine/tree/b355a05503c26869b1909bf85651a12dc406533e)
from that exact commit in a sibling directory. In a fresh environment run

```sh
python -m pip install --no-index --no-build-isolation ../commons-engine .
python -m unittest discover -s tests -v
python -I -B -m unittest discover -s tools/transfer -p test_transaction.py -v
software-atlas examples/invoices.json
software-atlas examples/improvement.json --format json --output evaluation.json
software-atlas examples/improvement.json --format html --output comparison.html
software-atlas examples/improvement.json --format sensitivity --output windows.json
software-atlas examples/archive.json --format csv --output alternatives.csv
```

Use `python -m software_atlas` if the entry point is outside PATH. The summary
shows excluded and unverified choices. JSON retains every request, response,
source, assumption and trial. CSV is a table of alternatives for analysis.
The [HTML report](report.md) works offline. [Sensitivity analysis](sensitivity.md)
tracks all leading alternatives, ties and capacity limits as volume varies.
File exports use UTF-8 and require a new path. Choose a private location
outside the checkout for your scenarios and results. The CLI limits each
scenario, mapping file and approval receipt to 8 MiB.

### Supplying more than one input

Starting with 0.1.0.dev5, spell out each option. Supply at most one
`--format`, one `--output` and one mapping choice. Use `--inspect-mapping`
to see labels or `--mapping` with the exact trusted file digest. Earlier
clients could silently take the last value when an option was repeated.
Keep separate evaluations in separate commands. A digest alone grants
no approval.

Repeat `--package` for distinct local tokens. A corresponding `--approval`
uses the same token. Each token may occur once per list. Atlas rejects
repeated values and duplicate tokens before reading a scenario, package
or receipt, or creating a report. Existing reports remain untouched.

## Make a scenario

Copy [the invoice example](examples/invoices.json). All business cases are synthetic.
Set an ISO date, currency, positive horizon in months and a single volume unit.
Allocate unique identifiers for alternatives, requirements and trials.
List all nonnegotiable questions. Include Capability, Context, Measurement,
Observation, Software, Task, Workflow and Workload. Combinations also need
Integration. Add other domain questions explicitly when the comparison
depends on them. Choose a common population, measurement definition and
period. A monthly total cannot answer the separate peak question.

Include a current approach. Add simpler processes, products, combinations,
adoption changes and proposals as appropriate. Record a source for each
estimate. For each requirement give the assumption, its origin and a Boolean
value. Only proposals may use a hypothesis. A check may be missing or have
state absent, unknown, incompatible, disputed, stale or withdrawn with null
value. The report retains simultaneous failures and gaps. A failed check
excludes the alternative. A gap withholds its rank. Missing cost or capacity
is null, never an imputed zero.

## Interpret a trial

Use integer minor currency units, such as cents. Monthly expense equals fixed
expense plus volume times perUnit. Multiply by horizon and add the one-time
transition. Capacity is the largest feasible monthly volume. Rate optional
attributes from zero to ten. Weights are the user's monthly willingness to pay
for one rating point. Subtract the horizon's preference credit to obtain the
ranking cost. Raw expenses remain visible. Zero weights compare costs alone.
The minimum among eligible existing alternatives wins conditionally, retaining
all ties. No eligible alternative yields abstention. Results say nothing about
choices omitted from the scenario.

Atlas 0.1.0.dev5 keeps amounts within ±9,007,199,254,740,991 minor units.
If a trial exceeds the limit, including when comparing two individually
valid ranking costs, evaluation stops. Sensitivity analysis marks such
volumes outside the original trial as `out-of-range`.

Development analysis compares every eligible proposal with each tied leader.
Net savings include transition costs. Sustained payback is the first whole
month at which cumulative savings become and stay nonnegative under constant
rates. Break-even volume solves the linear cost inequality for the configured
horizon, before capacity and other feasibility constraints. Recheck those
constraints and the best alternative at the new volume. Use the sensitivity
export for these recalculated ranges under fixed assumptions. Add trials
for cost and preference sensitivity or a separate scenario for changed
assumptions. Neither proposal features nor estimated savings become observations.

## Inspect a local release

In simulation mode, explicit assumptions can support conditional results.
In evidence mode, ordinary assumptions cannot discharge requirements. The
proposal's hypothetical checks remain conditional. To use an installed rule,
replace a check with an index request. Use the exact fields below, substituting
the digest, dataset, edition, operation and inputs from a reviewed mapping.

```json
{
  "state": "index",
  "package": "offer",
  "dataset": "example",
  "edition": "1.0.0",
  "digest": "0000000000000000000000000000000000000000000000000000000000000000",
  "operation": "available",
  "inputs": {"id": "choice"}
}
```

Use `--package offer software PATH` to attach an index. The host chooses
the local path and declares the domain. A mismatched domain, dataset,
edition or digest stops evaluation. A missing package or unqualified
response leaves the check unknown. The [correction exercise](examples/correction/README.md)
works with or without local copies of its four candidate indexes.

## Review the meaning of a response

Starting with 0.1.0.dev2, even qualified Boolean answers require a reviewed
mapping. A reader can verify that an operation returned true without
establishing that the operation answers your particular question.

```sh
software-atlas examples/correction/scenario.json --format template --output draft.json
software-atlas examples/correction/scenario.json --inspect-mapping examples/correction/mapping.json --format json --output inspection.json
```

Generating a template leaves every decision null. With local packages,
observed values start in the unknown group. Review the exact operation,
inputs, record, domain and question. Put each Boolean or named outcome
in at most one of `positive`, `negative` or `unknown` and record the reason.
Use one outcome type per rule. Null, unmapped and uncertain results stay
open. Inspection mode rejects any file containing a review decision.

An `atlas-mappings/1` file binds the entire scenario and each index request
by SHA-256 of the Commons Engine canonical encoding. Rules are keyed by
option and requirement. Any change to the scenario requires a fresh review,
including changes to edition, cost or scope. The JSON report records the
mapping file digest and the interpretation and remaining gaps for each call.

For a real decision the host must independently verify authority, scope,
withdrawals, current rights and applicability. It supplies both
`--approval offer RECEIPT TRUSTED_SHA256` and `--mapping FILE TRUSTED_SHA256`.
Obtain the trusted hashes of the exact file bytes through independent review.
Hashes in candidate material provide no authority. Keep approval records
outside the scenario. Each reviewed rule's decision has these fields.

* `receipts` lists the sorted unique current reader receipt hashes for the
  operation and all traced inputs. Historical replay cannot grant current use.
* `from` is inclusive. `until` and any non-null `withdrawn` time are exclusive.
  Use UTC whole seconds in the form `YYYY-MM-DDTHH:MM:SSZ`. Evaluation uses
  one host clock reading for all decisions. The JSON report records that
  instant as `evaluated_at`. Every decisive reader and its traced inputs
  must return the same qualified response on both sides of that instant.
  The scenario date cannot backdate approval.
* `rights`, `applicability` and `review` identify the host's decision records
  by SHA-256. Atlas checks the format and binding of the references. The host
  verifies their contents and must remove superseded pins from circulation.

## Use the Python API

```python
from pathlib import Path
from commons_engine import parse
from software_atlas import evaluate

scenario = parse(Path("examples/improvement.json").read_bytes())
report = evaluate(scenario)
assert report["trials"]["stated"]["leaders"] == ["verified-path"]
```

For the API pass `engines={"offer": ("software", engine)}` with a host-opened
Engine instance. Pass `mapping=MappingPlan(raw)` for inspection or
`mapping=MappingPlan(raw, expected_sha256=trusted_pin)` from
`software_atlas` for an independently reviewed file. Preserve the exact
mapping bytes, original releases, the host's approval inventory,
reader version and reports for replay. This development build supplies no
approved real-world mappings, endorsement, publication or independent decision.

## Rehearse a lost receipt

The optional [transfer exercise](tools/transfer/README.md) uses the two
private review kits. Replay a synthetic invoice through a temporary SQLite
ledger. Compare a lost reply, rollback, reversed direction, a withdrawn
premise and a connector that strips leading zeros. The exercise tracks the
activated dependencies and shows how the selection and hypothetical
development comparisons change when a handoff becomes uncertain.
