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

## 2026-12-03 — Step 6 evaluation design

- **Measured feasibility.** The pinned normalized export and phase CSV support both proposed anchor strata in each of eight scenarios. Candidate windows have 103–4,722 reference groups after proxy anchor exclusion and 4–6 phase names with strict proxy support. Seven early anchor candidates come from Suricata and every later one from AMiner. Include the anchor-source and reference-count columns in the methods appendix. These are normalized-only counts. They do not establish final raw-anchor validity, ground-truth completeness, adjudication yield or ranker performance. [Proxy inventory and reproduction](../experiments/2026-12-03-dataset-feasibility/README.md#step-6-normalized-case-feasibility)
- **Proposed methods slide.** Show a supplied alert and fixed two-hour retrospective window flowing into detector filtering and grouped budgeted ranking. Place the shared fixed reference on the assessor side. Illustrate why one missing detector can remove evidence and why surviving evidence can still be missed. Cite S4/S13 for the source labels, S21/S26 for scenario separation and model selection, and S25/S27 for documented ranking measures under partial judgments. [Evaluation](EVALUATION.md) · [Research and sources](RESEARCH.md#step-6--evaluation-design-evidence-2026-12-03)
- **Planned results and figures.** Use the fill-ready primary table, with scenario dots at 20 review slots, recall-versus-budget curves with reference ceilings and a detector-by-scenario visibility heatmap. Use a phase support heatmap and source-linked case timeline to distinguish unavailable phases from those visible but missed. Show record-level and shortcut controls in the report, with unknown and adjudicated-unrelated outputs alongside the primary evidence metrics. The results section remains pending. [Table and figure specifications](EVALUATION.md#9-report-and-presentation-outputs)
- **Defense boundary.** The study compares two methods on eight variants of a recurring simulation, with matched review slots and one output stream removed at a time. A slot with many members has variable review effort. Source coupling, anchor selection, reference label coverage, and related folds limit outage, analyst-time and generalization claims. Discuss scenario-to-scenario variation even if the overall difference is zero or negative. [Threats and gates](EVALUATION.md#8-threats-to-validity)

## 2026-12-04 — Source preflight and implementation plan

- **Measured data feasibility.** All 16 proposed anchors linked to verified raw archive lines, and the proposed Suricata endpoint pair parsed on all 306,635 Suricata records. The conservative base draw supplied 24 distinct evidence-backed negative candidates. The smallest six-scenario fit would have 10 such groups from the base draw and 58 with the exploratory reserve. Show per-scenario support and the worst-partition count against the 16-group minimum. Candidate counts remain distinct from finalized training labels. [Preflight and reproducible counts](../experiments/2026-12-04-implementation-preflight/README.md)
- **Approved method.** The user accepted the replay and evaluation decisions with a finite reserve for pre-fit review. In the methods section, explain why this protects the supervised comparison from sparse verified labels and why the resulting negative sample is enriched for identifiable maintenance and separate-incident activity. Document actual reviewer agreement, fold-level counts and the final source mix during execution. [D015–D020](DECISIONS.md#d015--replay-and-artifact-contracts--accepted-2026-12-04)
- **Planned defense artifacts.** Maintain one reproducible baseline-to-browser path and an imported-scorer comparison before the full evaluation. Capture the exact raw citation, source-mask check, failure and sparse examples, and the normalized reviewer output and fold provenance. Present the experiment figures only after validation. The implementation plan and all performance measurements remain pending execution. [Implementation milestones](IMPLEMENTATION.md#4-milestones-dependencies-and-acceptance)

## 2026-12-04 — M0 implementation evidence

- **Implemented and tested.** The reproducibility appendix can show the release digest, archive member and physical line feeding the record ID, with an independent byte hash for verifying a citation. Versioned snapshot inputs and review-unit keys use canonical UTF-8 JSON. Synthetic tests verified stable digests, source line endings and corrupt-input rejection. The record ID computation also reproduced the 16 IDs saved during preflight. [Identity contracts](LLD.md#evidence-snapshot-and-identity) · [M0 evidence](../experiments/2026-12-04-m0-environment-contracts/README.md)
- **Environment evidence.** The base dependency group and optional fitting/reporting groups installed on macOS ARM64. A manylinux x86-64 cross-install verified wheel availability for the locked third-party dependencies. Caption the results as environment and contract verification. Native Linux scoring, real replay and held-out measurements are pending. [Verification transcript](../experiments/2026-12-04-m0-environment-contracts/verification.txt)

## 2026-12-04 — M1 snapshot and citation evidence

- **Implemented and validated.** The pinned import physically joined 2,655,821 normalized rows to their raw source records. The evidence store is read-only. Its source lookup verified original-byte and raw timestamp agreement for all 16 preflight anchors. The separate offline store has the original normalized labels and 79 phase windows. Use these numbers as data preparation and source integrity checks. [M1 evidence](../experiments/2026-12-04-m1-ait-snapshot/README.md)
- **Candidate methods figure.** Show the verified archive members and normalized export entering a streaming positional join, then branching to the evidence and offline reference stores. Cite the `fox-early` lookup as a provenance example. Include both snapshot and file hashes in the reproduction appendix. The one measured build took 1219.83 seconds and produced 5.45 GiB of stores. Extended timing statistics were unavailable. [Published manifest](../experiments/2026-12-04-m1-ait-snapshot/snapshot-manifest.json) · [Timing and tests](../experiments/2026-12-04-m1-ait-snapshot/verification.txt)

## 2026-12-04 — M2 baseline replay evidence

- **Implemented and validated.** The `fox-later` case filled 20 grouped slots in both conditions. Eligible groups decreased from 4,286 to 3,445 when AMiner was withheld. The AMiner anchor was still visible as supplied context. All selected 4,172 citation occurrences across the two runs resolved, and a repeat preserved selection and timeline order. [M2 baseline evidence](../experiments/2026-12-04-m2-baseline/README.md)
- **Presentation example.** Show the same supplied anchor beside the two timeline conditions. The selected slots represented 1,724 and 2,448 archived records respectively. Use this contrast to explain the grouped review budget and separate opening of source records. The run covers evidence eligibility and chronology. Comparative retrieval results need the later frozen reference and models. [Replay algorithm](LLD.md#replay-and-ranking-interfaces)

## 2026-12-04 — M4 baseline browser demonstration

- **Implemented and validated.** The local investigation page runs the same baseline engine as the CLI. The masked `fox-later` demonstration fills all 20 slots and retains the supplied AMiner anchor. The interface displays each original rank in chronological order and opens the underlying record and group-member list. The tested browser and CLI pair agreed on ranks, fingerprints and source provenance. [M4 browser evidence](../experiments/2026-12-04-m4-browser/README.md)
- **Defense sequence.** Run the baseline with all archived detectors, withhold AMiner, show the fixed case window and held anchor, and open a cited archive line from the masked timeline. Export the saved JSON to show reproducibility. Treat the demo as baseline workflow evidence. Formal relevance and learned comparisons await adjudication and fitting. [M4 runbook](../experiments/2026-12-04-m4-browser/README.md)

## 2026-12-04 — M3 provisional adjudication evidence

- **Initial review only.** An identified AI reviewer assessed 373 record presentations in 295 packets and retained 258 as unknown. The first-pass six-scenario minima were 11 grouped and 12 record-level negatives. Report the reviewer type and evidence criteria, and label these as provisional pre-fit diagnostics. The 52-packet blinded repeat is pending, so agreement and final fit eligibility remain unmeasured. [Aggregate evidence](../experiments/2026-12-04-m3-pre-fit/first-pass-summary.json)
- **Candidate methods figure.** Show the evidence path from pinned publisher labels and exact archived locators through case-specific judgments, repeat agreement, and class-floor checks. Mark the reserve as conditional on the reviewed base sample. Include a representative source-corroborated reason and the unknown rate in the methods appendix. Use aggregate counts and omit archival payloads from slides. [M3 review procedure](../experiments/2026-12-04-m3-pre-fit/README.md)

## 2026-12-04 — M3 final pre-fit support

- **Methods and results.** The base review failed 27 of 128 checks. The approved reserve supplied 64 reviewed groups, 58 from antivirus updates. After adding it, all 128 checks passed. Minimum distinct negatives were 59 grouped and 67 record-level. The methods table can pair the base and final fit minima with the reserve evidence mix. [Completion summary](../experiments/2026-12-04-m3-pre-fit/completion-summary.json)
- **Review limitation.** The AI reviewer repeated 52 base and 13 reserve packets with the user-approved shortened interval. The base matched 66 of 68 record decisions and the two disagreements remained unknown. The reserve matched 15 of 15 routine-update decisions. Describe these as immediate same-AI agreement on the reviewed subset and disclose the short elapsed times, reuse of session context and low reserve diversity. These checks establish input readiness. Model quality and robustness await held-out evaluation. [D022](DECISIONS.md#d022--m3-same-reviewer-interval-waiver--accepted-2026-12-04) · [M3 verification](../experiments/2026-12-04-m3-pre-fit/README.md)

## 2026-12-04 — M5 portable ranker evidence

- **Training and numeric validation.** Eight nested outer folds produced 192 fit bundles, 528 converged model fits, 504 inner validations and 24 verified outer scorer imports. Use the variant-by-`C` table to document inner selection. Mention the maximum fixed-fixture discrepancy of `2.66e-15` and that one real bundle, scorer and validation reproduced through independent commands. [M5 runbook](../experiments/2026-12-04-m5-portable-ranker/README.md)
- **Scope of the evidence.** The portable artifact carries one fitted time transform and numeric logistic coefficients. The fit and validation profiles measure a local Apple M1 implementation. Retrieval effectiveness, detector-withholding outcomes and source-review claims require the later assessment. [Evaluation gates](EVALUATION.md#execution-acceptance-criteria)

## 2026-12-04 — M6 defense workflow

- **Verified prototype.** The four-run comparison on `fox-later` supports both rankers, with all detectors and with AMiner withheld. The fitted model stayed fixed across source conditions. Use the comparison, group-member inspection and JSON export for the defense. The 2,556 cited source records matched the archive bytes. The single-case exercise establishes replay and provenance behavior. [M6 runbook](../experiments/2026-12-04-m6-comparison/README.md)

## 2026-12-04 — M7 documented retrieval checkpoint

- **Measured grouped benchmark.** At 20 slots, the learned ranker averaged +0.63 percentage points of documented full-reference recall with all sources and +0.62 points across the three detector masks. The equal-weight withheld difference was positive in two scenarios and negative in six. Show those scenario-level differences beside the mean and report detector-specific visibility. Use the matched descriptive results to discuss variability across the evaluated scenarios. [M7 results](../experiments/2026-12-04-m7-evaluation/README.md#primary-grouped-benchmark-at-20-slots)
- **Output review status.** The documented-reference metrics and E6 packet draw are frozen. The D024 repeat agreed on 42 of 42 payload judgments in shared context. E6 verified 13 unrelated case-units in one scenario. Present output counts, coverage and precision bounds under the sparse-evidence fallback. [Evaluation procedure](../experiments/2026-12-04-m7-evaluation/README.md#blinded-output-review)
