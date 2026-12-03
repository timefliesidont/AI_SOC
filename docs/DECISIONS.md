# Decision log

| ID | Decision | Status | Rationale |
|---|---|---|---|
| D001 | Restart without assuming midterm work | Accepted | Explicit user request |
| D002 | Avoid mandatory production deployment, orchestration and monitoring | Accepted scope constraint | Explicit user preference |
| D003 | Local research prototype with frontend, public/simulated data and API LLM | Proposed | Simpler infrastructure; feasibility still to be checked |
| D004 | Alert triage plus incident reconstruction | Superseded by D008–D010 | Preserved as the original proposal. The user selected reconstruction as the core study on 2026-12-03. |
| D005 | Maintain records for report and PPT | Accepted | Explicit user request |

For subsequent decisions record date, alternatives, evidence, trade-offs, consequences and status.

## D006 — Step 1 research direction — Proposed, 2026-12-03

**Context.** Choose one defensive analyst workflow with an observable output and data suitable for a locally runnable semester prototype. D004 remains a proposal from the handoff. The feasibility assessment below is qualitative and draws on the initial source notes in `RESEARCH.md`.

| Option | Prototype outcome | Candidate data and baseline | Candidate evaluation and main trade-off |
|---|---|---|---|
| A. Log anomaly detection | Rank suspicious authentication events for analyst review | LANL authentication events and known red-team events (S3). Compare against a frequency or rarity score. | Recall at a fixed review budget. Raw-event processing adds effort, and uncovered events have uncertain labels. |
| B. Evidence-grounded alert triage | Recommend whether one existing alert merits escalation and cite the supplied records supporting the verdict | Rieger et al.'s labeled simulated alerts (S6–S7) are a candidate for binary triage. AIT-ADS (S4–S5) is a candidate for related evidence, subject to validating alert-level labels and evidence links. Compare an alert-only LLM, the same LLM with related telemetry, and a rule-based baseline. | Confirmed attack-related alert recall, false positives on verified negatives, and the share of explanation claims supported by cited evidence. The main dependency is finding inputs with usable verdict labels and evidence in the same cases. |
| C. Incident timeline reconstruction | Given an incident window, produce a chronological timeline whose entries cite input alerts or events | AIT-ADS phase windows and, where available, event-level links from the underlying logs (S4–S5). Compare against a timestamp-sorted, deduplicated timeline. | Phase coverage, ordering errors and unsupported entries. More correlation and reference checking than single-alert triage. |
| D. Multi-agent alert investigation | Compare one investigator with a team of read-only analysis roles over the same fixed evidence | CORTEX as prior work (S8). A usable corpus with process-level reference traces remains unverified. Compare against one investigator under matched evidence access and a matched budget. | Verdict quality, evidence support, latency and cost. Higher coordination and evaluation effort, with effects harder to attribute. |

**Recommendation for discussion.** Start with B. Scope one unit of analysis to an existing alert and give the analyst a suggested verdict and a short evidence-linked explanation. Use C as a separate direction if producing a timeline is the desired outcome. Combining both under D004 would require validating two outputs.

**Draft objective and hypothesis.** Test whether giving the same LLM related, time-bounded telemetry changes escalation quality and the factual support of its explanations compared with the alert alone. Hypothesize that related evidence reduces false escalations at comparable confirmed-attack recall and improves factual support. The rule-based comparison tests whether any improvement also clears a simple non-LLM baseline.

**Possible contribution and consequences.** A reproducible, controlled comparison of what evidence adds to alert triage, including error analysis of unsupported claims and missed escalations. This depends on verifying adjudicated alerts, usable evidence, and leakage-safe splits before choosing a dataset. If B is selected, check prior work on context and evidence grounding and inspect candidate label/evidence coverage. The research direction, hypothesis, dataset and evaluation details await discussion and agreement.

## D007 — Train a model within option B — Proposed, 2026-12-03

**Context.** The user asked what would be trained and how to give the semester defense technical depth. The D006 version of B used a frozen LLM and a rule baseline. Neither D006 nor this refinement is accepted.

| Option | What is trained | Rationale and trade-off |
|---|---|---|
| Prompt-based triage (D006) | No project model | Isolates what adding evidence to an LLM changes. Scientific depth depends on label quality, controls and error analysis. |
| Supervised alert scoring with evidence-linked explanations | A lightweight classifier trained on adjudicated alert examples, with regularized logistic regression as an interpretable starting point. A frozen LLM can explain the result using the input records. | Gives the project a measurable learning task and lets the study isolate what telemetry adds. Depends on enough independent labeled incidents or scenarios, reliable negatives and evidence available at decision time. |
| Fine-tune a language model for triage | An adaptation of a pretrained model on labeled alert examples or curated evidence-linked targets | Tests task-specific language model training. Adds compute, training-target preparation and more demanding comparisons, with feasibility dependent on data and hardware. |

**Recommendation and draft question.** Pursue the supervised option if the data supports it. Does access to related, pre-alert telemetry increase the fraction of confirmed attack-related alerts found at a fixed review budget on unseen incidents or scenarios? Evaluate whether the explanations cite records that actually support their claims as a separate question. Treat attack relatedness as a study label and use an escalation label only where the data supplies one or a rubric supports adjudication.

**Candidate comparisons and controls.** Compare a detector-severity ranking where available, the same trained model family using alert fields alone or adding temporal/entity features, and a frozen LLM verdict baseline on the same cases and matched source evidence where feasible. Test removal of the temporal context and measure the missed confirmed alerts and benign alerts advanced at each selected budget. Fit preprocessing and the model on training data. Keep entire incidents or scenarios together, inspect duplicate signatures and near-identical alerts for shortcuts, and reserve test cases for final scoring. Establish the decision cutoff before constructing inputs. For explanations, assess whether each material claim is supported by its cited record on a manually reviewed sample, with a deterministic evidence summary as a candidate reference.

**Optional extension.** Defer uncertain cases to an analyst if there are sufficient independent validation cases. Fit or check confidence calibration separately and report the review load and missed confirmed alerts alongside the deferral rate. Existing research already covers contextual triage and selective deferral (S9–S12), so the project contribution must be framed around the specific question, data protocol, controlled comparisons and limits of the empirical result.

**Consequences and open decisions.** Verify that the same corpus can provide verdict labels, timestamped evidence and independent test cases. If evidence or splits are inadequate, revise the supervised proposal before choosing a stack or claiming feasibility. The choice of direction, model, dataset and exact evaluation protocol remains open.

## D008 — Incident evidence reconstruction with incomplete telemetry — Accepted, 2026-12-03

**Context.** The user asked for an alternative to B with meaningful, robust outcomes and comparable or greater research depth. This refines option C from D006. It focuses on an investigation after an analyst selects an alert and uses archived telemetry.

| Direction | Analyst outcome and evaluation | Main trade-off |
|---|---|---|
| B. Supervised alert triage (D007) | Prioritized alert queue. Measure confirmed attack-related alerts surfaced at a fixed review budget. | Simpler workflow. Requires defensible alert verdicts and linked context. |
| C. Incident evidence reconstruction (recommended alternative) | Given an anchor alert, return a compact timeline in which entries link to their source records. Measure how much independently labeled incident evidence is retrieved and how much unrelated evidence is included. | Richer investigation artifact and testable degradation under missing telemetry. Requires event-level references and adequate independent episodes. |
| Technique attribution from logs | Give an analyst ranked MITRE ATT&CK technique hypotheses from a bounded log window. Measure top-k performance on labeled cases and the effect of removing source types. | More direct reference labels in CAM-LDS (S17–S18). Narrower workflow. Attribution from preselected windows cannot establish end-to-end detection or reconstruction performance. |

**Draft question and method.** Given an analyst-selected alert, can a learned evidence ranker recover more verified incident events in the same number of reviewed records than a same-host/time-window rule, and how does that difference change if one detector's telemetry is absent? Train on reviewed anchor–candidate event associations where available. Use observed time and entity relationships as candidate features. Assemble selected records chronologically and retain source references. A simple temporal ranking and a host-and-time rule are candidate baselines. Test on whole held-out episodes or scenarios, group near-duplicates, and keep anchor choice and perturbations matched across methods.

**Candidate outcomes.** Use incident evidence recall at a fixed number of reviewed records and count verified unrelated records selected. In missing-source tests, report both how much of the complete reference remains observable and how much of the surviving reference is recovered. Preserve anchors across paired conditions and report results per episode or scenario. Scope phase coverage to phases with verifiable evidence. A timeline is a chronological view of observed evidence and supports only relationships that can be checked against records. A team can defend a negative result by showing where the learned ranker and heuristic diverge as evidence disappears.

**Evidence and consequences.** AIT-ADS has separate phase windows and an author CSV artifact with event and time label fields (S4–S5, S13). ATLAS provides raw and preprocessed audit-log artifacts as a separate lead (S14). Neither release has been checked for enough verification-ready anchor–event associations, reliable distractor labels, or independent cross-source episodes for this design. Count distinct episodes and inspect representative label matches and nonmatches before selecting C. Keep ambiguous records out of adjudicated negatives. ATLAS, SAGE and robustness work already study neighboring components (S14–S16). The proposed contribution is the controlled, incident-level comparison under source loss. Novelty and dataset selection remain open.

**Acceptance.** After reviewing the data audit, the user explicitly chose C. Given an analyst-selected alert, the project will rank archived incident evidence and present a timeline linked to source records. The study will compare a learned ranker with a host-and-time baseline at a fixed review budget on held-out simulated scenario variants, with matched conditions before and after withholding one detector's alerts. The paired cases will use the same supplied anchor. The working hypothesis is that temporal and entity context can improve retrieval over the heuristic at a matched budget. The evaluation will quantify any gain or loss under source removal. The model, feature set, review-budget value, and final metrics remain subject to later decisions. D009 records the dataset choice.

## D009 — AIT-ADS v1 for the scoped option C study — Accepted, 2026-12-03

**Context and outcome.** The dataset audit for D008 gives AIT-ADS v1 a conditional pass for testing evidence retrieval and detector removal across recurring simulated scenarios. The released exports reconcile, and all eight scenarios have at least two sources contributing event-labeled evidence within the main sequence. AIT's events are highly repetitive. The dataset supplies eight held-out scenario groups running variants of the same main sequence, with partial evidence labels.

**Options and rationale.** The user selected AIT-ADS v1 after the audit, based on available record references, archived records, and multi-detector phase coverage. ATLAS was considered as a fallback for audit-log evidence recovery with a revised missing-data question. Its sampled archive supplies malicious-entity files, and equivalent detector-level conditions are unverified. A broader study would require an independently labeled corpus with diverse cases and comparable visibility conditions.

**Trade-offs and consequences.** Restrict claims to retrieval of documented evidence in held-out variants of a simulated sequence. Avoid scoring missing or ambiguous labels as negatives. The proposed evaluation uses a bounded adjudicated subset of unrelated alerts, a signature-only comparator for shortcut learning, and scenario- and phase-level summaries to counter the volume skew. Raw detector fields distinguish reporting sensor from other entities. Before training, validate admissible anchors and the adjudication rubric. If the reviewed subset proves too thin, restrict evaluation to positive-reference recovery under a review budget. [Audit record](../experiments/2026-12-03-dataset-feasibility/README.md)

## D010 — Alert triage as a possible follow-on — Proposed, 2026-12-03

**Context and options.** The user asked whether B could follow C if feasible and time permits. The options are to finish with the C study, add a separate triage comparison after completing C, or combine both workflows in the core project. The agreed core scope is C (D008–D009). The earlier combined proposal (D004) is superseded.

**Recommendation and consequences.** Revisit supervised triage (D007) once C has a working prototype and reproducible evaluation, if time remains and suitable alert-level labels are verified. C starts with an analyst-selected anchor. B would instead prioritize alerts in a queue and should use evidence available by each triage decision time and a labeled set appropriate for that workflow. Data normalization and provenance checks may be reusable. Adding B would require its own objective, baselines and evaluation before implementation or any claim in the report.

## D011 — Research positioning and evidence labeling — Accepted, 2026-12-03

**Context and evidence.** The Step 2 review found precedent for anchor-based evidence recovery, learned grouping on AIT, alert omission, naturally incomplete enterprise investigation, and budgeted graph inspection. The reviewed papers do not provide the paired, equal-budget comparison specified by D008–D009 with both visibility and survivor recovery reported on a fixed AIT-ADS reference. The [literature review](LITERATURE_REVIEW.md#research-gap-and-contribution) documents the closest comparisons and limits of that finding.

**Options.** Position C as a bounded empirical evaluation of an established research problem, or attempt to claim a new reconstruction algorithm. Within the empirical evaluation, use documented positive-reference recovery only, or additionally plan a bounded adjudicated set of unrelated records to quantify false selections.

**Recommendation and trade-offs.** Use the empirical positioning and plan a small bounded adjudication effort. The methodology would report the fraction of the fixed reference that remains observable, recovery conditional on visibility, and end-to-end fixed-budget recovery. A limited manually reviewed subset can reveal extraneous evidence without treating every unmatched row as benign. Annotation effort and repeatability remain open. If the subset cannot support a meaningful estimate, use positive-reference recovery as the primary result and report the limits on false-selection measurement. The existing data and this review support a comparative study without grounds for a broad algorithmic novelty claim.

**Acceptance and consequences.** The user approved the empirical positioning, bounded manual distractor review, and the transition to Step 3. D008–D009 remain accepted. The exact anchor policy, model, review budget, reference rubric, additional baselines and grouped split remain open for later approval. The Step 2 literature review produced research positioning rather than project performance measurements.

## D012 — Prototype deliverables and analyst workflow — Accepted, 2026-12-03

**Context.** Step 3 translates the accepted C study into an inspectable local prototype. Analysts need a traceable timeline for a selected alert. Evaluators need a repeatable comparison across methods and detector conditions.

**Options.** Use a single local browser view with record inspection and a saveable comparison output, or a command-line replay that generates source-linked reports. Both can support the same research evaluation. The browser adds interface work and makes the defense demonstration easier to follow. The replay-only option reduces interface effort and requires the reviewer to inspect generated artifacts separately.

**Accepted choice.** The user approved one local browser view for the replay workflow and a saveable machine-readable comparison output. Keep the anchor, time bounds, detector condition, review budget, current result count, raw record reference, and empty/failure behavior available to the reviewer. Maintain bounded distractor adjudication as part of the evaluation workflow. The exact display design, file format and execution architecture remain for design.

**Consequences.** The user authorized Step 4 after reviewing the delivery choice in the [PRD](PRD.md). The scope, dataset and empirical positioning stay as accepted in D008, D009 and D011. Complete the prototype based on traceable behavior and reproducible evaluation, with the comparison outcome reported as measured.

## D013 — Local application and core stack — Accepted, 2026-12-03

**Context.** The approved product needs one browser investigation view and a reproducible paired evaluation. The corpus audit supports indexed archive access and highlights the need to isolate partial reference labels from observable alert fields.

**Options and rationale.** Choose a modular Python application with Flask/Jinja, a Streamlit adapter around the same replay engine, or an API/backend plus separate frontend. Recommend Flask/Jinja for explicit replay and record-inspection interactions without a separate frontend build. For evidence storage, choose an indexed, read-only SQLite snapshot or a DuckDB/Parquet analytical store. Recommend SQLite for bounded time-window lookups and exact record inspection. Actual replay performance remains to be measured.

**Stack and boundaries.** Use Python 3.12 as the starting environment, Flask/Jinja with a small amount of browser JavaScript, SQLite via `sqlite3`, scikit-learn for offline fitting, and versioned JSON result artifacts. Use the same Python replay engine from the browser and the offline comparison runner, with separate offline training and scoring access to the reference artifacts. Start the learned comparison with a regularized linear scorer candidate against the host-and-time rule. Detector filtering precedes candidate and context construction. Reference assessment and archive preparation are local offline operations. The original recommendation also placed fitting locally. D014 addresses the training location separately.

**Acceptance and consequences.** The user approved the application and stack recommendation apart from a question about relying on their MacBook for training. The design adds an offline corpus build and requires exact source locators. Local storage and replay timings remain to be measured. Exact contracts, dependency versions, train/test allocations and acceptance thresholds remain open. [HLD](HLD.md)

## D014 — Portable CPU training with a cloud option — Accepted, 2026-12-03

**Context.** The user raised a MacBook compute concern and asked about cloud training. The local host reported an Apple M1 MacBook Air with 8 GB unified memory and eight CPU cores. The dataset audit's alert-row count is a corpus measure. The learning workload depends on labeled anchor–candidate examples, feature count, in-memory copies and feature construction for each fold. No training time or peak memory has been measured.

**Options and trade-offs.** Keep fitting local for the simplest setup, use a remote CPU as the planned fitting environment, or make the same fold-based fitting entry point portable across both. A hosted notebook can provide temporary CPU compute but its resources and lifetime vary. A dedicated rented CPU VM is another option if repeatable resources are needed and the user chooses to incur the cost. A GPU allocation is unnecessary for the proposed regularized logistic regression baseline. Large preparation or evaluation stages need their own measurements.

**Accepted choice.** The user approved portable fitting on a local or cloud CPU and asked to move to Step 5. The Mac builds one approved training-fold bundle at a time by streaming local candidates. The bundle contains allowed numeric features, training labels, within-fold grouping and configuration where needed, and opaque identifiers. Keep raw archived alerts, the local case lookup and held-out judgments local. A cloud CPU runs the same pinned trainer and returns a versioned numeric scorer and fitted transforms, with the input fingerprint, fit configuration, package versions, seed and compute environment in the manifest. Validate numeric scores and top-ranked results on a fixed non-held-out fixture before using the artifact. Run the browser, replay and held-out scoring locally.

**Consequences.** Training can be moved without changing Option C, the evidence database, or the paired evaluation. If feature preparation rather than fitting exceeds the Mac's limits, measure it and bring any change in data location or compute needs back for approval. Provider, paid resources and any actual data transfer remain open. [Portable training architecture](HLD.md#portable-offline-training)

## D015 — Replay and artifact contracts — Proposed, 2026-12-03

**Context.** The local timeline, benchmark, and portable trainer need stable evidence identities and compatible results. The AIT-ADS audit found repeat-like records and verified the scenario-local order of the pinned normalized export against the raw archive.

**Options and trade-offs.** One shared replay contract keeps candidate eligibility and ranks comparable across browser and batch execution. Separate browser and evaluation paths would allow independent tuning and require additional parity checks. One unit per record gives direct provenance but can let repeated alerts dominate a fixed budget. Grouping by an observable signature key reduces that effect and requires decisions about mixed relevance within a group. A numeric linear scorer artifact is inspectable and portable but requires explicit feature ordering, transform validation and scorer parity checks.

**Proposed choice.** Give every raw record a stable source ID. Use a shared, mask-first replay engine, a versioned comparison export, and a numeric training-fold and model handoff. Keep the supplied anchor visible and exclude its review unit from scoring. Begin with a regularized logistic-regression candidate. Support record-level and repeat-aware units under separate policy IDs so Step 6 can select a primary policy and specify sensitivity analysis.

**Consequences.** The browser and evaluator can use the same ranked units and source references. Cloud and local fits use the same contract. The evaluation protocol still needs to set case rules, unit policy, label handling, splits and metrics. Contract approval and all implementation and tests remain pending. [Low-level design](LLD.md)
