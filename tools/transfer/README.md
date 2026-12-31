# Replay a lost invoice receipt

This offline exercise asks whether an invoice can be posted a second time
after the sender loses the reply. It compares simulated index rules with a
real, temporary SQLite transaction. No external service or customer records
are involved. Both endpoints, product descriptions and calendars are invented.

## Run the exercise

Use Python 3.11 or later with SQLite. Install Atlas 0.1.0.dev4 and Commons
Engine 1.2.0 as described in the [guide](../../GUIDE.md). Keep the two
intact private archives one directory above the source checkout. Run these
commands from the checkout with your virtual environment active.

```sh
python -I -B tools/transfer/replay.py ../atlas-offline.zip ../index-examples.zip --check
python -I -B tools/transfer/verify.py ../atlas-offline.zip ../index-examples.zip
```

For historical replay of 0.1.0.dev2 or 0.1.0.dev3, use the matching scripts, wheels
and instructions inside the original private kit in a separate environment.
The first command above prints the transfer and selection
outcomes. Add `--json` for canonical JSON containing the dependency paths,
request mappings, fixture results, test controls and both comparisons.
The second command also checks partial writes, competing submissions, altered
inputs and boundary dates. A successful replay means the diagnostic result
matched the frozen exercise. It confers no approval.

The program verifies the fixture archive against
`cc2bf57333fb22e8fbce9ecf19bb65c72890cc9ce8f64aa66ca95afa973eef06`
and the planner and register against pins in `path_plan.py`. Check the
origin of these kits independently. The planner runs in memory after the
byte checks. Inputs for the ledger are generated locally. No code is loaded
from the fixture archive. A fresh temporary directory holds each database.

## Read the results

The sender uses a narrow UTF-8 CSV dialect with a fixed header, decimal
integer minor amounts and CRLF record boundaries. Matching includes the
tenant and the exact invoice number including leading zeros. The 20-row
case has ten local numbers across two tenants, quotes, commas, an embedded
line break and non-ASCII text. Its batch totals 200,210 minor units.

1. A single SQLite transaction records the invoice rows and the receipt.
   The fault occurs after commit. A new connection checks the persisted data.
2. The trial retries at seven elapsed ages. The link allows an unchanged
   request before 120 ticks. A separate duplicate hazard starts at tick
   60. The demo ledger replays a matching receipt only before tick 60,
   measured from the original commit. A later request requires reconciliation.
   Replaying a receipt never extends its window.
3. All seven attempts leave one batch of 20 rows. A new token with overlapping
   rows, a changed body under an old token, lost zeros, duplicate identities,
   missing permission, a reversed route or 51 rows cause refusal. A separate
   interruption before commit rolls back the entire batch.
4. One control withdraws the runtime premise. The temporary database can
   still store the example. The compatibility question stays unresolved.
   Another control also denies permission. Both reasons remain visible.

The ticks are fixed scenario inputs. The test stores receipts indefinitely
and restricts replay by age. It assumes an honest monotonic caller clock
and intact local storage. A receipt records only successful calls. A refused
attempt never advances the stored time. The demonstration can detect a
clock reversal relative to the last success only. Its checks cover this
process and local SQLite files.
They establish neither network delivery guarantees nor support for a real
adapter, runtime, deployment or CSV implementation.

## Compare with Atlas

At the stated volume under the original assumptions, the connector leads.
When we deliberately assume a loss of identifiers for this connector, the
single product leads. Inspecting the unapproved transfer operation leaves
the connector unresolved. Its raw positive value cannot satisfy the handoff.
In evidence mode both selection and development withhold recommendations.

In the development case the proposed route retains its own hypothetical
handoff. Twelve-month net savings are $4,900 against the connector and
$10,560 against the single product. The comparison changes because the
existing alternatives differ. The simulation provides no observed benefit.

[Dependency details](dependencies.md) explain the nine consumers, 15 active
bindings and 17 unreviewed paths. The fixture reader covers 20 operations
from six of those consumers. [Operation details](operations.md) describe the
crosswalk, 137 original cases and 16 combined controls. The illustrative
inputs activate Format, Data Model, Platform and Language requirements even
though the reader cannot supply qualified inputs for them. All production
bindings remain open.
