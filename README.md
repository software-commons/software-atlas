# Software Atlas

Software Atlas is a local application for comparing software alternatives and evaluating proposed improvements. It combines scenario inputs with a user's objectives, constraints and preferences. The result depends on the user's assumptions and the evidence available for that scenario.

## Development status

The [local evaluation client](GUIDE.md) compares alternatives and proposed improvements using explicit scenario inputs. Run three synthetic scenarios offline, inspect the [HTML report](report.md) or calculate [break-even windows](sensitivity.md) as preferences and capacity change the result.

The [CSV correction exercise](examples/correction/README.md) adds 25 requests across four candidate indexes. It explains why both trials withhold a recommendation, even when some readers return positive answers. Production use still requires authorized inputs, independently qualified releases and reviewed mappings.

## Vision

Atlas aims to map existing software, human needs, operational requirements, measurable outcomes and development opportunities in a form that supports practical decisions. It should compare the current way of working, simpler processes, individual products and feasible product combinations. It should also help identify where creating software, improving an existing product, improving adoption or fixing an integration could add value.

Its intended users include software developers and architects, business owners and managers, technology decision-makers, researchers, and individuals selecting software for particular needs. Their objectives and constraints differ, so there need not be a universally optimal product or an objective universal value score.

## Primary evaluation modes

### Software selection

A user describes the desired outcome, tasks and workflows, binding constraints, workload, available resources and preferences. Atlas should identify feasible alternatives, including existing practices, process simplification, single products and combinations. It should explain fit, limitations, costs and uncertainties and withhold a recommendation where essential constraints or evidence remain unresolved.

### Software development evaluation

A developer describes a hypothetical project or improvement, its features and capabilities, performance objectives, quality expectations, costs and known uncertainties. Atlas should compare its potential incremental value with the best feasible existing alternative, including a simpler process or improved adoption. Proposed capabilities remain hypothetical until supported by appropriate evidence.

## Evaluation dimensions

Depending on the question, the analysis should consider functional suitability, technical compatibility, workflow coverage, operational suitability, performance, reliability, maintainability, interoperability, accessibility and licensing. It should also consider acquisition and operating costs, implementation and transition costs, automation potential, addressable populations, unmet demand, competitive differentiation, economic impact and development opportunities. Evidence quality and uncertainty affect every dimension. A missing observation is not a zero or proof of absence.

[Software Commons knowledge architecture](https://github.com/software-commons/.github/blob/main/docs/KNOWLEDGE_ARCHITECTURE.md)

## Practical examples

These scenarios and figures are illustrative, not research findings.

### Choosing software for invoice reconciliation

An organization processes 12,000 invoices each month and must preserve invoice identifiers, route exceptions for review and prevent duplicate posting. Atlas compares the current process, eliminating redundant entry, an existing product and a combination of products. A cheaper connector that loses identifiers fails a binding constraint; one with unknown peak capacity remains unverified. Monthly volume alone cannot establish burst capacity. Transition costs, staff skills and the organization's operating context can change the ranking. If applicable measurements or candidate coverage are missing, the result should disclose the gap or abstain.

### Evaluating a proposed improvement

A developer proposes an exception-handling feature. Suppose the best feasible existing option costs $8,000 per month at the stated volume, and the hypothetical improvement is estimated at $7,300 including its higher fee. The $700 difference is a scenario estimate, not an observed benefit. At a lower volume the extra fee may outweigh the saved effort; implementation cost, adoption, competing alternatives, uncertainty in processing time and the number of eligible organizations also affect the case. Sensitivity analysis can identify the volume and performance thresholds at which the proposal ceases to add value; unsupported population-wide returns should not be inferred.

## Objectivity and evidence

Atlas should distinguish established facts, empirical observations, derived conclusions, user-supplied requirements, subjective preferences, hypothetical capabilities, and unknown or disputed information. A product's missing claim is not evidence of a missing capability. Sources, versions, methods, assumptions, scenario dates and uncertainty should remain visible in every result. Comparisons should preserve compatible units, populations and time windows.

Reproducible evaluations should pin input releases, mappings, models and scenario versions, retain evidence attribution and allow prior results to be replayed. Sensitivity analysis should show how results change with workload, costs, uncertain evidence and user preferences. Binding constraints are assessed before optional user-weighted tradeoffs; a preference-weighted score is not a universal ranking.

## Decision scope

Atlas follows the [Software Commons application decision](https://github.com/software-commons/.github/blob/0917e061d93aca0b248edc128a0b27f760a32c02/docs/decisions/SOFTWARE_ATLAS.md). Atlas maintains scenario formats, calculations, explanations and exports. Indexes maintain their records. Commons Engine interprets the shared rules. Users choose objectives and preferences and decide how to act. Keep private scenarios and reports local. A conditional ranking cannot establish a domain fact or an endorsement.

### Why a different option can lead

After [installing the client](GUIDE.md), run `software-atlas examples/improvement.json --format json` from the checkout. Compare the first two trials in this [synthetic invoice scenario](examples/improvement.json). Both process 12,000 invoices per month for twelve months. The only change to the calculation is the weight given to familiarity.

| Existing option | Estimated expense including transition | Ranking cost in `stated` | Ranking cost in `training-limited` |
| --- | ---: | ---: | ---: |
| `verified-path` | $97,000 | $97,000 | $85,000 |
| `drop-reentry` | $106,960 | $106,960 | $79,960 |

All amounts in the table are USD. The JSON stores cents. Subtract `preferenceCredit` from `total` to get `adjustedCost`. The simpler process moves into first place because familiarity counts more. It still costs an estimated $9,960 more over the year. A preference credit saves no cash.

The proposed `new-routing` path stays outside the set of existing alternatives. Its estimated $4,900 saving against `verified-path` in the first trial depends on the hypothetical improvement. Use the [sensitivity analysis](sensitivity.md) to see what happens at other volumes.

## License and attribution

For authorized original contributions, [Apache-2.0](LICENSE) covers code and tests. [CC BY 4.0](LICENSE-DATA) covers data and documentation. Credit Software Commons Software Atlas contributors and retain individual credits. See [NOTICE](NOTICE) for attribution, exclusions and upstream terms. Existing grants and specific notices remain in effect.
