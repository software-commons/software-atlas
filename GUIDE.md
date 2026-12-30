# Compare alternatives locally

Atlas runs offline. Use Python 3.11 or later with pip, setuptools and wheel. Obtain
[Commons Engine 1.2.0](https://github.com/software-commons/commons-engine/tree/b355a05503c26869b1909bf85651a12dc406533e)
from that exact commit in a sibling directory. In a fresh environment run

```sh
python -m pip install --no-index --no-build-isolation ../commons-engine .
python -m unittest discover -s tests -v
software-atlas examples/invoices.json
software-atlas examples/improvement.json --format json > evaluation.json
software-atlas examples/archive.json --format csv > alternatives.csv
```

Use `python -m software_atlas` if the entry point is outside PATH. The summary
shows excluded and unverified choices. JSON retains every request, response,
source, assumption and trial. CSV is a table of alternatives for analysis.
Keep private scenarios and exported results outside this checkout.

## Make a scenario

Copy [the invoice example](examples/invoices.json). All examples are synthetic.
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

Development analysis compares every eligible proposal with each tied leader.
Net savings include transition costs. Sustained payback is the first whole
month at which cumulative savings become and stay nonnegative under constant
rates. Break-even volume solves the linear cost inequality for the configured
horizon, before capacity and other feasibility constraints. Recheck those
constraints and the best alternative at the new volume. Use additional trials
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

Pass `--package offer software PATH` and, only with an independently
authorized current receipt, `--approval offer RECEIPT TRUSTED_SHA256`.
Never take the approval pin from the package. The host must check mapping
scope, rights, applicability and withdrawals. The host decides which files
to load. The common reader verifies the current receipt and package.
A mismatched owner, edition or digest stops evaluation. A missing package
or unqualified response leaves the check unknown. Only a qualified Boolean
response supplies a decision. A new compatible edition needs a new mapping
and pins. The scenario date is descriptive and cannot backdate approval.

```python
from pathlib import Path
from commons_engine import parse
from software_atlas import evaluate

scenario = parse(Path("examples/improvement.json").read_bytes())
report = evaluate(scenario)
assert report["trials"]["stated"]["leaders"] == ["verified-path"]
```

For the API pass `engines={"offer": ("software", engine)}` with a host-opened
Engine instance. Preserve all original releases, the host's approval inventory,
reader version and reports for replay. This development build supplies no
approved real-world mappings, endorsement, publication or independent decision.
