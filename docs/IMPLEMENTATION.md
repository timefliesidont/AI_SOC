# Implementation plan — Incident evidence reconstruction

2026-12-04 · D021 is approved. Step 8 verified M0–M2 and the independent M4 baseline browser. M3's fit readiness requires adjudication. The user requested a pause at the M4 commit checkpoint. [Decisions](DECISIONS.md) · [Roadmap](ROADMAP.md) · [M4 evidence](../experiments/2026-12-04-m4-browser/README.md)

## 1. Scope and completion

Deliver one locally runnable AIT-ADS v1 investigation view and a reproducible offline comparison. Given an already-selected alert, rank archived evidence by host-and-time and by a fitted contextual linear scorer, then render the selected evidence by observed time with source inspection. A browser comparison pairs all archived detector outputs with one chosen detector withheld. The offline runner uses all three masks individually. It measures documented recovery at equal review budgets with the approved references and held-out scenario protocol.

Build first toward a working baseline investigation on one real case. Then import a real fold scorer, repeat the investigation with both methods, and expand to the formal evaluation. Keep the existing PRD workflow, D013 architecture, D014 fitting boundary, D015 replay contracts and D016–D020 protocol. The final study includes the pre-specified controls and record-level sensitivity. Defer alert triage, cloud hosting, identity inference, live ingestion and additional model families.

| Authority | Plan consequence |
|---|---|
| [PRD FR-01–FR-07 and AC-01–AC-06](PRD.md#product-acceptance-criteria) | One local analyst workflow, exact record evidence, valid sparse results, paired replay, reproducible JSON export and offline metrics. |
| [HLD boundaries](HLD.md#component-boundaries) | A single Python project and shared replay engine. Immutable local evidence and separate offline reference access. |
| [LLD version 1 contracts](LLD.md) | Stable locator-backed records, mask-first review units, deterministic ranks, saved outputs, and numeric scorer import. |
| [Evaluation E1–E6](EVALUATION.md#5-detector-withholding-and-experiment-matrix) | Frozen cases, bounded review, both unit policies, a primary 20-slot comparison, nested scenario selection and a complete detector-condition matrix. |
| [Preflight evidence](../experiments/2026-12-04-implementation-preflight/README.md) | 16 raw anchors match the archive, and the reserve has adequate plausible negative support. Formal review, fold label floors and product/runtime checks remain execution gates. |

## 2. Repository and stack

Planned tree. Keep files consolidated inside the listed modules until splitting them improves the boundaries. Existing research files and experiment records stay in place.

```text
pyproject.toml                       package metadata and dependency groups
.python-version                      CPython 3.12 interpreter selection
uv.lock                              cross-platform dependency versions and hashes
configs/
  ait_ads_v1.json                     release names, input digests and expected counts
  evaluation_v1.json                 approved case, rubric, experiment and fit configuration
schemas/v1/                          stable artifact shapes and examples
src/ai_soc/
  __main__.py                        CLI dispatch, input validation and exit status
  contracts.py                       versioned representations, IDs and manifests
  evidence.py                        AIT import and read-only observation/source access
  replay.py                          review units, mask-first replay and comparison
  ranking.py                         observable features and deterministic rankers
  artifacts.py                       atomic results, fold bundle and numeric scorer formats
  research/
    references.py                    case curation and strict references
    adjudication.py                  review packets, decisions and confidence checks
    folds.py                         fit/validation/test selection and feature bundles
    fit.py                           portable CPU fit and numeric artifact export
    evaluate.py                      prediction orchestration and isolated assessment
    report.py                        reproducible tables and figures from saved metrics
  web/
    app.py                           Flask routes and local request handling
    templates/                       one investigation view
    static/                          local CSS and small JavaScript controller
tests/
  fixtures/                          synthetic archives, judgments and numeric artifacts
  unit/                              identities, filters, comparator and metric arithmetic
  integration/                       offline, database and browser contract checks
  acceptance/                        documented real-AIT smoke and held-out verification
data/                                ignored datasets, snapshots and research references
artifacts/                           ignored outputs, private adjudication and model bundles
experiments/                         versioned configs, run manifests and shareable summaries
docs/                                requirements, design, protocol, decisions and report notes
sources/                             source register and reuse terms
```

| Layer | Planned choice and validation |
|---|---|
| Runtime | CPython 3.12 on Apple Silicon macOS, and CPython 3.12 on Linux CPU for portable fitting if authorized. M0 used CPython 3.12.4 on macOS 15.1.1 ARM64 with SQLite 3.45.3, and verified manylinux 2.28 x86-64 wheels. |
| Package, lock and test | M0 used `uv` 0.13.12 with `pyproject.toml` and `uv.lock`. The build backend is `hatchling==1.29.0` and the test group pins `pytest==9.0.2`. `uv run --locked` uses the checked lock. [uv locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/) · [Hatchling 1.29.0](https://pypi.org/project/hatchling/1.29.0/) · [pytest 9.0.2](https://pypi.org/project/pytest/9.0.2/) |
| Evidence and artifacts | Standard-library `sqlite3`, `zipfile`, `csv`, `hashlib`, `json`, `ipaddress` and `argparse`. Use SQLite read-only connections for runtime and separate files for evidence and references. Save schemas, JSON, CSV and manifests directly. |
| Run and web | `Flask==3.1.3` with its locked Jinja and Werkzeug dependencies, shared Python replay, same-origin static assets and loopback binding. Use Jinja escaping and text-only record rendering. [Flask 3.1.3](https://pypi.org/project/Flask/3.1.3/) · [Templating](https://flask.palletsprojects.com/en/stable/templating/) |
| Fitting | `train` dependency group with `scikit-learn==1.8.0` and NumPy resolving within `>=1.24.1,<3` under the lock. Use the published `lbfgs` API with `l1_ratio=0.0` for L2, `max_iter=1000`, `tol=1e-6` and the approved `C` grid. The pinned release lists CPython 3.12 wheels for macOS ARM64 and Linux x86-64. Local inference loads numeric weights and uses standard-library arithmetic. [scikit-learn 1.8.0 files](https://pypi.org/project/scikit-learn/1.8.0/#files) · [Estimator API](https://scikit-learn.org/1.8/modules/generated/sklearn.linear_model.LogisticRegression.html) |
| Figures | `report` group with `matplotlib==3.10.8`. Use its noninteractive backend for deterministic report-ready PNG and SVG where supported. Generate figures from saved metrics with versioned table/plot inputs. [Matplotlib 3.10.8](https://pypi.org/project/matplotlib/3.10.8/) |

M0 resolved the planned pins without changes. The base runtime and optional groups passed native import checks on macOS. On optional authorized cloud CPU, install the same project revision and locked fitting group, then run the native smoke tests there. The trainer emits the portable numeric artifact specified in the LLD. [M0 runbook](../experiments/2026-12-04-m0-environment-contracts/README.md)

## 3. Component interfaces and artifact contracts

| Boundary | Entrypoint and data | Integrity and responsibility |
|---|---|---|
| AIT importer → snapshot | `build_snapshot(input_dir, spec, snapshot_dir) -> snapshot_manifest`. Immutable `evidence.sqlite` holds narrow observations and keyed raw bytes. A separate `references.sqlite` holds normalized source labels and phase windows. | Verify input digests, scenario-local physical order, counts, detector mapping and source identity. Preserve normalized seconds and original source bytes. Commit both stores in staging and publish the directory atomically with its manifest. The observation interface exposes observation fields and record IDs. |
| Repository → replay | `get_anchor(record_id)`, `iter_observations(scenario, bounds, visible_detectors)`, `read_raw(record_id)`. | Select through a parameterized scenario/time query with the detector filter applied. Preserve anchor fetch separately. Use records exclusively from the verified snapshot. |
| Review units → ranking | `build_units(allowed_records, anchor, policy)`, `features(anchor, representative)`, `rank(units, ranker, limit)`. | One underlying unit stream per condition and policy. Exclude the anchor's active unit. Preserve canonical membership, stable representative and the candidate membership digest. Keep method-specific scoring and stable ties separate from eligibility. |
| Replay → browser or batch | `ReplayEngine.run(resolved_request) -> RunResultV1`, `ComparisonRunner.run(request) -> ComparisonV1`. | Persist rank order and selected member locators, and render from that selection by timestamp. Save the four browser cells and each status, with a retryable failed-run diagnosis. The benchmark can reuse the corresponding full-source result across masks. |
| Cases/reviews → folds | `prepare_references(snapshot, config)`, `make_review_packets(cases, references)`, `validate_fold_plan(cases, judgments)`, `build_fold_bundle(fit_partition) -> bundle`. | Derive source-linked judgments locally. Freeze primary references and pre-fit labels separately. Apply cross-scenario exact-payload exclusions after label-blind audit. Compute sample weights from the fit partition only. |
| Trainer → importer | `fit(bundle, config) -> scorer.json + fit-manifest.json`, `import_scorer(expected_bundle, artifact) -> validated scorer`. | Accept the fixed feature vector, weights, labels and opaque fit IDs. Verify input digests and convergence. Verify fold, transform and positive-class orientation on import plus the non-held-out numeric fixture. |
| Prediction → assessor | `predict(locked_plan, validated_scorers) -> prediction_manifest`, `score(manifest, frozen_references) -> case_metrics`. | Assessment reads the references only after successful outer predictions are frozen. Reconstruct visibility from permitted archive members, verify pair fingerprints and compute recovery and timeline metrics. Publication uses derived tables, raw counts and definedness reasons. |

### IDs, persistence and replay contracts

- Store the archive hash, raw member name, physical line and hash of exact source bytes. Compute `record_id` from SHA-256 of the archived hash, member and line separated by newlines, as defined in the LLD. Case IDs at the research layer use `<scenario>-early` or `<scenario>-later`. They bind to anchors and windows via a case manifest fingerprint.
- Use the normalized host/IP projection and the fixed group tuple in the evaluation protocol. Group IDs hash the compact JSON array `[policy_id, scenario_id, event_time_s, detector, reporting_host, reporting_ip, signature]`. The record policy uses `record_id`. A missing group field yields a singleton. Fingerprint canonical JSON as UTF-8 with sorted object keys, no insignificant whitespace and finite numbers. Hash immutable artifact content before inserting its ID field. Use deterministic ordering for CSV, member/event sets and comparison cells. M0 records golden serialization examples.
- Use a narrow SQLite index beginning with scenario and recorded second. In the group path, stream ordered observations with a deterministic suffix where profiling supports it. Store raw payload data separately from narrow observation columns in the same read-only evidence snapshot. Runtime opens only read paths under the verified local data root. Stage files beside their final directories, verify them, then publish completed snapshots and results atomically.
- The registered browser case uses 20 grouped slots. For formal evaluation derive immutable run configurations from the same anchor/window cases with the active review policy and an offline selection limit of 50. Score 5, 10, 20 and 50 from the saved ranked prefixes. Run fingerprints include case, snapshot, source condition, policy, selection limit, candidate membership, method and scorer. Generated run IDs and timings stay out of repeat validation fingerprints.
- Result schemas include resolved input IDs, method/scorer, permitted membership digest, counts, run status, evidence status and precise source citations. Inspect the supplied anchor and only the selected, permitted members of that run. The renderer keeps evidence rank alongside recorded order. A missing scorer is a learned-run input failure and is distinguishable from an empty valid result.
- Use positive-class signed scores as within-method ranking signals. The portable trainer emits only allowed numeric transforms and a coefficient vector, intercept, fixture scores, bundle provenance and finite diagnostics. Check fixtures with the accepted absolute and relative tolerances. Inner tuning and held-out scoring stay local. The browser reads a registered scorer for the case's scenario-specific fold after import.
- For failure recovery, validate content and inputs before registering IDs. Keep staging and failure diagnostics, retain successful siblings, and retry identical planned run keys only. Promote one validated result per plan cell into the frozen prediction manifest. Record new revisions for any correction. Report changes to research rules as protocol revisions through the decision log.

## 4. Milestones, dependencies and acceptance

Estimated focused effort assumes one developer, the current AIT archives, and the approved scope. Estimates exclude long-running jobs and reviewer scheduling. Start integration from fixtures, then verify one real archive case before running the complete benchmark.

**Execution status.** M0 was committed as `51b4016`, M1 as `161894c`, and M2 as `86f2fdc` on 2026-12-04. M4 ran the baseline through the browser, matched the CLI engine and verified source inspection before its commit `f94dcfb`. M3 passed all 128 fit checks after the approved reserve. M5 produced 192 bundles, 528 converged fits, 504 inner validations and 24 verified outer scorer imports. M6 verified the browser and CLI comparison on one real case across both methods and source conditions. M7 verified and reproduced the E1–E5 assessment and E6 output bounds. D024 records the immediate same-reviewer repeat. M8 reproduced the held-out results and E6 bounds byte-for-byte in a fresh locked environment and verified the offline defense demo. [M8 verification](../experiments/2026-12-04-m8-reproduction/README.md) · [M7 checkpoint](../experiments/2026-12-04-m7-evaluation/README.md) · [M6 record](../experiments/2026-12-04-m6-comparison/README.md) [M2 record](../experiments/2026-12-04-m2-baseline/README.md) · [M3 record](../experiments/2026-12-04-m3-pre-fit/README.md) · [M4 record](../experiments/2026-12-04-m4-browser/README.md) · [M5 record](../experiments/2026-12-04-m5-portable-ranker/README.md)

| Milestone | Depends on | Output and acceptance | Effort / complexity |
|---|---|---|---|
| M0 Environment and contracts | Step 8 authorization | Lock installs for base, train and report groups as applicable. Check wheel resolution for both target platforms. Smoke-check package imports, counted tool versions and the CLI help. Unit fixtures validate canonical IDs, schema versions and corrupt-input rejection. Record the exact commands in the runbook. | 3–4 h / low |
| M1 Pinned data and source resolution | M0 | Import synthetic archive and pinned AIT inputs. Match all expected source digests, scenario/detector counts and input ordering. Re-resolve all 16 checked anchors with exact archived bytes and raw timestamp evidence. Assert references only in the offline store. Exercise staged-import recovery by interrupting a fixture build. | 8–12 h / high |
| M2 Shared baseline replay | M1 | Replay one audited AIT case by CLI using `host_time`. Verify candidate equality across methods on a fixture, deterministic rank ties, inclusive start/exclusive end, group member lookup, both policy paths, mask-first filtering and the externally supplied masked-source anchor exception. Produce readable ranked JSON and chronological entries. Validate empty/underfilled versus missing-input states. | 8–12 h / medium |
| M3 Frozen cases, labels and folds | M1, M2 review-unit contract | Produce candidate presets and references, selected review packets, reviewed pre-fit judgments, exact-duplicate exclusions and the nested split manifest. Apply the approved reserve. Validate scenario disjointness and label floors for every required fit under both policies. Verify changing held-out labels cannot change a fit bundle. Produce case and class-support inventory before fitting. | 8–12 h engineering / high, plus review |
| M4 Baseline-first local browser | M2 and one registered case from M1/M3 | Display one real case with anchor, window, budget, condition, evidence count, rank and source inspection. Browser and CLI return equivalent baseline sets for matching configurations. Tests cover in-run and denied record lookups, inert logged text, locally scoped requests, error/empty states and stable time display. Keep the view ready to attach paired learned runs. | 6–9 h / medium |
| M5 Portable trainer and import | M2, M3 | Generate a synthetic bundle for contract tests and real bundles only after M3 succeeds. Fit the same weighted L2 model with locked dependencies. Select `C` using inner validation only. Verify exported manifests, transforms, finite scores, convergence and parity. Reject incompatible artifacts and distinguish missing results. Log resource use separately for preparation, fitting and local validation. | 8–12 h / high |
| M6 One-case end-to-end prototype | M4, M5 | Import a validated scorer and use the browser and CLI to run the same anchor, both methods and both conditions for one mask. Open every cited source including group members. Export JSON and replay it reproducibly. Demonstrate a sparse valid result and one failed-input diagnostic. Keep held-out metrics sealed. Satisfy PRD AC-01–AC-06 on synthetic and real smoke checks as applicable. | 3–5 h / medium |
| M7 Held-out experiments and assessment | M6 | Freeze E1–E5 predictions before reading held-out judgments. Run offline E6 adjudication after prediction freeze. Verify every required primary cell, counts, mask provenance, timeline integrity and all defined denominators. Recompute the locked analysis, record labels and deviations, and execute the EVALUATION.md timing protocol. Report per-scenario outcomes and negative or null lift if observed. | 8–12 h engineering / high, plus review |
| M8 Reproduction and academic evidence | M7 | Run the clean local reproduction checklist against the pinned inputs and approved bundles. Generate tables and figures from verified metrics, reconcile actual implementation against the PRD/HLD/LLD, and link each report claim to a run or named source. Verify the offline defense demo uses its imported artifact and source snapshot. | 4–6 h / medium |

**Total estimate.** 56–84 engineering hours plus approximately 6–12 reviewer hours across the positive audit, distractor review, output review and agreement check. These are planning estimates. Track actual time and resource use. The standard sole-reviewer schedule includes 48 hours before the blinded repeat. D022 waived that interval for M3. M4 can progress after a validated case while M3 review continues. Build the M2 and M4 baseline workflow before optimizing fit or batch runtime. Formal completion still includes the agreed sensitivity runs and reporting.

```mermaid
flowchart LR
    M0[M0 Environment and contracts] --> M1[M1 Data and sources]
    M1 --> M2[M2 Baseline replay]
    M2 --> M3[M3 Frozen cases and labels]
    M2 --> M4[M4 Baseline browser]
    M3 --> M5[M5 Fitting and import]
    M4 --> M6[M6 One-case prototype]
    M5 --> M6
    M6 --> M7[M7 Held-out evaluation]
    M7 --> M8[M8 Reproduction and report evidence]
```

## 5. Planned commands and run sequence

These are Step 8 command contracts. Implement and verify them in milestone order. Put `--config` and `--run-dir` consistently on the commands that emit versioned experiment data. Use explicit input and output paths in recorded transcripts.

| Gate | Command contract | Expected materialized output |
|---|---|---|
| Environment | `uv lock`, `uv lock --check`, `uv sync --locked --group train --group report`, `uv run --locked python -m ai_soc --help` | Verified lock, app imports and CLI help. Lock creation is a bootstrap action at M0. |
| Fixtures | `uv run --locked pytest -q -m 'not ait'` | Synthetic unit and integration test results, no archive downloads. |
| Data | `python -m ai_soc data verify --input-dir data/raw --manifest configs/ait_ads_v1.json`, then `data build` with the same inputs and `--snapshot-dir data/snapshots/ait-ads-v1` | Checked archive and snapshot manifests and two read-only corpus artifacts. [M1 runbook](../experiments/2026-12-04-m1-ait-snapshot/README.md) |
| Cases and review | `python -m ai_soc cases prepare`, `cases audit-duplicates`, `review prepare --stage pre-fit`, `review import --packet-dir … --submission …`, `folds check --initial …`. If negative support fails, use `review prepare --stage pre-fit-reserve` and pass the reserve imports with `folds check --reserve …`. | Registered cases, versioned positive reference, local blinded packets, adjudications and pre-fit coverage manifest. Exact commands and the M3 timing deviation are in the [M3 runbook](../experiments/2026-12-04-m3-pre-fit/README.md). |
| Baseline | `python -m ai_soc replay --case <case-id> --method host_time --condition all_archived` (repeat with `--condition withhold_detector --detector aminer`) | Ranked run artifact and timeline metadata for the same registered case. |
| Train and import | `python -m ai_soc folds prepare --fold <fold-id> --partition <fit-id> --policy <policy> --model <variant>`, `fit --bundle <path> --c <value>`, `model import --bundle <path> --artifact <path>`, `model validate --fold <fold-id> --scorer <id>`, `model select --fold <fold-id> --policy <policy> --model <variant>` | Local fit bundles, numeric candidate artifacts, matching inner validation manifests, selected parameters, outer refit and validated scorer catalog. `model validate` resolves the inner validation scenario from the scorer's partition. `model select` reads only that fold and variant's inner outcomes. |
| Browser/CLI parity | `python -m ai_soc serve --bind 127.0.0.1 --port 5000`, `compare --case <case-id> --withhold aminer --scorer <id>` | Same shared engine and scored output identities for corresponding requests. Browser exposes the [LLD routes](LLD.md#local-browser-and-export-interface). |
| Evaluation lock | `python -m ai_soc evaluate plan`, `evaluate predict`, `evaluate verify-predictions`, then `evaluate score` | Frozen protocol and execution manifests, validated source and rank artifacts, per-case and paired summary metrics. `score` verifies the expected complete primary outputs and records diagnostic exclusions. |
| Output review and report | `python -m ai_soc review prepare --stage output-only`, `review import --stage output-only`, `evaluate score-output`, `report build` | Post-prediction output evidence judgments, reviewed bounds and final machine-readable tables and figures. Main reference metrics must match the first score. |
| Real-AIT checks | `uv run --locked pytest -q -m ait` with local artifact paths supplied by the documented config | Explicit acceptance report using the pinned corpus and previously produced artifacts. |

After environment sync, invoke the Python commands from the locked environment with `uv run --locked` and the appropriate group. For each outer fold and model variant, prepare the seven fit partitions, fit and import three candidates per partition, and assess them locally on the matching inner validation scenario. Run `model select`, prepare the complete outer development partition, refit with the selected C and import the final artifact. For eight outer folds and three learned variants (grouped context, grouped ablation, and record context), plan up to 528 optimizer fits, plus the separate fitted signature-propensity tables. This is a schedule count. Fit one partition at a time and reuse immutable training feature bundles across the C grid. Verify fixture and real-case timings before estimating full-run CPU and storage cost.

The implemented local driver is `model train --fold all --run-dir <path>`. The single-stage `model validate` command takes the expected bundle, numeric artifact and assigned inner partition. The scorer remains bound to the specified fold and review/feature policy. [M5 reproduction](../experiments/2026-12-04-m5-portable-ranker/README.md#reproduce)

### Browser delivery

1. Serve a registered case catalog and one investigation view with a method choice and a detector availability control. Preserve the anchor and time bounds while switching method or condition. Read all output from the versioned replay result.
2. Render a chronological list with original ranks, grouped member counts, detector and source references. Display the supplied alert above the timeline. Provide a compact record detail view, with raw text escaped; show each allowed group member when requested.
3. Attach a paired comparison action after scorer import, with explicit success, sparse, failure and incomplete-comparison states. Save the export in the result store and expose a local download. On incomplete comparisons, retain each successful sibling and show why the remaining entries failed.
4. Test the view with the Flask test client and one local browser smoke flow using an actual replay. Make actions keyboard-accessible and verify that missing source rows and ties are legible. Keep research references and adjudication outside the browser surface. Use a pre-imported scorer for the offline defense demo.

## 6. Blockers, fallbacks and evidence records

| Blocker | Planned recovery and boundary |
|---|---|
| Archive hash, row order or raw locator disagreement | Stop publication for the affected corpus. Reacquire the pinned release and reproduce the targeted join check. If order cannot be verified, propose a versioned locator/join revision or seek a corrected upstream export. Preserve diagnostics. |
| Coarse references or inadequate confirmed negatives | Use the approved pre-fit reserve and rerun all class checks. Retain uncertain judgments as unknown. If an inner fit or refit still fails, keep baseline and reference-only evaluation available for diagnosis and bring a revised fit/annotation protocol to the user. Sparse output judgments may use D011's counts/bounds fallback without altering training. |
| Snapshot size, feature preparation or replay memory on 8 GB | Record wall time, peak RSS and uncompressed/published storage separately. Keep narrow indexed SQL queries, streamed grouping, one fit at a time and bounded top-50 memory. Profile sparse and dense cases before changing storage. For training compute alone prefer authorized D014 portability after a local pilot. |
| Package wheels or platform numeric differences | Resolve dependencies for the actual CPU architecture in M0. Prefer a pinned compatible version change before recording formal outputs. On import verify fixture score and ordering tolerances and disclose platform metadata. If parity fails, rerun the fitting task in the same local pinned environment and retain both manifests. |
| Long batch or one failed condition | Reuse a saved full-source result only when its fingerprint matches. Resume missing/failed cells without reallocating cases or changing masks or budgets. Preserve error manifests and require complete compatible primary cells before reporting a pair. |
| Benchmark feedback influences selection | Seal predicted outputs and pre-fit judgments. Keep validation and scorer selection inside each outer development split. If a later change uses results, record a new exploratory protocol and retain the original attempt. |
| Frontend time or time constraints | Keep one server-rendered investigation view and native controls, with simple JS reserved for interaction and status. Keep the CLI as the independent reproduction path and defer optional visual polish before reducing scientific coverage or approved product scope. |

For each completed milestone update the worklog with date, objective, files, exact commands, revision, environment, results, failures and next gate. Record material scope or method changes in the decision log before execution. Update the corresponding diagrams and contracts in the HLD/LLD when implemented behavior changes. Each formal run keeps a locked configuration, archive digest and source terms, case/reference/fold fingerprints, model metadata, per-condition statuses, metrics with denominators, timing and resource measurements, and a reproduction transcript. Track report-safe aggregates and figures under the experiment record. Keep raw inputs, case crosswalks, manual packets, scorer bundles and nonshareable manifests under ignored local data and artifact paths. Check reuse terms before publishing derived rows. In report notes mark findings as planned, implemented, tested or validated as appropriate.

## 7. Step 8 review gates

- **Milestone review.** D021 was approved on 2026-12-04. The user reviewed M1 and approved uninterrupted execution from M2. Run the prescribed checks, record outcomes and commit each passing milestone. Scientific review and authorization gates continue to apply.
- **Reviewer arrangement.** Use an independent reviewer for the subset when available. When the original reviewer repeats the subset, use the prescribed interval. D022 and D024 record the approved M3 and E6 timing deviations and their reporting requirements.
- **Compute.** Start with the local CPU for the pilot. If it cannot run the locked fitting tasks within the available machine resources, bring the measured bottleneck and a provider-neutral transfer proposal for approval under D014. Scheduling paid compute or transferring fold bundles remains a separate choice.
- **Protocol contingencies.** Revisit evaluation only if material input integrity, label coverage, or provenance gates fail. The approved pre-fit reserve and reporting fallback already cover the planned paths. A different training design, data source, or study claim needs a new recorded decision.

Step 8 is complete when the local workflow satisfies the six PRD acceptance checks, the formal protocol reaches its evaluation gates with transparent outcomes, and another reviewer can reproduce the figures and inspect the evidence from recorded artifacts. Positive model lift is a research hypothesis. [Product acceptance](PRD.md#product-acceptance-criteria) · [Evaluation gates](EVALUATION.md#10-approval-and-acceptance-gates)
