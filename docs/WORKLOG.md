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
- **Next.** Review D015, then specify the primary review unit, case and anchor rules, grouped split, review budgets, adjudication and evaluation measures in Step 6. [LLD](LLD.md) · [Evaluation documentation](EVALUATION.md)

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

## 2026-12-03 — Draft Step 6 evaluation methodology

- **Objective.** Specify a reproducible comparison of evidence ranking and timeline reconstruction on held-out AIT-ADS v1 scenarios under matched review budgets and detector-output withholding.
- **Work performed.** Read the project instructions, accepted decisions, source notes, product/architecture/contract drafts and tracked audit. Rechecked relevant primary sources and documented three additional evaluation references. Re-downloaded the normalized and phase inputs and verified their pinned digests. Ran a read-only coverage check for the proposed anchor and crosswalk rules. Defined review units, references, bounded review, split and model selection, source masks, metrics, planned output tables and figures, threats and evaluation gates. Recorded D016–D019 as proposed and retained D015 as proposed.
- **Files changed.** `README.md`, `docs/CONTEXT.md`, `docs/DECISIONS.md`, `docs/EVALUATION.md`, `docs/HLD.md`, `docs/LLD.md`, `docs/PRD.md`, `docs/RESEARCH.md`, `docs/REPORT_NOTES.md`, `docs/ROADMAP.md`, `docs/WORKLOG.md`, `sources/README.md` and `experiments/2026-12-03-dataset-feasibility/README.md`.
- **Evidence and limitations.** The normalized-only calculation found a potential early and later anchor in all eight scenarios, 103–4,722 strict proxy groups per window, and uneven anchor and detector representation. Both direct downloads initially failed through the sandbox proxy and succeeded on the approved retry. The raw archive was outside this check. Raw anchors, review yield, class adequacy and runtime are pending. No project code, training, adjudication, replay or benchmark runs were undertaken. [Coverage procedure and actual observations](../experiments/2026-12-03-dataset-feasibility/README.md#step-6-normalized-case-feasibility)
- **Verification.** Reran the command from the audit documentation and matched all 16 table rows. Checked the new local cross-references, confirmed that the earlier decisions were preserved byte for byte, and passed `git diff --check`.
- **Next.** Review D015 and D016–D019 and obtain approval before Step 7. Once authorized, map the protocol to ordered implementation milestones and preflight checks. [Approval and evaluation acceptance](EVALUATION.md#10-approval-and-acceptance-gates)

## 2026-12-04 — Preflight, method approval and Step 7 plan

- **Objective.** Resolve D015–D019, check raw anchors and verified-negative availability, and map the approved workflow to an executable implementation plan.
- **Work performed.** Reviewed the project instructions and existing research, decision, product, architecture, evaluation and audit documentation. Reused the three pinned AIT archives and checked their SHA-256 digests. Linked all proposed anchors to exact raw lines, matched detector, description, reporting address and timestamp, and checked the Suricata endpoint projection. Recreated the base draw, inspected the conservative evidence-supported candidates, and measured a deterministic reserve across held-out scenario combinations. The user explicitly approved D015–D019 with the bounded reserve, recorded in D020. Drafted Step 7 and its D021 decision, with a baseline-first slice, portable trainer, distinct evaluation path and browser, independent milestone tests, effort estimates and fallbacks.
- **Files changed.** `README.md`, `docs/CONTEXT.md`, `docs/DECISIONS.md`, `docs/EVALUATION.md`, `docs/HLD.md`, `docs/IMPLEMENTATION.md`, `docs/LLD.md`, `docs/PRD.md`, `docs/REPORT_NOTES.md`, `docs/RESEARCH.md`, `docs/ROADMAP.md`, `docs/WORKLOG.md`, `sources/README.md` and the new read-only experiment record under `experiments/2026-12-04-implementation-preflight/`.
- **Evidence and limitations.** All 16 anchors matched raw, and all 306,635 Suricata rows had both parseable endpoints. The conservative base review candidates support a minimum of 10 grouped negatives across the six-scenario fit partitions. The exploratory reserve raises that minimum to 58, before formal eligibility judgments. No exact payload duplicate across scenarios was observed for the probed anchors or packets. Pinned package release requirements and wheel listings were checked, with full dependency lock resolution pending. No product implementation, dependency installation, training, benchmark replay or evaluation performance measurement occurred. [Audit](../experiments/2026-12-04-implementation-preflight/README.md) · [Plan](IMPLEMENTATION.md)
- **Verification.** Reran the documented audit and matched the aggregate JSON byte for byte. Checked 167 local Markdown links, preserved earlier accepted decisions, and verified the nine milestone entries, effort totals, fit count and `git diff --check`.
- **Next.** Obtain explicit approval of D021 before beginning Step 8. During execution, freeze the references, complete formal adjudication and verify every fit floor before model fitting. [Step 8 gate](IMPLEMENTATION.md#7-step-8-review-gates)

## 2026-12-04 — Step 8 readiness review

- **Objective and work performed.** Reviewed D021, the ordered implementation plan, the approved design and evaluation contracts, and their execution gates. Checked local interpreter and tool availability and located the three audited AIT-ADS v1 inputs under `/private/tmp/ai-soc-feasibility.JIGvTJ/`.
- **Files changed.** `docs/WORKLOG.md`.
- **Evidence and limitations.** CPython 3.12.4 is available on Darwin ARM64. `uv` was absent from `PATH`. The initial `shasum` call failed on the host locale. `LC_ALL=C shasum -a 256` completed and all three file hashes matched `ait-summary.json`. These are checks of the inputs in scratch storage. Snapshot import and source resolution remain M1 acceptance tests. The dependency lock and platform wheel checks are M0 work. Formal case/reference freeze, duplicate exclusions, adjudication and class floors remain pre-fit gates. No product implementation, dependency installation, replay or fit ran during this review. [Pinned input digests](../experiments/2026-12-03-dataset-feasibility/ait-summary.json) · [Evaluation gates](EVALUATION.md#10-approval-and-acceptance-gates)
- **Next.** Await explicit D021 approval, execute M0, and stop at its acceptance boundary for user review. M1 and M2 then establish the pinned snapshot and first real baseline CLI replay at successive review boundaries.

## 2026-12-04 — M0 environment and contracts

- **Objective.** Record D021 approval and verify the first implementation milestone before data import.
- **Work performed.** Bootstrapped uv 0.13.12 with a checked PyPI wheel, resolved the Python 3.12 lock, and added the package entry point, version 1 source/snapshot/review-unit identities, JSON shapes and synthetic golden fixtures. The contract code preserves the preflight's UTF-8 hashing rules and physical-line provenance. Runtime, fitting, reporting and testing dependencies use the approved separation and pins.
- **Files changed.** `.python-version`, `pyproject.toml`, `uv.lock`, `src/ai_soc/`, `schemas/v1/`, `tests/fixtures/identity-v1.json`, `tests/unit/test_contracts.py`, `experiments/2026-12-04-m0-environment-contracts/`, `README.md`, `sources/README.md`, and `docs/CONTEXT.md`, `DECISIONS.md`, `EVALUATION.md`, `HLD.md`, `IMPLEMENTATION.md`, `LLD.md`, `PRD.md`, `RESEARCH.md`, `REPORT_NOTES.md`, `ROADMAP.md` and `WORKLOG.md`.
- **Evidence and limitations.** macOS ARM64 passed base-only and all-group sync, dependency checks and imports. The Linux manylinux 2.28 x86-64 check installed 27 dependency wheels without builds. CLI help/version passed, an unknown option exited 2, all 26 synthetic tests passed, and 16 recorded preflight IDs matched. Linux execution, real snapshot integrity, replay, labels, fitting and benchmark outcomes remain later gates. pip bootstrap retries failed and the first uv sync was blocked by network sandboxing. The verified wheel and authorized sync resolved setup. [Commands and diagnostics](../experiments/2026-12-04-m0-environment-contracts/README.md) · [Console output](../experiments/2026-12-04-m0-environment-contracts/verification.txt)
- **Final verification.** Repeated the lock check, CLI help and 26 tests from the locked environment with the registry offline. `git diff --check` passed and all 205 local Markdown links resolved.
- **Next.** Stop for M0 review. M1 imports fixture and pinned AIT data, verifies all source locators and separates observed evidence from offline references.

## 2026-12-04 — M0 commit and M1 pinned data

- **Objective.** Commit M0 after user review and publish a verified AIT-ADS v1 snapshot for the baseline replay.
- **Work performed.** Committed the approved study plan and M0 implementation as `51b4016`. Added `data verify` and `data build`, versioned input and publication manifests, staged SQLite import and read-only observation/source lookup. Ran fixture tests, then imported the three pinned files and independently queried the published databases and original archive. The snapshot is local under `data/snapshots/ait-ads-v1/`.
- **Files changed.** `README.md`, `configs/ait_ads_v1.json`, `schemas/v1/snapshot-manifest.schema.json`, `src/ai_soc/{__main__,ait_import,contracts,evidence}.py`, `tests/integration/test_ait_import.py`, `tests/acceptance/test_ait_snapshot.py`, the `experiments/2026-12-04-m1-ait-snapshot/` record, and `docs/CONTEXT.md`, `EVALUATION.md`, `HLD.md`, `IMPLEMENTATION.md`, `LLD.md`, `RESEARCH.md`, `REPORT_NOTES.md`, `ROADMAP.md` and `WORKLOG.md`.
- **Evidence and limitations.** Published 2,655,821 observations and raw records across eight scenarios and 16 raw members. Confirmed matched offline label counts, 79 published phase windows, and both endpoints in all 306,635 Suricata observations. All 16 preflight anchors resolved to original bytes with raw timestamp agreement. 35 synthetic/contract tests and two real acceptance tests passed. The fixture interruption test recovered after one staged row. The full build was 1219.83 s and the stores total 5.45 GiB. The extended timing wrapper returned status 1 because its `sysctl` query was denied, leaving peak RSS unavailable. The CLI output, published manifest and acceptance checks verified publication. [Runbook and outputs](../experiments/2026-12-04-m1-ait-snapshot/README.md)
- **Next.** Stop for M1 review. M2 will run the first real host-and-time CLI replay with ranked JSON and source-linked chronology. Case/reference freeze and fitting are later gates.
- **Handoff.** The user reviewed M1 and directed its local commit and continued execution without intermediate engineering approval. Future milestone commits require documented passing checks. [D021 execution update](DECISIONS.md#d021--ordered-implementation-and-validation--accepted-2026-12-04)

## 2026-12-04 — M2 shared baseline replay

- **Objective.** Verify the first real replay and establish the shared membership and source-citation contract.
- **Work performed.** Committed M1 as `161894c`. Implemented streaming observation-only grouping, host-and-time and temporal ranking, stable chronology, checked source locators, and atomic run artifacts. Ran `fox-later` with every source and with AMiner withheld using the same 20-slot preset. Added fixture and real tests.
- **Files changed.** `configs/baseline_smoke_v1.json`, `src/ai_soc/{__main__,artifacts,evidence,ranking,replay}.py`, the M2 tests and experiment record, `README.md`, and `docs/{CONTEXT,IMPLEMENTATION,LLD,REPORT_NOTES,ROADMAP,WORKLOG}.md`.
- **Evidence.** All 44 tests passed in 47.65 s, including three real AIT tests. The two runs returned 20 slots each from 4,286 and 3,445 eligible units. All 4,172 selected source citations resolved. A fresh run reproduced the full-source ranks and fingerprints. An empty valid fixture and a missing-input failure returned distinct status. [M2 replay and console evidence](../experiments/2026-12-04-m2-baseline/README.md)
- **Limits and next step.** The smoke run used one preflight case and took no relevance measurements. Start M3 case/reference preparation and preserve the approved review and fit gates.

## 2026-12-04 — Independent M4 baseline browser checkpoint

- **Objective.** Verify the local browser investigation against the shared replay engine while formal M3 review is pending.
- **Work performed.** Added the loopback Flask and same-origin request boundary, native case controls, chronological timeline, export and paged source inspector. Exercised keyboard submission, detector withholding, exact source lookup and the final page of group members in the real browser. Kept M4's commit isolated from unadjudicated M3 work.
- **Files changed.** `src/ai_soc/web/`, the `serve` entry in `src/ai_soc/__main__.py`, M4 integration and acceptance tests, the M4 verification record and the relevant product, design, decision and milestone documents.
- **Evidence and limitations.** The isolated M2 plus M4 tree passed 48 tests in 70.27 s. A saved AMiner-withheld browser replay matched the actual CLI artifact on ranks, timeline, anchor and fingerprints. Browser inspection worked at 1440 and 390 px widths. The static detector could not resolve the Jinja stylesheet link; rendered typography was checked in the browser. [M4 runbook and transcript](../experiments/2026-12-04-m4-browser/README.md)
- **Next.** Commit M4 and pause at the user's request. The M3 pre-fit review is still the dependency for learned fitting. No human judgments or independent review are claimed for the prepared packets.

## 2026-12-04 — M3 pre-fit preparation, pending review

- **Objective.** Derive the formal case candidates and prepare the approved adjudication and fold gates while the baseline browser proceeds independently.
- **Work performed.** Added the evaluation configuration, case derivation, provisional offline references, blinded packet and repeat tooling, exact payload quarantine index, and nested split readiness checks. Recorded the runbook and results in `experiments/2026-12-04-m3-pre-fit/`. M3 working files are `configs/evaluation_v1.json`, `src/ai_soc/research/`, the offline CLI registrations in `src/ai_soc/__main__.py`, and `tests/integration/test_pre_fit.py`.
- **Evidence.** All 16 anchor and case reference counts matched preflight. The initial set has 295 packets. The label-blind audit checked 2,655,821 records and found zero cross-scenario exact payload copies. The readiness report planned eight outer folds and checked 128 split/policy rows. It reported only `missing_pre_fit_review_and_repeat`. Five new synthetic checks passed as part of the 53-test worktree run. [Preparation runbook and summary](../experiments/2026-12-04-m3-pre-fit/README.md)
- **Limits and next step.** The user requested a checkpoint pause after M4 and asked about Codex completing adjudication. Adjudication has not started during this pause. On resumption, record any AI-assisted decisions with their actual reviewer identity and evidence. Apply the independent subset or 48-hour blinded repeat requirement before freezing supervised inputs. M3 remains in the worktree pending its gate.

## 2026-12-04 — M3 initial adjudication

- **Objective and work performed.** Resumed M3, reviewed all 295 initial pre-fit packets using case-specific source evidence, imported the named AI submission, and prepared 52 blinded repeat packets. Cross-checked the pinned publisher labels, raw locators, and exact network or HTTP traces where available. Kept unresolved attributions unknown.
- **Files changed.** Added aggregate counts, artifact digests and the test transcript to the M3 experiment record. Updated the milestone status, research evidence and report notes. The submission, repeat packets and per-record provenance remain in ignored local artifacts. No code changed in this session.
- **Evidence and limitations.** The initial import accepted all 373 presentations. Counts were 83 relevant, 32 unrelated and 258 unknown. The full suite passed 53 tests in 75.52 s. The provisional minima were 11 grouped and 12 record-level negatives against a floor of 16. Agreement and final class support remain unmeasured. [Method and verification](../experiments/2026-12-04-m3-pre-fit/README.md#initial-review-and-verification)
- **Next.** Obtain the independent repeat or use the same-reviewer blinded repeat at or after `2026-12-06T01:53:07+05:30`. Rerun readiness and use the bounded reserve if the completed base review fails a fit floor. M3 is uncommitted and fitting has not started.

## 2026-12-04 — M3 pre-fit gate completion

- **Objective and work performed.** Completed both repeat reviews under the user-approved D022 interval waiver. Imported the 52-packet base repeat, retained both disagreements as unknown, and checked the full fit plan. The base negative floor failed, so the D020 selector drew eight reserve groups per scenario. Reviewed and imported the reserve and its 13-packet repeat, then regenerated the readiness report and fit-example inventory.
- **Files changed.** Added the explicit waiver and agreement provenance to the offline review importer and its integration test. Recorded D022 in the decision log and evaluation, documented the verified handoff in the low-level design and milestone records, and preserved the M3 aggregate summary and verification transcript.
- **Evidence.** Base support passed 101 of 128 checks. The reserve added 64 groups, with a 58/3/3 antivirus, package-request and other-incident mix. All 128 final checks passed, with minimum negative counts of 59 grouped and 67 record-level. Verified the case, review and readiness digests and reproduced the fit-support checks after removing held-out labels. The full suite passed 53 tests in 75.30 s. The first scratch submission command had an assignment error and succeeded after correction. A shell wrapper could not assign its exit-code variable, so the blocked base report was inspected directly before preparing the reserve. [Completion evidence](../experiments/2026-12-04-m3-pre-fit/README.md)
- **Limits and next step.** Same-AI agreement measured 66/68 on the base and 15/15 on the reserve. The short intervals and shared session context can inflate agreement. The reserve repeat contained only antivirus activity. Pause at the M3 commit. M5 will build and verify isolated training bundles, fit the portable model and validate scorer import.

## 2026-12-04 — M5 portable training and scorer import

- **Objective and work performed.** Resumed from clean commit `b13d435`. Read the approved design, evaluation and M3 runbook. Verified the frozen case, protocol, readiness, fit-inventory, review, quarantine and M1 snapshot digests. Implemented observable feature projection, per-partition weights, numeric bundle export, CPU fit, local inner selection and scorer registration. Limited local fit-label decoding to cases assigned to the current fit and kept validation label lookups within the designated inner scenario.
- **Files changed.** Added `research/fit.py`, `research/training.py`, `scorers.py` and training tests. Updated the CLI, shared ranking and replay interfaces, artifact staging and milestone records. Recorded commands and aggregate results under `experiments/2026-12-04-m5-portable-ranker/`.
- **Evidence.** All 58 tests passed in 79.92 s. Across eight outer folds and three variants, 192 bundles yielded 528 converged fits, 504 inner validations and 24 registered outer scorers. The largest numeric fixture difference was `2.66e-15`. Independent uncompressed inner replays matched the cached top-20 hit counts and denominators on both Harrison cases for all three variants. The dedicated real partition commands and a second complete run reproduced the numeric artifacts and inner outcomes. [M5 verification and commands](../experiments/2026-12-04-m5-portable-ranker/README.md)
- **Limits and next step.** Fitting and imports ran on a local Apple M1. Held-out assessment and output judgments remain sealed. Carry the grouped `holdout-fox` scorer into the M6 browser and CLI comparison for the registered real case.

## 2026-12-04 — M6 paired prototype implementation and automated verification

- **Objective and work performed.** Resolved the registered outer-fold numeric artifact for each replay case. Added learned inference, the shared four-cell comparison runner, CLI comparison, browser comparison form and versioned export. Added synthetic reference arithmetic checks to demonstrate distinct visibility, full-reference recall and survivor recall on a fixture.
- **Files changed.** Updated replay, artifacts, CLI and browser assets. Added the runtime model registry, offline reference-count helper and comparison tests. Recorded commands and aggregate results under `experiments/2026-12-04-m6-comparison/`.
- **Evidence.** All 60 tests passed in 70.00 s. The real HTTP adapter export for `fox-later` with AMiner withheld matched two CLI reproductions. All 2,556 distinct cited records matched the original archive bytes. The synthetic fixture verified an empty valid run and the real fixture verified the missing-scorer diagnostic. Held-out judgments were not opened. [Verification](../experiments/2026-12-04-m6-comparison/README.md)
- **Limits and next step.** The loopback app started with approved execution after a sandbox bind failure. The comparison form's live HTTP POST followed its redirect and returned a rendered page with four 20-slot cells. Desktop browser automation timed out even after reconnecting and trying the saved comparison URL. The native Brave attempt returned an expired continuation. Interactive browser and viewport inspection remain pending. Keep the M6 changes in the worktree until that acceptance check is complete.

## 2026-12-04 — M6 acceptance completed

- **Objective and work performed.** Resumed the browser acceptance check. The in-app bridge timed out again on the existing local tab. Used an isolated headless Chromium profile and left the user's browser and profile untouched. The browser test submits the real form, inspects the learned masked timeline and a secondary group member, checks two viewport sizes and downloads the comparison.
- **Files and evidence.** Added the Chromium test runner and recorded its result in the M6 runbook and summary. Chromium 158 rendered four 20-slot cells at 1440 × 900 and 390 × 844 with no horizontal overflow. The browser selected the expected timeline and group member and exported the same stable comparison fingerprint as the two CLI reproductions. [M6 verification](../experiments/2026-12-04-m6-comparison/README.md)
- **Limits and next step.** This was a single-case browser acceptance test with one mask. Held-out references remain sealed for the M7 prediction freeze.

## 2026-12-04 — M7 prediction freeze and held-out assessment

- **Objective and work performed.** Implemented the E1–E5 plan, mask-first batched replay, signature propensity comparator, prediction verification, and offline documented-reference assessment. Froze predictions before the assessor opened the reference stores. Implemented the bounded E6 packet draw, repeat tooling and output bounds, with a synthetic check for unresolved parts of partially inspected groups.
- **Files changed.** Updated the CLI, ranking and replay engine, reviewer packet handling and synthetic tests. Added prediction, assessment, and output-review modules. The experiment runbook, timing and overlap scripts, and aggregate checkpoint are under `experiments/2026-12-04-m7-evaluation/`.
- **Evidence.** Two complete 448-cell prediction runs matched stable ranks and provenance. Verified 1,108,711 citation occurrences in each run, with zero integrity or chronology violations. The independently scored assessments matched byte-for-byte. At 20 grouped slots, equal-weight withheld learned lift was +0.62 percentage points, positive in two scenarios and negative in six. The full test suite passed 63 tests after a synthetic CLI failure exposed an incorrect import path. [M7 checkpoint](../experiments/2026-12-04-m7-evaluation/README.md)
- **Limits and next step.** The E6 draw has 138 initial and 28 repeat packets. Reviewer assignment and judgments are pending. D022 authorizes no E6 timing deviation. The primary metrics remain fixed. Reproduce the approved timing protocol and complete review before committing M7.

## 2026-12-04 — M7 timing, coupling audit and E6 first pass

- **Objective and work performed.** Completed the approved fresh-process and warmed timing protocol and a fast-log/EVE linkage audit. The user approved a named Codex first pass with an independent repeat reviewer. Reviewed the 138 blinded initial packets and imported the source-supported decisions. Recorded the reviewer arrangement in D023.
- **Evidence.** All 16 timing cells completed with five warmed repetitions. Every timed selection matched the frozen top-20 prefix. The coupling audit found 131 unique fast-log/EVE links among 294 sampled Wazuh representatives in the Suricata-withheld primary outputs. The first pass recorded 22 relevant, 12 unrelated and 187 unknown payload judgments. [Aggregate checkpoint](../experiments/2026-12-04-m7-evaluation/checkpoint-summary.json)
- **Limits and next step.** The timing cache was uncontrolled and some concurrent local work overlapped. Initial judgments describe individual payloads. M7 awaits the independent repeat of 28 packets and the reconciled E6 assessment before commit. The private judgments and packet evidence remain local.

## 2026-12-04 — M7 E6 reconciliation

- **Objective and work performed.** The user superseded the independent E6 reviewer arrangement and authorized an immediate Codex repeat. Reviewed the 28 blinded packets against the evidence, checked exact source links, imported the decisions under the stage-scoped D024 waiver and recomputed E6 against both copies of the frozen assessment.
- **Files changed.** Added the D024 import guard and regression coverage for the distinct M3 and E6 waiver scopes. Updated the evaluation and implementation records, report notes, and M7 runbook and aggregate checkpoint. Individual decisions and raw source material remain in local artifacts.
- **Evidence.** The repeat agreed on 42 of 42 payload judgments after 253.74 seconds. Both E6 assessments matched byte-for-byte. E6 verified 13 distinct unrelated case-units in one scenario, which triggers the counts-and-bounds fallback. The E1–E5 assessment remained byte-identical across reproductions. All 64 tests passed in 71.85 seconds.
- **Limitations and next step.** This measures same-reviewer consistency in a shared context. The short interval and shared evidence tools can inflate agreement. Proceed to the M8 clean reproduction and academic evidence milestone.

## 2026-12-04 — M8 clean reproduction and academic evidence

- **Objective and work performed.** Reproduced the frozen benchmark from the committed M7 archive in a fresh offline uv environment. Verified the pinned release and frozen artifacts, reran the defense acceptance and full matrix, and compared both assessments. Added the provenance-checked report builder, case and review tables, source-linked examples, vector figures and acceptance crosswalk.
- **Files changed.** Added the report command and builder in `src/ai_soc`, plus reproduction commands, tracked aggregate tables, figures and receipts in `experiments/2026-12-04-m8-reproduction/`. Updated the root run instructions and the relevant milestone, product and design records.
- **Evidence and recoveries.** All 64 tests passed in the clean environment and the report worktree. The clean 448-cell matrix matched stable predictions and verified 1,108,711 citation occurrences. Both assessments and all 16 report files reproduced byte-for-byte. The defense demo reopened 2,556 distinct citations from the archive. A separate replay with a synthetic invalid reference file reproduced the same comparison fingerprint. The first report build failed while iterating the condition mapping as records. The corrected build passed, including digest, row-count and rendered-figure checks. The staged whitespace check flagged wrapped SVG path lines emitted by Matplotlib. After trimming those line endings in the builder, XML validation and a fresh two-run byte comparison passed. [M8 verification](../experiments/2026-12-04-m8-reproduction/README.md#recorded-checks)
- **Limitations and next step.** Clean reproduction used the pinned local snapshot and registered M5 weights on the same macOS ARM64 host. The evaluation remains descriptive across related scenarios and a partial reference. D024 agreement remains a shared-context same-reviewer result. Step 8 is complete and the report-ready evidence supports the academic write-up.

## 2026-12-04 — Project study guide and submission plan

- **Objective and work performed.** Checked remaining work against the roadmap and assembled a short study guide covering the research question, source-linked replay, training and evaluation, observed results, review limitations and defense demo.
- **Files and evidence.** Created a local Word study guide and kept it out of the GitHub publication at the user's request. Cross-checked the guide against the approved protocol and milestone records, including the primary M8 results table. Rendered and visually checked all seven pages. The guide includes the browser launch command and points to the M6 demo and M8 clean reproduction runbooks.
- **Limits and next step.** No new evaluation was run for the guide. The formal report, presentation and defense rehearsal remain. Confirm the course format and defense duration before finalizing the submission materials.
