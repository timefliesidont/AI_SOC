# Report and presentation evidence index

Status: Step 1 started. Evidence consists of prior work and candidate dataset documentation.

Potential structure: motivation and base paper; literature review; problem statement and contribution; methodology and architecture; implementation; experimental setup; results; limitations; conclusion and future work; references.

For each substantive finding add: date, claim, status, source or experiment path, relevant figure/table, report section and possible slide narrative. Never claim unmeasured outcomes.

## 2026-12-03 — Define the unit of analysis

- **Background finding from prior work.** The survey places alert triage within analyst decision support. The AIT alert paper distinguishes phase windows from labels matched to specific events. The Rieger et al. artifact shows that a high reported recall can coincide with a high false-positive rate on simulated triage data. Evidence and caveats are in `docs/RESEARCH.md` (S1, S4–S7).
- **Proposed methodology.** Compare alert-only and telemetry-enriched LLM triage on the same cases, with a rule-based reference. A candidate methodology slide can show the alert and supporting records going into each comparison, then the verdict and evidence claims being scored. The proposal and alternatives are in `docs/DECISIONS.md` (D006).
- **Candidate table for scope justification.** Summarize the four options using input, analyst-facing output, available labels and baseline. In the report, tie the chosen scope to the evidence available to score it. The agreed direction and all prototype results are pending.

## 2026-12-03 — Proposed supervised triage defense

- **Prior work.** DEEPCASE trains on preceding event context. Khanna et al. fine-tune a reasoning LLM on enterprise endpoint detections. Şahin and Mert evaluate deferral under shift. These sources establish precedent for the ingredients and provide distinct experimental settings for the literature comparison. See `docs/RESEARCH.md` (S9–S12).
- **Proposed defense narrative.** Define how labels and pre-alert records are obtained, then test what changes when temporal evidence is added to the same lightweight model. Describe the evidence-linked explanation as a separate output with its own assessment. Attribution comes from the input ablation and held-out incidents or scenarios. See `docs/DECISIONS.md` (D007).
- **Candidate results figures.** Plot the fraction of confirmed attack-related alerts surfaced against the analyst review budget for each ranking system, and show matched examples of supported and unsupported explanation claims. Any figure depends on verified data and completed experiments.

## 2026-12-03 — Proposed alternative defense on incident reconstruction

- **Proposed demonstration.** Start with one analyst-selected alert and show a compact chronological view with a source record behind each entry. Then show the same incident with one detector's records withheld, highlighting what evidence became unavailable and what the ranker missed despite availability. This illustrates the experimental question without interpreting event order as proof of causality. See `docs/DECISIONS.md` (D008).
- **Candidate results figures.** Compare evidence recall at a fixed review budget by held-out episode and detector availability. Report observable reference evidence separately from the fraction of that evidence recovered. Illustrate a case where contextual ranking helps or where it retrieves unrelated records. These are figure proposals, and results require a verified evaluation corpus.
- **Prior-work framing.** ATLAS studies anchor-based event discovery, SAGE learns alert sequence summaries, and Mouwen et al. test selected sequence changes. The AIT release exposes time- and event-label fields with documented limits. See `docs/RESEARCH.md` (S4–S5, S13–S16).

## 2026-12-03 — Measured dataset feasibility

- **Audited finding.** All eight AIT variants have main-phase event-labeled records from at least two detectors. Event-labeled support exists in 49 of 63 main phase windows. Two or more detectors contribute in 35 of those 49 windows. A source-loss graphic can show which documented phase evidence disappears when a detector is withheld. That figure would describe dataset visibility, before any model evaluation.
- **Defense limitation.** The normalized export contains 2.66 million alerts and eight variants of a shared main sequence. One signature contributes 86.4% of the event-labeled rows. Use scenario-level results and document incomplete labels. Report the 72,212 event-labeled rows that timing marks outside the windows as evidence of why a time label alone cannot establish negatives. [Audit data and method](../experiments/2026-12-03-dataset-feasibility/README.md)

## 2026-12-03 — Accepted scope for the report and defense

- **Accepted research direction.** Start with a selected alert and recover a source-linked incident timeline from archived AIT-ADS v1 records. Compare learned retrieval with host-and-time rules at a fixed analyst review budget on held-out variants. Repeat the comparison with one detector's alert output withheld. The exact evaluation protocol and all performance findings are pending. [Accepted scope and dataset](DECISIONS.md#d008--incident-evidence-reconstruction-with-incomplete-telemetry--accepted-2026-12-03)
- **Potential future work.** Supervised alert triage could be studied after C is evaluated, subject to time and credible alert-level labels. The literature and future-work sections can record this option. The current study starts after the analyst has selected an alert.

## 2026-12-03 — Step 2 evidence and defense framing

- **Verified literature finding.** Prior work establishes anchor-based reconstruction, alert omission tests, ranking and observability. AlertBERT is the closest learning comparison on an AIT derivative. SherAgent addresses naturally incomplete records, and MotifTrace and LODESTONE measure inspection and localization costs. Use the [comparison matrix](LITERATURE_REVIEW.md#comparison-matrix) with a column for missingness mechanism and a column for reference unit. Report published results with those denominators.
- **Proposed contribution.** Compare evidence recovery at the same review budget using paired conditions on held-out AIT-ADS scenarios. Distinguish records made unavailable by detector removal from surviving reference records the method missed. Phrase this as an empirical contrast supported by the reviewed literature. [Research positioning](LITERATURE_REVIEW.md#research-gap-and-contribution)
- **Candidate report and slide figures.** Reuse the [redrawn precedent diagram and proposed evaluation flow](LITERATURE_REVIEW.md#reference-diagrams-for-the-report). For eventual results, show visibility and budgeted recovery per held-out scenario by detector condition, with a representative source-linked timeline and a case where evidence disappeared. These figures are proposals pending the evaluation.

## 2026-12-03 — Step 3 product and demonstration draft

- **Accepted research positioning.** The user approved the paired empirical comparison and bounded manual review of distractors. The evaluation will measure observable reference evidence and recovery under a fixed budget. [D011](DECISIONS.md#d011--research-positioning-and-evidence-labeling--accepted-2026-12-03)
- **Proposed demonstration.** Choose one archived alert, inspect the ranked evidence as a source-linked timeline, open an observed source record, and replay the same case with a detector withheld. Show the anchor and time bounds in both runs. Include a sparse case to illustrate how the prototype communicates limited evidence. A saved comparison supports the methods and reproducibility sections. [Workflow and acceptance criteria](PRD.md)
- **Evidence status.** The literature and dataset audit are complete for the current scope. The demo, product checks and model performance are proposed and untested.

## 2026-12-03 — Step 4 architecture for the report and defense

- **Accepted product decision.** The demonstration will use a single local browser investigation view and a saveable machine-readable comparison. [D012](DECISIONS.md#d012--prototype-deliverables-and-analyst-workflow--accepted-2026-12-03)
- **Proposed architecture figure.** Show the browser and batch runner sharing the same replay engine. Draw the evidence snapshot separately from the reference store, with evaluation joining references only after the engine produces its ranked output. A second diagram should show detector filtering before context construction and evidence selection. [Architecture diagram](HLD.md#component-boundaries) · [Replay data flow](HLD.md#replay-flow-and-invariants)
- **Defense point.** Shared replay code means the demo and formal comparison use the same model-visible evidence rules. Preserve the external anchor and the record identity that ties each displayed event to its source. The user approved the core stack. Performance claims await validation. [D013](DECISIONS.md#d013--local-application-and-core-stack--accepted-2026-12-03)
- **Accepted portable fitting design.** Show a compact training-fold bundle crossing to a CPU trainer and a numeric scorer returning to the local prototype. Report actual fitting hardware and separate model fitting from local feature preparation and replay timings. The defense can use the imported artifact. [D014](DECISIONS.md#d014--portable-cpu-training-with-a-cloud-option--accepted-2026-12-03)

## 2026-12-03 — Step 5 replay and provenance draft

- **Candidate methods figure.** Show the supplied anchor resolving separately, the detector filter before grouping and feature construction, the two rankers receiving the same eligible units within each condition, and top-`k` evidence displayed chronologically with its original rank and source link. [Replay sequence](LLD.md#replay-and-ranking-interfaces)
- **Candidate reproducibility table.** Trace a ranked unit to the archive digest, member and physical line. Associate each paired comparison with its case, evidence policy, training-fold fingerprint and scorer. Explain that the audit found repeat-like records and the protocol will decide whether to count records or groups in its primary outcome. [Snapshot contract](LLD.md#evidence-snapshot-and-identity) · [Comparison contract](LLD.md#case-and-comparison-contracts)
- **Status.** The replay contract and tests are proposed. Implementation, parity checks, resource measurements and benchmark results are pending. [Verification plan](LLD.md#verification-plan)
