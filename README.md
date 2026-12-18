# Software Atlas

Software Atlas is a proposed decision-support product for understanding software alternatives and opportunities to create or improve software. It brings independently maintained Software Commons knowledge together with a user's specific objectives, constraints, context and preferences, while preserving the sources and uncertainty behind each conclusion.

## Development status

Software Atlas is in preparation for development. The capabilities, indexes, analyses and examples described here are intended outcomes, not claims that a working product, qualified dataset or public release exists.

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

## Knowledge architecture

The eighteen knowledge indexes retain authority over their own domains. Atlas consumes their independently versioned outputs and owns analytical methods, scenario models and decision explanations. It does not write its conclusions back as canonical index facts. The following planned contributions are subject to the availability and scope of qualified releases:

- [license-index](https://github.com/software-commons/license-index) — Resolve which license text, exception and qualified terms apply to an identified license.
- [computing-concept-index](https://github.com/software-commons/computing-concept-index) — Give recurring technical concepts precise, reusable meanings.
- [measurement-index](https://github.com/software-commons/measurement-index) — Make numerical and qualitative comparisons interpretable.
- [specification-index](https://github.com/software-commons/specification-index) — Identify an authoritative document independently of what it describes.
- [language-index](https://github.com/software-commons/language-index) — Describe languages, dialects and editions and the conditions under which features hold.
- [task-index](https://github.com/software-commons/task-index) — Identify the human outcome that must be achieved, independently of the current tool.
- [capability-index](https://github.com/software-commons/capability-index) — Define what a solution must be able to do in terms that demand and supply can share.
- [context-index](https://github.com/software-commons/context-index) — Describe who does the work and where evidence applies.
- [workflow-index](https://github.com/software-commons/workflow-index) — Represent how work gets done and which combinations of abilities can achieve it.
- [software-index](https://github.com/software-commons/software-index) — Identify available products and the capabilities actually offered in each configuration.
- [workload-index](https://github.com/software-commons/workload-index) — Specify how much work, of what mix, must be handled under which conditions.
- [platform-index](https://github.com/software-commons/platform-index) — Identify the environment in which a product can execute.
- [format-index](https://github.com/software-commons/format-index) — Define what data can be exchanged without loss of required meaning.
- [protocol-index](https://github.com/software-commons/protocol-index) — Specify how endpoints communicate and coordinate behavior.
- [failure-index](https://github.com/software-commons/failure-index) — Classify how software can fail and what consequences are possible.
- [runtime-index](https://github.com/software-commons/runtime-index) — Identify versioned execution targets for comparing implementation behavior.
- [integration-index](https://github.com/software-commons/integration-index) — Determine whether products can run together and exchange the required information.
- [observation-index](https://github.com/software-commons/observation-index) — Preserve comparable observations about demand, supply and actual outcomes over time.

```mermaid
flowchart LR
  Need["Tasks and context"] --> Flow["Workflows and workloads"]
  Ability["Capabilities"] --> Flow
  Ability --> Supply["Software products"]
  Technical["Technical references and environments"] --> Compatibility["Integration conditions"]
  Supply --> Compatibility
  Measure["Measurement methods"] --> Evidence["Observations and evidence"]
  Flow --> Evaluation["Scenario evaluation"]
  Supply --> Evaluation
  Compatibility --> Evaluation
  Evidence --> Evaluation
  Preferences["User requirements and preferences"] --> Evaluation
  Evaluation --> Decisions["Selection and development decisions"]
```

## Dependencies

Required inputs define the proposed combined baseline; they do not prevent independent research or simpler exploratory queries. Conditional inputs are mandatory when the specific question or claim activates them. External primary evidence is distinct from a dependency on a Commons dataset.

### Required upstream data

- [measurement-index](https://github.com/software-commons/measurement-index) — comparable metrics.
- [task-index](https://github.com/software-commons/task-index) — objective and task.
- [capability-index](https://github.com/software-commons/capability-index) — required and available abilities.
- [context-index](https://github.com/software-commons/context-index) — population and applicability.
- [workflow-index](https://github.com/software-commons/workflow-index) — alternative processes.
- [software-index](https://github.com/software-commons/software-index) — actual alternatives.
- [workload-index](https://github.com/software-commons/workload-index) — operating scale.
- [observation-index](https://github.com/software-commons/observation-index) — observed effort, reach, cost and effects.

### Conditional upstream data

- [license-index](https://github.com/software-commons/license-index) — license constraints.
- [computing-concept-index](https://github.com/software-commons/computing-concept-index) — technical meaning.
- [specification-index](https://github.com/software-commons/specification-index) — standard compliance evidence.
- [language-index](https://github.com/software-commons/language-index) — language requirements.
- [platform-index](https://github.com/software-commons/platform-index) — deployment checks.
- [format-index](https://github.com/software-commons/format-index) — exchange constraints.
- [protocol-index](https://github.com/software-commons/protocol-index) — protocol requirements.
- [failure-index](https://github.com/software-commons/failure-index) — risk analysis.
- [runtime-index](https://github.com/software-commons/runtime-index) — runtime behavior.
- [integration-index](https://github.com/software-commons/integration-index) — compositions and compatibility.

### Independent external evidence

Atlas should use authorized index releases and their evidence trails, approved mappings, user-provided scenario assumptions and explicitly versioned analytical methods. External sources may be consulted under applicable rights and review rules. No downstream index depends on Atlas conclusions.

## Practical examples

These scenarios and figures are illustrative, not research findings.

### Choosing software for invoice reconciliation

An organization processes 12,000 invoices each month and must preserve invoice identifiers, route exceptions for review and prevent duplicate posting. Atlas compares the current process, eliminating redundant entry, an existing product and a combination of products. A cheaper connector that loses identifiers fails a binding constraint; one with unknown peak capacity remains unverified. Monthly volume alone cannot establish burst capacity. Transition costs, staff skills and the organization's operating context can change the ranking. If applicable measurements or candidate coverage are missing, the result should disclose the gap or abstain.

### Evaluating a proposed improvement

A developer proposes an exception-handling feature. Suppose the best feasible existing option costs $8,000 per month at the stated volume, and the hypothetical improvement is estimated at $7,300 including its higher fee. The $700 difference is a scenario estimate, not an observed benefit. At a lower volume the extra fee may outweigh the saved effort; implementation cost, adoption, competing alternatives, uncertainty in processing time and the number of eligible organizations also affect the case. Sensitivity analysis can identify the volume and performance thresholds at which the proposal ceases to add value; unsupported population-wide returns should not be inferred.

## Objectivity and evidence

Atlas should distinguish established facts, empirical observations, derived conclusions, user-supplied requirements, subjective preferences, hypothetical capabilities, and unknown or disputed information. A product's missing claim is not evidence of a missing capability. Sources, versions, methods, assumptions, scenario dates and uncertainty should remain visible in every result. Comparisons should preserve compatible units, populations and time windows.

Reproducible evaluations should pin input releases, mappings, models and scenario versions, retain evidence attribution and allow prior results to be replayed. Sensitivity analysis should show how results change with workload, costs, uncertain evidence and user preferences. Binding constraints are assessed before optional user-weighted tradeoffs; a preference-weighted score is not a universal ranking.

## Governance and independence

Atlas is a downstream analytical product with a separate governance boundary. The indexes own their domain identities and qualified assertions; Atlas owns decision models and scenario-specific derived conclusions. The [Software Commons mission](https://github.com/software-commons/.github/blob/main/docs/MISSION.md), [index policy](https://github.com/software-commons/.github/blob/main/docs/INDEX_POLICY.md), [index repository standard](https://github.com/software-commons/.github/blob/main/docs/standards/INDEX_REPOSITORY_STANDARD.md) and [evidence standard](https://github.com/software-commons/.github/blob/main/docs/standards/EVIDENCE_STANDARD.md) describe the existing governance. The relationship between the proposed product and the current organizational mission remains a governance question; this README does not change that mission.
