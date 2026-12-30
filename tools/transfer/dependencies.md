# Trace the inputs of a local invoice transfer

The example asks whether a local CSV transfer from `book-2` to `ledger-3`
can bind the destination command `post`, its adapter and its recovery rules.
All product names and operational assumptions here are synthetic. The
register identifies the necessary owners. The example supplies no approved
input pins or review records, so the endpoint link remains **blocked**.

## Run offline

Use Python 3.11 or newer. Run these commands from this directory with the
two private archives available at the indicated paths or substitute their
locations. The planner needs only the Atlas archive and the standard library.

```sh
python -I -S -B path_plan.py atlas-offline.zip example.json
python -I -S -B test_path_plan.py atlas-offline.zip -v
```

An extracted Atlas kit directory also works. The program reads only the
three review files, checks the planner and register against independent
SHA-256 pins and runs that exact planner in memory. The governance revision
is `10026ed11cac7c27d96c6030121f6c55f38a16ea`. A successful diagnostic exits
with code 0, even when a binding is blocked. Invalid requests exit with 2.

For an embedded consumer, put this module on the application import path.

```python
from path_plan import load_json, plan

report = plan("atlas-offline.zip", load_json("example.json"))
endpoint = report["roots"]["integration-index"]
for failure in endpoint["failures"]:
    print(" -> ".join(failure["path"]), failure["reasons"])
```

The nine visited consumers have 15 active direct bindings. Data Model is a
terminal owner with no registered incoming group. There are 17 distinct
blocked paths ending at Integration. One begins at Capability, crosses
Software and Runtime and reaches Integration. Another crosses Software
and Software Interface instead. Each carries both `missing` and `unreviewed`.
Shared inputs are planned once and retain every route to a root.

| Consumer output | Required or activated owners | Scenario rationale |
| --- | --- | --- |
| Integration endpoint link | Capability, Software, Failure, Format, Platform, Runtime, Software Interface | Directed file transfer, connector, execution and retry. No network protocol claim. |
| Software product support declaration | Capability | The product claim concerns a named operation. |
| Runtime execution target | Language, Platform, Software | All three are mandatory even with no processor mechanism or separate standard claim. |
| Software Interface entry point, signature, effect | Capability, Software | The named callable belongs to a product release and maps to an operation. No grammar or protocol assertion. |
| Failure mode | Capability | A lost reply concerns this operation. |
| Format encoding profile | Data Model | The mapping claims logical key preservation. A local CSV dialect makes no named standard edition claim. |
| Capability, Language and Platform outputs | None active | No additional concept, measurement or governing specification claim. |

## Endpoint checks

An optional second replay needs Commons Engine 1.2.0 installed from the Atlas
kit in an isolated environment and the separately pinned examples archive.
It makes 40 checks against the synthetic fixtures and never supplies
their identifiers as review pins.

```sh
python -I -B check_endpoints.py index-examples.zip
```

* The transfer input has 20 records. Allowed counts are 1 through 50.
  Reversing the endpoints, denying permission or losing the key fails.
* The destination signature needs `order-id` and `entries` with no additional
  required arguments left unbound. Revision 4 lies within revisions 2 through 5.
* The sample uses `sync-2` on native `abi-a` revision 6, listed across revisions
  4 through 7. The adapter requires `vm-4` build 7 or later, enabled `jit`
  and module `stream`. The runtime check uses edition `lang-2`.
* The retry rule permits an unchanged key and body before age 120. For a
  committed first attempt with lost reply, the separate duplicate hazard
  starts at age 60 even with the same key. At ages 60 and 119 both predicates
  hold. The retry predicate alone cannot establish safe delivery.

These checks exercise independent conditions. They do not parse a CSV,
verify that a real key survives, establish product support, or execute a transfer.

## Request and decision boundaries

`roots` names one or more distinct consumer slugs. `at` is a whole-second UTC
instant ending in `Z`. Provide one scope per reachable registered consumer.
Each scope has the exact registered `output`, a Boolean in `conditions` for
every conditional owner and an `inputs` map. Mandatory owners activate
automatically. Inactive owners and terminal owners need no separate scope
unless reached independently as registered consumers. Unreachable scopes,
misspellings, duplicate JSON keys, missing answers and cycles are errors.

An input, when present, must belong to an active owner and use the kit's
exact pin fields `dataset`, `edition`, `document`, `record`, `revision`,
`digest`, `rights`, `evidence` and `applicability`. This consumer requires
the dataset slug to equal its owner. It passes an empty review set to
every planner call. Even a supplied pin remains unreviewed.

`order` lists consumers with dependencies first. `nodes` preserves direct
planner inputs, registered reasons, origins and inactive owners.
`direct_blocked` covers immediate inputs. `blocked` also covers upstream
failures. `roots` retains separate outcomes so one missing binding cannot
suppress independent diagnostics. A consumer with no active inputs can be
unblocked while still unqualified. No result grants authority or publication.
