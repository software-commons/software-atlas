# Could a flagged CSV row be corrected and reviewed offline?

This local Atlas exercise compares five ways to handle the same synthetic
customer record. A reviewer opens a staging copy of a CSV file with a header,
checks a flagged value against a source, corrects it and keeps the original
row for a second review. The sample comment is `North, west`. Its comma
must remain inside one field. Each alternative has its own attempt and log.
No evidence carries over from one attempt to another.

**Both trials abstain.** All four products are unapproved inputs. A direct
reader answer can illuminate the exercise, but supplies no Atlas decision.
The expected mappings are proposals for independent host review. They grant
no approval and the scenario has no field for choosing local files.

To compare all eight core domains after import, run the separate
[historical baseline exercise](baseline.md). It preserves the five attempts,
shows which inputs are missing and keeps the Measurement question open.
The [development exercise](development.md) adds a proposed review aid.
See why a comparison is withheld and test when an independently simulated
improvement could cover its costs.

## Reproduce the correction exercise

In a shell at the Atlas root with the four exact index checkouts as siblings,
run the following on one line. For a disconnected kit use the installed
software-atlas command and adjust the paths. Read packages.json for the
four repository pins. Confirm that you may inspect those local inputs.
The example never downloads or executes an index package.

```sh
software-atlas examples/correction/scenario.json --inspect-mapping examples/correction/mapping.json --package task task ../task-index/knowledge --package context context ../context-index/knowledge --package format format ../format-index/knowledge --package platform platform ../platform-index/knowledge --format html --output correction.html
```

Without those packages, omit all four --package arguments. Inspect the
missing inputs and both abstentions. Use --format json to see exact rules,
individual premise statuses and gaps. The 25 checks include Boolean and
named outcomes. In mapping.json, null decisions keep all of them outside
the ranking. Engine nulls always remain unresolved.

## What happens when one edition changes?

Use the [checkout example](compare_editions.py) to inspect the same ten Task
requests against two historical candidates. All five alternatives return
the same eligibility and assessment values on both runs. Every request
has a different evidence digest. For example, the supervisor queue still
returns `unknown` and `partial`. Neither answer can clear a constraint.

Install the [Atlas environment](../../GUIDE.md) with Engine 1.2.0. Use two
authorized local copies of the exact Task Index `knowledge/knowledge.json`
file from [1.0.1](https://github.com/software-commons/task-index/tree/ae54fc47a51a33d6470db67b85ace83ea6d4f091)
and [1.0.2](https://github.com/software-commons/task-index/tree/325c8545cec35b4c2e740611818f2d0c5a1350df).
From the Atlas root, substitute their paths in this command.

```sh
python -I -B examples/correction/compare_editions.py ../ti-02/knowledge/knowledge.json ../ti-03/knowledge/knowledge.json
```

Add `--json` for the input and operation fingerprints, the evidence
comparisons and a blank decision template for all 25 questions. The
evidence hash covers the evidence object in the single trace entry,
separately from the document identity. Both versions use the same
operation definitions and inputs for these ten calls. The example
requires those exact files in that order. It reads them locally and
writes only to standard output on success.

The script reconstructs the earlier scenario in memory by changing only
the Task edition and document digest. The other 15 requests keep their
pins. Their packages are deliberately omitted to isolate this change.
The same installed application runs both scenarios. Both trials abstain
each time. The earlier draft fails against the new scenario, even when the
returned values agree. Changing only its scenario fingerprint would leave
ten stale request fingerprints. Start with a fresh template, verify all
premises and seek a separate review before relying on any interpretation.

This rehearsal covers only these operations and inputs. It grants no
approval, carries over no decisions, and cannot establish compatibility
for other calls or the availability of a public release. Retain the Task
Index notices, attribution and upstream restrictions described below.

## Exercise design


The six-month planning sheet uses invented US cents, monthly row capacities,
transition costs, intake limits and ease scores. The routine trial handles
200 flagged rows a month with no preference credit. The month-end trial
uses 400 and assigns 50 cents per month to each ease point. Both require
intake of twelve flagged rows in ten minutes. The review clock includes
waiting through final disposition. A recorded duration by itself supplies
no evidence that a row was corrected.

Capability, Measurement, Observation, Software, Workflow and Workload are
explicit exercise inputs. Task and Context complete the eight core domains.
Format and Platform are conditional requirements for this import and host.
The exercise assumes one local tool per alternative. It measures neither
actual product behavior nor the prevalence of any practice.

| Alternative | Eligibility and assessment | Setting | CSV representation | Standard support |
| --- | --- | --- | --- | --- |
| desk-review | eligible, complete | true | expressible | true |
| plain-copy | ineligible, failed | true | excluded | false |
| supervisor-queue | unknown, partial | null | unresolved | null |
| dual-log | conflicting, conflicting | false | expressible | true |
| cancelled-retry | eligible, cancelled | true | expressible | true |

The table shows raw outcomes. In simulation, plain-copy independently
fails to retain the original. Cancelled-retry independently misses the
burst threshold. At month-end both desk-review and cancelled-retry exceed
monthly capacity. Supervisor-queue lacks an end time and dual-log has
disputed logs. The missing and disputed observations stay visible. No option
receives a cost rank or a recommendation.

## Semantic boundaries

- Task uses one exact correction method in the ONET-43-9021.00-2026 scope.
  The eligibility and assessment calls share identical proved and failed
  tokens. Knowing the right value and locating the error are distinct from
  correcting it. Reporting the error alone gives partial evidence. A direct
  contradiction outranks cancellation, which outranks an otherwise complete
  attempt. A failed or cancelled attempt cannot satisfy the completion
  requirement. Partial, disputed, retired or inapplicable answers stay open.
- Context compares only the exercise setting with the laboratory setting
  recorded in the reference protocol. A field run fails this local match.
  An unreported setting remains open. No employment, participant eligibility,
  health, device suitability or performance claim follows from this match.
- Format uses the CSV profile with a header. The standard route quotes the
  field, plain-copy leaves the comma unquoted and supervisor-queue proposes
  an unlisted backslash escape. The last case yields the literal string
  `unresolved`. None of these results tests the actual file or importer.
- Platform asks about the standard support interval only on 2026-12-29.
  The control uses Debian 13, plain-copy uses Debian 12 and supervisor-queue
  uses macOS Sequoia 15 with an unavailable end date. Extended support,
  deployment and actual execution are separate questions.

## Sources and handling

Keep the four candidate products outside the exercise and any distributable
kit. This folder references local inputs and records synthetic test results.
No underlying evidence files or product packages are included.

Credit [Software Commons Task Index](https://github.com/software-commons/task-index/tree/dafb19d4c3450e76071736f49c1243d264c216d1)
1.0.2 and [Software Commons Context Index](https://github.com/software-commons/context-index/tree/0d03af74b5dcc5fa218da6e5bf87af333e57ed67)
1.0.0. Their notices distinguish original code under Apache-2.0 from
original data and documentation under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Retain their NOTICE files and upstream exclusions. Task's notice credits
adaptations from O*NET 31.1 and 31.0 and O*NET OnLine, USDOL/ETA. Context's
reference setting comes from the structured description of Rempel et al.,
Ergonomics 52(1), 104–111 (2009), DOI 10.1080/00140130802481040.
Only the local trial inputs and interpretation groups were authored here.
No endorsement is implied.

[Format Index 1.0.0](https://github.com/software-commons/format-index/blob/ca487d1100f11fe636e59126df61c0aa7d36a439/LICENSE)
reserves its private candidate for internal assessment.
[Platform Index 1.1.0](https://github.com/software-commons/platform-index/tree/ef4621db10717b950175acc1bc6e02d092ba0120)
states that it has no release or redistribution license. Check the exact
candidate terms, upstream sources and rights independently before sharing.
