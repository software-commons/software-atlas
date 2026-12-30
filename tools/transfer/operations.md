# A directed invoice transfer

Can a synthetic sender export 20 invoices through a named adapter, and what
changes if the reply to a committed write is lost? This offline consumer
composes 20 operations from six fixture indexes. It performs no transaction
and grants no approval. Every report carries `qualified = false`.

## Run locally

Use Python 3.11 or later with the offline Atlas reader
`software-commons-engine==1.2.0` installed. Keep the supplied
`index-examples.zip` intact. These commands assume it is beside this file.
Substitute its actual path if needed.

```sh
python -I -B path_transfer.py index-examples.zip
python -I -B path_transfer.py index-examples.zip --controls
python -I -B test_path_transfer.py index-examples.zip -v
```

The first command emits the full JSON report to standard output. The second
checks 137 original annotated cases and 16 composed scenarios. It reports
which observations changed along with the digest of each complete result.
For unittest discovery, set `INDEX_EXAMPLES` to the local archive path.

The archive's historical inventory names reader 1.1.1. This exercise
independently reruns the selected examples under 1.2.0. It checks the pinned
archive SHA-256, raw JSON and case digests, canonical document digest and
dataset name. It reads only data from the ZIP. The archive digest identifies
these bytes and supplies no publisher authentication.

## Scenario choices

All names, crosswalks, clocks and events below belong to this exercise.
No operation independently establishes that any two fixture subjects refer
to the same real system. The reader evaluates each request separately.

| Stage | Assumptions supplied by the consumer |
| --- | --- |
| Source | Treat the team offering at release 2.1 in the north region as the sender's export plan on day 8. `plan-support` tests export only. |
| Direction | Route `book-2` to `ledger-3` through `sync-2`. Bind `post` to the destination's revision 4 command, carrying the invoice identity in `order-id` and the body in `entries`. The caller explicitly asserts key preservation. |
| Capability | Map export to an import request for invoices and a receipt. Map the destination post to revision 3 of the post-invoice contract with a ledger-entry effect. Check the exact batch size as both ends of the requested range. The generic range does not override the tighter import and transfer limits. |
| Runtime | Map the adapter to `vm-4`, `abi-a`, language edition `lang-2`, build 9 and native deployment revision 6. Pass only the selected mode if enabled. Check the bundled text library at runtime revision 3 separately from the enabled stream module. |
| Replay | Associate the `send-v2` overload with the `post-v1` link. Omission selects a count of three. A valid explicit zero still prevents this retry. Treat `write-7` as timed out with a later commit observation and a lost reply. |
| Recovery | Inspect a separate checkpoint in state format `s2` with a continuous log covering position 35. This does not establish a successful restore. |

The six omitted software operations concern an editor identity, edition
cross-reference, package ownership transfer, a suite's bundled runner,
toolchain builds and compiler evidence. No such identity or relationship
is a premise of this route.

## Interpret the report

The top-level status describes **send** only. `groups` keeps send, retry,
recovery and diagnostics separate. A failed gate blocks the selected profile.
A missing or disputed gate leaves it unresolved unless another gate already
blocks it. Both lists survive. A conditional result means only that these
synthetic checks meet the declared scenario conditions. For example, an
unlisted deployment blocks this listed-path profile while actual compatibility
remains unknown.

The retry screen also requires an observed first commit, a lost reply, an
available retry, a distinguishable timeout and a negative duplicate hazard
screen. For a controlled contrast, supply the same elapsed tick count to
both models. They describe different mechanisms. The timeout observation
has its own event clock.

| Age in ticks | Link permits unchanged replay | Duplicate hazard possible | Retry screen |
| ---: | --- | --- | --- |
| 59 | Yes | No | Conditional |
| 60 | Yes | Yes | Blocked |
| 119 | Yes | Yes | Blocked |
| 120 | No | Yes | Blocked |

A negative hazard screen never establishes exactly-once delivery. The
duplicate fixture assumes a committed first attempt. Its raw observation
stays scoped to that premise even if a different attempt state prevents
replay. A checkpoint finding cannot substitute for a retry decision.

Four **diagnostics** ask independent questions about a hypothetical overwrite,
a separate interrupted import of the same batch size, a list schedule and a
separate exposed cohort. A positive partial-import finding describes a
failure mode. No diagnostic supplies a success condition, a price paid or
an estimated incidence for this send.

## Change one premise

```python
from path_transfer import evaluate, load, scenario

fixtures = load("index-examples.zip")
original = evaluate(fixtures, scenario())
late = evaluate(fixtures, scenario() | {"age": 60})
assert late["findings"]["retry"]["value"] is True
assert late["groups"]["retry"]["failed"] == ["duplicate-possible"]
assert original["groups"]["send"] == late["groups"]["send"]

mixed = evaluate(fixtures, scenario() | {"permitted": False},
                 events={"execute": "withdrawn"})
assert mixed["failed"] == ["transfer"]
assert mixed["unresolved"] == ["execute"]
```

Each `findings` entry retains the operation's pins, field mapping, exact
inputs, original reader response when available, and effective Boolean or
null. The response identifies the version, operation, input digest, evidence
and trace. Omitting a required scenario field or setting it to null withholds
only the requests that use it.

The optional `events` mapping applies one named control per operation.
`conflicting` selects the fixture's disputed record. `withdrawn` and `unknown`
run isolated in-memory variants of the premise under distinct document
digests. `missing` suppresses the call. `stale` is an explicit consumer
exclusion that preserves the raw observation and withholds its use.
These events simulate review conditions without changing the source archive,
introducing a new deadline, issuing evidence or changing any approval.
