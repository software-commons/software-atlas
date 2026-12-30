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
