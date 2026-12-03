# Planning roadmap

Steps 1–4 are complete, including approval of portable CPU fitting. The Step 5 low-level design is drafted for review. Step 6 is the evaluation protocol.

The agreed project studies incident evidence reconstruction with incomplete telemetry on AIT-ADS v1. Given an analyst-selected alert, compare learned evidence ranking with a host-and-time baseline at a fixed review budget, with all detector outputs available and with one withheld. See [D008 and D009](DECISIONS.md#d008--incident-evidence-reconstruction-with-incomplete-telemetry--accepted-2026-12-03) for scope and data. Alert triage is a proposed follow-on in D010.

1. Research direction: candidate problems, research objective, scope, hypotheses and possible contribution. Output: agreed direction, not premature novelty claims.
2. Literature study: compare primary studies and their ground truth, test designs, baselines, and missing-evidence conditions. The [literature review](LITERATURE_REVIEW.md) contains the matrix and individual findings. [D011](DECISIONS.md#d011--research-positioning-and-evidence-labeling--accepted-2026-12-03) records the accepted empirical positioning and bounded labeling plan.
3. Product definition: intended user, use cases, inputs/outputs, functional and nonfunctional requirements, exclusions and acceptance criteria. See the [PRD](PRD.md) and the [accepted delivery decision](DECISIONS.md#d012--prototype-deliverables-and-analyst-workflow--accepted-2026-12-03).
4. High-level design: architecture, technology alternatives, component boundaries and diagrams are in the [HLD](HLD.md). [D013](DECISIONS.md#d013--local-application-and-core-stack--accepted-2026-12-03) records the accepted core stack. [D014](DECISIONS.md#d014--portable-cpu-training-with-a-cloud-option--accepted-2026-12-03) records the approved local or cloud CPU fitting design.
5. Low-level design: the [LLD](LLD.md) specifies evidence identities, replay and browser interfaces, ranking, training artifact contracts, failure modes and planned tests. [D015](DECISIONS.md#d015--replay-and-artifact-contracts--proposed-2026-12-03) records the proposal.
6. Evaluation design: datasets, labeling, baselines, metrics, experimental controls and reproducibility. Output: evaluation plan; investigate feasibility earlier as needed.
7. Implementation planning: ordered milestones, dependencies, test commands, acceptance criteria and definition of done. Output: implementation plan.
8. Implementation and evaluation: execute agreed milestones, record evidence, run experiments and update documents.
9. Academic deliverables: synthesize verified findings into report and presentation, including methodology, architecture, results, limitations, references and future work.
