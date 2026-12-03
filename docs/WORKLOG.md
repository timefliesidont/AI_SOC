# Work log

## 2026-12-03 — Planning handoff
- User requested a fresh start and transfer to an empty Codex project before research direction selection.
- Original supplied sources preserved; initial planning discussion consolidated; documentation policy and roadmap established.
- No implementation or experiments completed or claimed.
- Next: compare project directions, supported by literature and dataset feasibility.

## 2026-12-03 — Open Step 1 and compare research directions

- **Objective.** Re-establish project scope from the handoff and prepare the first research-direction decision.
- **Work performed.** Read `AGENTS.md`, `docs/CONTEXT.md`, `docs/ROADMAP.md` and `sources/README.md`. Read selected sections of the base survey from the publisher and checked primary literature and dataset releases for four candidate directions. Drafted a research objective, hypothesis and comparison for evidence-grounded alert triage.
- **Files changed.** `docs/DECISIONS.md`, `docs/RESEARCH.md`, `docs/REPORT_NOTES.md`, `docs/WORKLOG.md` and `sources/README.md`.
- **Evidence.** The AIT-ADS release provides alert files and phase windows, and its paper explains the limitations of event-matched labels. The Rieger et al. artifact describes labeled alert classification data and prior baselines. The source notes document where each supports a possible evaluation and what remains open.
- **Limitations.** This was a feasibility scan. The Rieger et al. publisher full text was unavailable via the browser tool. Dataset contents and label coverage were not independently tested. No reference implementation review, prototype work or experiments took place. D006 is proposed.
- **Next.** Ask the user to select the primary SOC workflow. Refine the research question and verify dataset and baseline feasibility for the chosen direction.

## 2026-12-03 — Explore supervised training within option B

- **Objective.** Determine what could be trained and what research depth would be defensible for a semester project.
- **Work performed.** Compared frozen-LLM prompting, a lightweight supervised alert classifier and LLM fine-tuning. Checked primary work on learned event context, trained LLM triage and selective deferral. Proposed a controlled comparison of alert-only and pre-alert-context features, plus an audit of explanation claims.
- **Files changed.** `docs/DECISIONS.md`, `docs/RESEARCH.md`, `docs/REPORT_NOTES.md`, `docs/WORKLOG.md` and `sources/README.md`.
- **Evidence and limitations.** Prior work establishes contextual triage, LLM training and deferral as previously studied ideas. Whether one candidate corpus provides enough reliable labels, contemporaneous evidence and independent scenarios is unverified. No model was trained and no experiments ran. D007 is proposed.
- **Next.** Seek agreement to explore supervised alert triage. If agreed, check whether candidate data can support the label definition and grouped evaluation before narrowing the method.

## 2026-12-03 — Explore an incident-level alternative to B

- **Objective.** Compare B with a deeper investigation task and a narrower technique-attribution fallback.
- **Work performed.** Checked prior anchor-based investigation and alert-sequence robustness studies. Verified that the AIT author artifact lists a CSV archive with time and event label fields, that ATLAS lists published audit-log artifacts, and that the CAM-LDS release carries technique labels. Drafted a controlled source-loss evaluation for learned incident evidence ranking.
- **Files changed.** `docs/DECISIONS.md`, `docs/RESEARCH.md`, `docs/REPORT_NOTES.md`, `docs/WORKLOG.md` and `sources/README.md`.
- **Evidence and limitations.** Source notes describe the released schemas and study results. This review did not unpack datasets or assess record-level label coverage and independent episode counts. No prototype or experiment was run. D008 is proposed, with data feasibility still open.
- **Next.** Ask whether to advance B or the C refinement to a data audit. Verify label provenance, independent cases and observable evidence before narrowing the research direction.

## 2026-12-03 — Audit candidate data for incident reconstruction

- **Objective.** Verify feasibility for D008 using the published artifacts and quantify coverage, repetition, ambiguity and detector availability.
- **Work performed.** Downloaded and hashed the AIT normalized alerts, raw alerts and phase labels. Counted all released rows, compared raw and normalized record keys in export order, reconciled time windows, and spot-checked routine update candidates within the main phases. Inspected one ATLAS sample archive as a fallback without executing its contents.
- **Files changed.** `docs/DECISIONS.md`, `docs/RESEARCH.md`, `docs/EVALUATION.md`, `docs/REPORT_NOTES.md`, `docs/WORKLOG.md`, `sources/README.md` and the script, aggregate output and reproduction notes in `experiments/2026-12-03-dataset-feasibility/`.
- **Evidence and limitations.** AIT provides three detectors and eight scenarios, with main-phase support from at least two detectors per scenario. One signature supplies 86.4% of event-labeled rows. Time labels and event labels differ. The initial network request failed under the sandbox, the first raw transfer timed out, and the resumed transfer passed the publisher checksum. `shasum` was retried with `LC_ALL=C` after a locale error. The audit did not adjudicate a general evaluation set or run a learned model. D009 is proposed.
- **Next.** Decide whether to adopt the scoped AIT study. If selected, define anchor selection and a small review protocol for in-window distractors before the final evaluation design.

## 2026-12-03 — Agree the research direction and close Step 1

- **Objective.** Record the user's selection of C and its dataset, and capture the place of supervised triage in the roadmap.
- **Work performed.** Marked D008 and D009 accepted. Recorded B as a proposed follow-on in D010 and superseded the original combined scope proposal in D004. Updated the roadmap, current context, PRD scope and evaluation status for Step 2.
- **Files changed.** `docs/DECISIONS.md`, `docs/ROADMAP.md`, `docs/CONTEXT.md`, `docs/PRD.md`, `docs/EVALUATION.md`, `docs/WORKLOG.md` and `docs/REPORT_NOTES.md`.
- **Evidence and limitations.** The user's choice follows the recorded AIT-ADS audit. The core is evidence recovery at a fixed review budget with one detector withheld in the paired condition. The findings will apply to documented evidence in held-out variants of a simulated sequence. No implementation or model experiment took place during scope sign-off.
- **Next.** Step 2 compares AIT-ADS, ATLAS, SAGE, and the missing-event prior work. Use a cited matrix of tasks, labels, held-out units, baselines and limits to refine the research question and contribution before product definition.

## 2026-12-03 — Step 2 literature review and research positioning

- **Objective.** Verify the nearest prior work, identify a defensible contribution within accepted Option C, and prepare the Step 3 approval decision.
- **Work performed.** Reviewed ten original studies and relevant author artifacts. Compared investigation units, data and labels, held-out procedures, comparators, metrics, and missing-evidence tests. Read the AIT-ADS, ATLAS, SAGE and SAAT material in more depth. Added Ning et al., AIRTAG, AlertBERT, MotifTrace, SherAgent and LODESTONE. Statically inspected the AlertBERT `simul-attacks` configuration and checked that listed chunk identifiers are disjoint across its three splits. Drafted comparison and proposed protocol diagrams.
- **Files changed.** `docs/LITERATURE_REVIEW.md`, `docs/RESEARCH.md`, `docs/DECISIONS.md`, `docs/ROADMAP.md`, `docs/CONTEXT.md`, `docs/EVALUATION.md`, `docs/WORKLOG.md`, `docs/REPORT_NOTES.md`, and `sources/README.md`.
- **Evidence and limitations.** Prior work precludes broad claims of novelty for ranking, reconstruction or missingness tests. The literature supports a conditional empirical contrast under whole-detector omission with an unchanged reference and review budget. Checked reported results and repository metadata. The linked MotifTrace artifact could not be inspected beyond the landing response, a paper-specific SAAT artifact was not verified, and a usable enterprise corpus was not verified for SherAgent. AIRTAG's abstract and body phrase relative gains inconsistently, so the review cites the explicit body rates. The search was targeted. No implementation, benchmark execution, or new project performance measurement was carried out. D011 remains proposed.
- **Next.** Seek approval for the Step 2 positioning and the Step 3 transition, with a recommendation to plan bounded distractor adjudication. Step 3 would define the analyst workflow and acceptance criteria within the already accepted scope.

## 2026-12-03 — Accept Step 2 and draft the Step 3 PRD

- **Objective.** Record the user's Step 2 approval and translate Option C into proposed product requirements and testable acceptance criteria.
- **Work performed.** Marked D011 accepted, including bounded manual distractor review, and updated the Step 2 records. Drafted the analyst and evaluator workflows, input/output expectations, sparse-evidence behavior, scope exclusions and acceptance checks. Proposed a single browser view and a saveable comparison output in D012.
- **Files changed.** `docs/PRD.md`, `docs/DECISIONS.md`, `docs/ROADMAP.md`, `docs/CONTEXT.md`, `docs/RESEARCH.md`, `docs/LITERATURE_REVIEW.md`, `docs/EVALUATION.md`, `docs/WORKLOG.md`, and `docs/REPORT_NOTES.md`.
- **Evidence and limitations.** Product requirements trace to D008, D009, D011 and the existing data audit. The anchor stays fixed in paired runs, detector masking precedes candidate selection, and every timeline entry requires an inspectable source. The delivery surface, detailed rubric, model, and evaluation parameters remain proposed or open. This session produced a requirements draft and no implementation or model measurements.
- **Next.** Review D012 and the acceptance criteria with the user. Once the product scope is agreed, use it to guide Step 4 architecture alternatives and boundaries.

## 2026-12-03 — Approve Step 3 delivery and draft the Step 4 HLD

- **Objective.** Record the accepted browser delivery and compare local architectures for the approved reconstruction workflow.
- **Work performed.** Marked D012 accepted. Compared Flask/Jinja, Streamlit and separate API/frontend options, and compared indexed SQLite access with DuckDB/Parquet. Checked official documentation and candidate licenses. Drafted the HLD with architecture and dataflow diagrams, shared replay behavior, data isolation, provenance and failure handling. Recorded the recommended stack and trade-offs in D013.
- **Files changed.** `docs/HLD.md`, `docs/PRD.md`, `docs/DECISIONS.md`, `docs/ROADMAP.md`, `docs/CONTEXT.md`, `docs/RESEARCH.md`, `docs/EVALUATION.md`, `docs/REPORT_NOTES.md`, `docs/WORKLOG.md`, and `sources/README.md`.
- **Evidence and limitations.** The proposal relies on the prior AIT audit and documented tool capabilities. Its central invariant is that the browser and benchmark share the same evidence rules, with source filtering before test-time context construction. The storage footprint, latency, operational reliability and model performance remain unmeasured. No application components were implemented. D013 remains proposed.
- **Next.** Seek architecture approval before Step 5. Then define replay and artifact contracts, ID and record-lookup rules, masking and ranking interfaces, and acceptance tests.

## 2026-12-03 — Address MacBook capacity and cloud fitting

- **Objective.** Resolve the training hardware concern while preserving the accepted local analyst workflow and study design.
- **Work performed.** Confirmed the host reports an M1 MacBook Air with 8 GB unified memory through filtered `system_profiler` output after `sysctl` was blocked. Reviewed official CPU estimator and cloud-runtime documentation. Marked the rest of the D013 architecture accepted and added D014 for portable CPU fitting. Updated the HLD with a fold-only export, a scorer import and local evaluation boundaries.
- **Files changed.** `docs/HLD.md`, `docs/DECISIONS.md`, `docs/ROADMAP.md`, `docs/CONTEXT.md`, `docs/EVALUATION.md`, `docs/RESEARCH.md`, `docs/REPORT_NOTES.md`, `docs/WORKLOG.md`, and `sources/README.md`.
- **Evidence and limitations.** Hardware inventory is verified on the task host. The feature matrix estimate is illustrative. Neither local nor cloud fitting has been profiled. The browser and evaluation remain local in the design. No project data was transferred and no cloud job was launched.
- **Next.** Confirm the portable CPU-training design. Step 5 can specify a provider-neutral training bundle and scorer import contract. Use a representative pilot during implementation to determine which compute environment the actual workload needs.

## 2026-12-03 — Accept portable fitting and draft Step 5

- **Objective.** Record the user's approval of portable CPU fitting and specify the low-level contracts for Option C.
- **Work performed.** Defined snapshot and source identity, shared replay and mask ordering, browser and comparison interfaces, fold bundles and scorer import, failure handling, and checks mapped to AC-01 through AC-06. Proposed regularized logistic regression and versioned record-level and repeat-aware review policies. Recorded the proposed contracts in D015.
- **Files changed.** `docs/LLD.md`, `docs/DECISIONS.md`, `docs/HLD.md`, `docs/ROADMAP.md`, `docs/CONTEXT.md`, `docs/EVALUATION.md`, `docs/RESEARCH.md`, `docs/REPORT_NOTES.md`, and this worklog.
- **Evidence and limits.** Reused the AIT-ADS archive and normalized-export audit to ground the provenance design. Checked the affected documentation links and PRD coverage. No product code, model fitting, cloud transfer, or product tests were run. Time and memory requirements remain unmeasured.
- **Next.** Review D015, then specify the primary review unit, case and anchor rules, grouped split, review budgets, adjudication and evaluation measures in Step 6. [LLD](LLD.md) · [Evaluation handoff](EVALUATION.md#step-5-inputs-to-the-evaluation-protocol)

## 2026-12-03 — Prepare the initial Git snapshot

- **Objective.** Put the research and design work to date under Git so it can be published later.
- **Work performed.** Initialized `main`, replaced the handoff prompt in the root README with the project overview and current status, and added ignores for local downloads, datasets, runtime files, credentials, and caches. Kept project documentation, the source register, and the feasibility audit script and results in the snapshot. Kept the supplied survey PDF local and retained its publisher citation.
- **Files changed.** `.gitignore`, `README.md`, `docs/CONTEXT.md`, `docs/RESEARCH.md`, `sources/README.md`, and this worklog. The initial snapshot also includes the previously written documents and experiment records.
- **Evidence and limits.** The tracked audit output contains aggregate measures, source hashes, and spot-check locators. Dataset archives and raw alerts stay outside Git. This session concerns the local repository.
- **Next.** Review D015 before Step 6.

## 2026-12-03 — Configure the GitHub remote

- **Objective.** Create a GitHub repository, configure `origin`, and push `main`.
- **Work performed.** Verified the local initial commit, completed browser-based GitHub authorization, created a private GitHub repository, and configured its HTTPS URL as `origin`.
- **Files changed.** This worklog.
- **Evidence and limits.** The first push targets `origin/main` and includes the research snapshot at `92c4a14`. [GitHub repository](https://github.com/timefliesidont/AI_SOC)
- **Next.** Verify the pushed branch against local `main`. The project roadmap still calls for review of D015 before Step 6.
