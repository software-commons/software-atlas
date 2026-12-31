# What can the reviewer conclude after import?

**Neither trial can select an option.** This second exercise starts with
one flagged value already in a local staging copy. The five earlier
attempts, amounts, capacities and two trials stay the same. The question
changes from CSV import and host support to the work after import. No
format or platform check carries over. The new scenario uses evidence
mode. Every document in this rehearsal is unapproved and the exercise
accepts neither receipts nor mappings.

The comparison covers eight domains. Task contributes two questions,
so there are nine questions per alternative. The current process is
`desk-review`. Compare it with the simpler `plain-copy`, a change to the
review queue and two product alternatives. The costs, capacities, clock
readings and all links between examples are fictional. The scenario date
is a planning input. It gives no authority to use any document on that date.

## Run an incomplete comparison first

Use the [Atlas environment](../../GUIDE.md) with Engine 1.2.0. From the
Atlas root run the following command. It needs no index checkouts.

```sh
python -I -B examples/correction/baseline.py
```

Each omitted document shows as `missing`. The five Measurement cells stay
`open` because there is no applicable decision establishing that elapsed
time through final disposition includes all waits. The [Measurement
product contract](https://github.com/software-commons/measurement-index/blob/f353e3a15b8dc485c54b1e0ba499f713b9243773/docs/product.md)
distinguishes identity and links from interpreted definitions. A duration
identifier or a matching window cannot settle that question.

At month-end 400 rows exceed the stated capacities of 360 for desk review
and 300 for the cancelled retry. Atlas excludes those two for capacity and
retains all nine gaps for each. No capacity failure occurs at 200 rows.
The remaining options are unresolved in both trials.

## Add documents individually

Consult the [input manifest](baseline-inputs.json). Each entry names a
repository under Software Commons, a commit and a path. The raw SHA-256
pins the exact Git file bytes. The second digest pins the canonical Engine
document. Use authorized local copies from those exact commits, preserving
line endings. The reader checks supplied files and never fetches a missing
input. A wrong digest, unknown label or duplicate stops the comparison.

For example, inspect the Task requests only. Replace the local path if
necessary. Append `--json` for the complete report, requests, reader
responses and input identities. Keep that output private.

```sh
python -I -B examples/correction/baseline.py --document task ../task-index/knowledge/knowledge.json
```

For a full historical rehearsal, use each pinned checkout as a sibling.
Omit any pair of label and file **together with its preceding
`--document`** if that input is unavailable or unsuitable for local replay.

```sh
python -I -B examples/correction/baseline.py --document task ../task-index/knowledge/knowledge.json --document context-replay ../context-index/knowledge/knowledge.json --document capability ../capability-index/fixtures/satisfy-contract/knowledge.json --document observation ../observation-index/fixtures/comparable-series/knowledge.json --document software ../software-index/fixtures/match-product/knowledge.json --document workflow ../workflow-index/fixtures/allow-handoff/knowledge.json --document workload ../workload-index/fixtures/serve-mix/knowledge.json
```

[Context 1.0.0 is on hold](https://github.com/software-commons/context-index/blob/eadf8c561e1ac4884b10f6dad0514ada9f1df5d1/research/protocol-75-review.md).
The label `context-replay` limits the exercise to historical inspection.
Task 1.0.2 is a candidate. The other five documents are test fixtures.
The commands above issue 40 requests when all seven documents are present.
The exercise includes no index document, approval record or candidate
package.

## Read the matrix

The prefix `U/` means an unqualified answer. A fixture returning `U/no`
therefore leaves the Atlas requirement unresolved. The word `conflicting`
alone describes a reader status. `U/conflicting` is the name of a Task
outcome returned by an unqualified reader.

| Domain | How to read these exercise inputs |
| --- | --- |
| Capability | A batch of 1 to 40 needs write access and a unique effect. Plain copy lacks write access. No actual editor capability was tested. |
| Context | Only the reference laboratory setting is compared. The supervisor queue leaves its setting unreported. |
| Measurement | No decision on whether elapsed time includes waiting. |
| Observation | Compare seven-day intervals against days 7 through 13. Starting on day 14 avoids overlap. Plain copy starts on day 13. |
| Software | Compare a fictional desktop editor identity. A plugin fails the application type test. A matching name gives no support assurance. |
| Task | Reuse the two [correction checks](README.md#semantic-boundaries) on each recorded attempt. Eligibility can coexist with cancellation. |
| Workflow | Inspect the sender, recipient, prior step and retry budget. The third attempt exceeds the budget. |
| Workload | The synthetic limits must cover eight users, three exception slots and 4,096 bytes. A monthly total cannot settle this test. |

With all inputs, desk review shows favorable raw answers in every supplied
domain and still receives no rank. The dual log uses conflicting records
in all five fixtures. The supervisor queue gets a partial Task assessment.
These differences survive in the report even though both trials abstain.

To inspect the generated scenario by itself, use `--scenario` without
documents. The [original mapping](mapping.json) cannot apply to this
changed comparison. For another question, review scope and dependencies
from scratch. Do not substitute this exercise for an actual decision.

## Sources and reuse

Retain the [original credits and limits](README.md#sources-and-handling)
for Task and Context. The five added sets of synthetic inputs adapt
examples from Software Commons Capability Index contributors, Software
Commons Observation Index contributors, Software Commons Software Index
contributors, Software Commons Workflow Index contributors and Software
Commons Workload Index contributors. The manifest identifies each source
revision and path. The alterations assign local conditions to five fictional
alternatives. Preserve each project's notices, individual credits and
upstream terms. Original example data and documentation are under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) where authorized.
No endorsement, applicability finding or release approval follows.
