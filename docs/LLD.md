# Low-level design — Incident evidence reconstruction

2026-12-04 · Step 5 contracts, Step 6 evaluation traceability and the Step 7 implementation plan are approved. Version `1` below names the initial implementation contracts. M0 established the versioned identities, M1 verified the snapshot, and M2 verified the shared baseline replay. [PRD](PRD.md) · [HLD](HLD.md) · [D015](DECISIONS.md#d015--replay-and-artifact-contracts--accepted-2026-12-04) · [Milestones](IMPLEMENTATION.md)

## Evidence snapshot and identity

| Object | Proposed fields and semantics |
|---|---|
| Snapshot manifest v1 | `snapshot_id`, dataset/release ID, named input SHA-256 values, importer and observation-schema versions, verified member and per-scenario/detector row counts, and snapshot file hash. Derive the identity deterministically from the source digests and importer/projection versions. The generated file hash verifies the published local artifact. |
| Source locator | Raw ZIP SHA-256, exact archive member name, and 1-based physical line in that member. Retain a hash of the exact raw line bytes, including any original terminator. Derive `record_id` by hashing the UTF-8 archive hash, member name, and decimal line number separated by newline characters. Reject archive member names with embedded newlines or ambiguous resolution. An upstream detector ID is optional provenance. |
| Observed alert | `record_id`, `scenario_id`, `event_time_s` as integer Unix seconds from the normalized export, `detector` in `aminer`, `suricata`, `wazuh`, `signature`, literal rule description, reporting host/IP, and observed endpoint addresses if supported by the original fields. Represent unavailable fields as null. Retain the original raw timestamps in the source payload for inspection. |
| Raw record | `record_id`, source locator, and byte-preserved raw JSONL line. Read payloads for selected records or inspection by stable ID. |
| Offline judgment | `(case_id, record_id)`, state `relevant`, `unrelated`, or `unknown`, rubric version and local provenance. Record separate strict reference eligibility, phase occurrence when verified, and label source (`published`, `pre_fit_review`, `output_only_review`). Store freeze version, reason code and any reviewer evidence. Absence of a judgment is `unknown`. Details are proposed in the [Step 6 rubric](EVALUATION.md#3-ground-truth-and-bounded-adjudication). |

The `SourceLocator` stores `archive_sha256`, `member`, `line` and `raw_line_sha256`. Computing a record ID uses the first three fields. Byte verification uses the raw-line hash and preserves original line endings. Snapshot identity hashes the canonical JSON object with `schema_version`, `dataset_release_id`, `input_sha256`, `importer_version` and `observation_schema_version`. Canonical JSON encodes UTF-8 without Unicode escapes or insignificant whitespace, sorts object keys and rejects nonfinite numbers. The publication manifest adds size and SHA-256 for each SQLite file, counts by raw member and scenario/detector, and published phase counts. [Identity contracts](../src/ai_soc/contracts.py) · [Manifest shape](../schemas/v1/snapshot-manifest.schema.json) · [Synthetic identity examples](../tests/fixtures/identity-v1.json)

The offline importer scans the audited normalized export and the raw members in the authors' scenario-local order, checks the per-scenario counts and `(name, reporting IP, detector)` alignment, then binds each row to a raw locator. Multiple rows can share that projection. The pinned archive bytes and physical position preserve identity in those cases. Wazuh and Suricata are distinguished by the detector metadata even though their raw records share an archive member. A row-order mismatch, ambiguous member, malformed required field or duplicate locator blocks publishing the snapshot. Runtime relies on the verified snapshot manifest and opens the database read-only. Index observations on scenario, event time and a stable final sort key. Index raw payloads on `record_id`. Validation checks may read beyond a scoring window during preparation. [Audit and source-field checks](../experiments/2026-12-03-dataset-feasibility/README.md)

`build_snapshot(input_dir, spec, snapshot_dir)` consumes the pinned [input manifest](../configs/ait_ads_v1.json) and adds Suricata's nested event time and AMiner's last detection time to the join check. The staged stores and manifest publish under the same version directory. Interrupted staging stays private and a rerun uses fresh staging. In `evidence.sqlite`, the `observations_window` index orders `(scenario_id, event_time_s, record_id)`. The raw lookup verifies the locator-derived ID and exact-byte hash. `references.sqlite` contains only `source_labels` and `phase_windows` at M1. The evidence reader does not open that file. [Importer](../src/ai_soc/ait_import.py) · [Evidence repository](../src/ai_soc/evidence.py) · [M1 runbook](../experiments/2026-12-04-m1-ait-snapshot/README.md)

## Case and comparison contracts

| Object | Version 1 contract |
|---|---|
| Case preset | `case_id`, `snapshot_id`, `scenario_id`, `anchor_record_id`, `window_start_s`, `window_end_s`, `budget_k`, and `review_unit_policy_id`. The supplied anchor resolves within the same scenario and time interval `[window_start_s, window_end_s)`. `budget_k` is a positive integer within the configured bound. Case windows are defined by the replay protocol, independently of the labeled phase intervals. |
| Run request | Case ID, method ID, condition, and required artifact ID for the learned method. Conditions are `all_archived` and `withhold_detector` with one named detector. The case store supplies bounds and budget. The browser exposes local registered cases, including curator-supplied anchors. |
| Comparison request | Case ID, learned scorer ID, and one detector to withhold. Resolve the case once. Derive four requests covering both methods and both source conditions. Both learned runs use the same imported scorer. All four use the same anchor, budget, observation projection and review-unit policy. |
| Run result | `schema_version`, `run_id`, resolved case and configuration, detector condition, method/scorer IDs, snapshot and feature schema IDs, candidate and selected counts, ordered selected entries, operational status, reason when applicable, and timing. Each entry carries `unit_id`, representative `record_id`, source locator, detector, observed timestamp and rank. Model score metadata is optional for display and required for reproducibility of scored outputs. Treat scores as within-method ordering signals. |
| Comparison export | `schema_version`, `comparison_id`, resolved case, and the expected four keys by method and condition. Include validated run manifests/results and per-run status. A partial comparison may be saved for diagnosis. Formal scoring requires four compatible successful runs. Metrics and reference versions belong to the offline evaluation output. |

Durable run IDs identify executions. Repeating the same configuration may create a new run ID. A separate configuration fingerprint captures what was replayed, excluding generated IDs and timings. Time sensitivity, record eligibility and budget selections use the frozen case preset in formal comparisons. Exact window and budget values belong to Step 6.

M2 streams observations after SQL visibility filtering and accumulates groups for one recorded second at a time. The membership digest hashes newline-terminated canonical JSON arrays `[unit_id, sorted_member_ids]`, ordered by event second and then unit ID. The engine retains at most the configured number of ranked units after each step of heap selection. The selected entries store all member locators. `timeline` lists the corresponding one-based ranks in chronological order. The CLI publishes each JSON run using a private staged file and rename. [Replay engine](../src/ai_soc/replay.py) · [M2 evidence](../experiments/2026-12-04-m2-baseline/README.md)

## Replay and ranking interfaces

| Interface | Input and output | Constraints |
|---|---|---|
| `EvidenceRepository` | Fetch the anchor by ID, stream observations in the case window, or resolve a raw payload by ID | Query the scenario and time bounds with bound parameters. Apply exclusion of a detector in the candidate query. Resolve `record_id` against the known snapshot. |
| `ReviewUnitBuilder` | Permitted observations, anchor and policy → canonical units | Apply grouping after masking. Select representatives deterministically and retain membership in the unit mapping. Keep the anchor and its review unit out of the scored list. |
| `FeatureBuilder` | Anchor and candidate units → ordered numeric features | Consume the observation projection only. Fit learned transforms offline. Use anchor-relative time. Treat scenario and record IDs as routing or provenance only. |
| `Ranker` | Common candidate universe and scoring context → ordered units | Both methods rank the same eligible units. Missing entity fields remain unknown. Stable ID breaks ties after method-specific keys. |
| `ReplayEngine.run` | Validated request → result containing ranked entries and provenance | Same entry point for browser and batch execution. Recover up to `k` units and persist a result atomically. Rendering sorts the selected subset chronologically while retaining original rank. |
| `ComparisonRunner` | Comparison request → four keyed run outcomes | Validate matching conditions and artifact identities. Preserve valid siblings if one run fails. It never changes the request to make a failed case pass. |
| `EvaluationScorer` | Completed comparison, fixed reference mapping, scenario split and rubric → metrics and denominators | Separate from replay. It computes visibility before method-specific selection and reads held-out references only at assessment. |

### Review-unit policies

- `record-v1` treats each unique archived raw record as one review unit. The unit ID is the record ID. It is the simplest inspection policy.
- `second-signature-v1` groups alerts sharing scenario, normalized event second, detector, reporting host/IP and signature. Derive an ID from the complete ordered key and policy version. A record with a missing grouping field falls back to its record ID. Use the lexicographically smallest surviving record ID as a representative and retain the source members and count in the mapping. The timeline cites the representative and exposes the represented records when inspected. A group is a review convenience and can contain multiple distinct observations.
- Exclude the anchor's review unit under the active policy, including any surviving members of a matching group. Masking is applied before grouping, with the anchor resolved independently to identify the unit. The evaluator uses the same policy and anchor-unit exclusion. Use `second-signature-v1` as primary and `record-v1` as sensitivity. Group results retain member membership and inspection access so a documented supporting member can count toward retrieval independently of its representative's judgment. [Review unit rules](EVALUATION.md#review-unit-comparison)

### Ranking behavior

1. Resolve the anchor, validate the case and scorer, then fetch eligible observations. The mask is applied before grouping, contextual counts or any candidate transformation. Withholding the anchor's detector still permits the anchor as supplied context.
2. In the host-and-time baseline, prefer a verified match on reporting identity, then order by absolute time distance from the anchor and stable unit ID. Compare reporting IP when present for both records, otherwise compare known reporting hosts. A missing comparison is unknown and cannot create a match. The comparator ranks cross-host units in the common window.
3. The proposed version 1 feature vector uses absolute anchor-relative time distance under a fixed log transform, an after-anchor indicator, reporting-identity match and availability, exact observed endpoint overlap and availability, same-detector match and same-detector-and-signature match. The reporting sensor is distinct from the observed subject or endpoints. Step 6 defines the feature order, ablation and offline comparators. Keep feature generation versioned and shared by local fold preparation and replay. [Comparators and features](EVALUATION.md#shared-comparators-and-features)
4. The learned method initially uses regularized logistic regression, ordered by its positive-class decision score. A numeric score must be finite. Missing values use explicit availability flags and versioned encodings. Reference labels, label-derived windows, absolute replay dates, and case and source identifiers stay outside the feature vector. A bounded top-`k` selection can retain only the best units in memory when candidate groups are streamed in key order.
5. Save rank order in the run artifact. Present the selected subset by `(event_time_s, evidence_rank, unit_id)` so timestamp ties are stable. A timeline entry cites its observed record and does not impute a removed event.

```mermaid
sequenceDiagram
    participant B as Browser or batch
    participant E as Replay engine
    participant D as Evidence snapshot
    participant R as Ranker
    participant A as Result store
    B->>E: Frozen case, method and detector condition
    E->>D: Resolve anchor, query evidence with mask active
    D-->>E: Anchor and allowed observations
    E->>E: Build units and exclude the anchor unit
    E->>R: Score common candidate units
    R-->>E: Ordered units
    E->>A: Persist bounded selection and manifest
    E-->>B: Ranked selection and timeline metadata
```

## Local browser and export interface

| Route | Behavior |
|---|---|
| `GET /` | Show the local case catalog, method/condition controls and selected-case context. The browser passes stable identifiers rather than file paths. |
| `POST /api/v1/replays` | Run one registered case/method/condition and return its saved result. Validate all request fields and the expected scorer. |
| `POST /api/v1/comparisons` | Execute the four-run comparison from one resolved case and return the saved comparison ID and per-run outcomes. |
| `GET /api/v1/runs/{run_id}/records/{record_id}` | Return the cited raw record and provenance when the record belongs to that run's selected units or is its supplied anchor. Preserve detector visibility on inspection, including secondary group members. Treat archived text as inert. |
| `GET /api/v1/comparisons/{comparison_id}/export` | Download the saved comparison as versioned JSON, including run status and available results. |

Only loopback requests belong to the intended runtime. Use same-origin requests and validate the request origin for replay actions. Resolve paths from trusted local stores using known IDs. Present the source as text, with HTML escaping and no active links derived from log content. Persist results via staged writes and atomic rename on the same filesystem. Write the comparison after all expected run statuses are known. An orphan staging file or incomplete comparison does not qualify as a successful benchmark result.

M4 serves the two baseline methods with a native form and the shared JSON replay endpoint. The local run export route is `GET /api/v1/runs/{run_id}/export`. The inspection panel uses the run's supplied anchor and selected member IDs as its allowlist, compares the checked locator against the saved citation, and pages group members in sets of 24. The application opens the observation snapshot and reads runtime case presets; research labels remain outside the adapter. [M4 browser page](../experiments/2026-12-04-m4-browser/README.md)

The M6 comparison form and JSON endpoint call the same runner as `compare` in the CLI. A configured model directory resolves the case's outer refit by scenario, review policy and method. The registry checks the recorded split and bundle fingerprints before using the numeric scorer in either source condition. Each comparison export embeds the four runs and preserves baseline siblings when the scorer is unavailable. Verification used the live HTTP form, an isolated Chromium instance and the CLI. [M6 verification](../experiments/2026-12-04-m6-comparison/README.md)

| Fault or condition | Outcome |
|---|---|
| Unknown case, invalid request, invalid time range, or unsupported detector | Reject with a stable validation error and a user-readable message. Unknown IDs on lookup receive a not-found response. |
| Snapshot missing/corrupt, incompatible model or missing source locator | Mark the affected run failed with a diagnostic code. Treat it as ineligible for formal scoring. Keep any successful sibling results for inspection. |
| Valid run returns fewer than `k` units | Report success with the actual count and `empty` or `underfilled` evidence status. An `empty` result retains the supplied anchor and source condition in the view. |
| All requested slots filled | Report success with `filled` evidence status. Treat the selected evidence as the observed result for that method and case. |
| Invalid origin, out-of-run record ID, or unsafe artifact payload | Reject access or artifact loading before rendering or scoring. An unapproved record does not become accessible through URL manipulation. |

## Portable CPU training and model handoff

1. **Build one fold bundle locally.** The versioned bundle manifest lists snapshot, feature-schema and policy IDs, opaque fold and group tokens, fit parameters and seed, data-file SHA-256 values, class counts, row counts and expected array dimensions. Use numeric CSV plus a JSON manifest as the initial interoperable contract. Each row contains ordered feature values, a binary target, the proposed sample weight and opaque row/group tokens. Targets, weights and tokens are outside the feature matrix. Stream feature extraction and write one fit partition at a time. Build inner and outer fitting inputs from their assigned scenarios, with inner validation scored locally under the Step 6 proposal. The mapping from opaque tokens to cases and source records stays local. Retain `unknown` judgments locally and admit only reviewed or verified labels under the Step 6 rule.
2. **Fit with one portable trainer.** Use identical fitting logic and pinned dependencies on a local or cloud CPU. Verify schema, hashes, row counts, labels, group disjointness when inner validation is used, and finite feature values. Read only the fold inputs required for fitting. Fit any scaling or other fitted transformations on its training part, and record peak process memory and time. A fold with inadequate verified class coverage fails explicitly rather than inventing labels. Cloud compute is used through a manual, provider-neutral artifact handoff after the compute environment and transfer are chosen.
3. **Return a numeric artifact.** Scorer JSON v1 includes `artifact_id`, bundle and split fingerprints, snapshot/feature/policy versions, ordered feature names, coefficient vector, intercept, label convention, versioned allowed transform parameters, trainer/config revision, seed and fit-environment metadata. Define its ID as the digest of the immutable artifact payload under the documented serialization. Store the run manifest next to it. Accept only allowed numeric transform types and finite numeric parameters. The importer never executes code from a model artifact.
4. **Verify before replay.** Check the expected fold, input hash, feature names and their exact order, transform dimensions and valid scale values, and class orientation. Validate imported scores against a fixed non-held-out numeric fixture and the training library's expected scores within a documented absolute and relative tolerance. Require ordering parity on fixtures with score gaps larger than the tolerance and verify deterministic stable ties separately. Use the validated artifact for both detector conditions. Raw alerts, source locators, held-out labels, scoring and browser inference stay local.

M5 uses a portable directory containing only `bundle.json` and `fit.csv`. The bundle ID binds the manifest and CSV digest. The split fingerprint binds the case catalog, frozen protocol and assigned fit scenarios. The trainer checks the exact CSV columns, numeric values, dimensions, class support, group tokens and aggregate weights. Local preparation metadata, validation results and the signature control stay beside the portable directory. The signature control uses the same weighted outer refit draws. The registrar checks the training CSV digest, verifies the expected fit binding, and tests seven fixed portable fixture scores, their materially different orderings and their exact tie. [M5 commands and artifacts](../experiments/2026-12-04-m5-portable-ranker/README.md)

## Evaluation boundary

The run manifest and snapshot provide the anchor, window, visibility condition, exact selected units, and observed source membership. For each paired comparison, the scorer reads the frozen full reference `R` under the applicable review-unit policy. It derives `O` from qualifying members with observable records after the mask and before method-specific selection, and computes hits `H` from the reviewed top-`k`. Save counts, denominators and reason codes alongside `|O|/|R|`, `|H|/|O|`, and `|H|/|R|`. An empty `R` makes all three rates undefined. An empty `O` with a positive `R` gives zero visibility and zero full-reference recovery, with survivor recovery undefined. No hit can be counted from a withheld record. Unknown and disputed judgments remain distinct from verified unrelated selections. Aggregate by held-out scenario and retain case pairing. [Proposed reference construction and measures](EVALUATION.md)

The batch engine gives all rankers in one replay condition the same independently masked candidate stream. The prediction manifest binds the ranked results to the case and scorer plan. A verification receipt covers the complete matrix, source citations and chronology. The offline assessor requires that receipt and checks documented survivor units and complete selected memberships before scoring. The E6 packet set binds the prediction and assessment digests and keeps its case-unit sampling index local. [M7 evaluation runbook](../experiments/2026-12-04-m7-evaluation/README.md)

## Verification plan

The report directory is published after all tables and figures are built, with a manifest recording their file digests. The two illustrative timeline tables map each plotted rank to its source locator and corresponding frozen prediction file. [Report artifact manifest](../experiments/2026-12-04-m8-reproduction/report-manifest.json)

| Test focus | Planned expected result | PRD check |
|---|---|---|
| Corpus identity and join | Expected hashes, counts and ordering checks pass. Two raw records with the same normalized timestamp and signature still have different source IDs. A lookup returns exact source bytes. | AC-01, AC-03 |
| Case and replay validation | Resolve one known case, reject mismatched or corrupt artifacts, and distinguish a missing required input from an empty valid window. | AC-01, AC-05 |
| Mask isolation | Masked detector rows never reach candidates, group membership or computed context. A withheld-detector anchor survives only as supplied context. Both methods receive matching permitted candidates. | AC-02, AC-04 |
| Ranking, budget and display | Hand-check a baseline ordering, control for missing reporting identity, test tie behavior, exclude the anchor unit, and verify chronological display retains original rank. | AC-02, AC-03 |
| Source inspection | Test links for a selected unit and its allowed members, and deny access to unrelated or withheld record IDs. Render hostile-looking log text inertly. | AC-03, AC-04 |
| Fold and feature isolation | Assert disjoint outer and inner group policies. Alter offline judgments and confirm identical replay features and results for a fixed scorer. Adding held-out labels to the local research store does not change the fit bundle. | AC-04, AC-06 |
| Portable scorer parity | Validate a fixed non-held-out fixture, reject bad hashes, swapped fields, invalid numeric values, wrong folds and unsupported transforms. Check that fixture rank ordering matches the trainer. | AC-06 |
| Comparison and scoring | Complete a four-run fixture and recompute visibility, survivor recovery and full-reference recovery. Test zero denominators, unknown labels and a failed sibling export. | AC-04, AC-05, AC-06 |

Unit tests can use explicitly synthetic fixture records. At implementation time, also smoke-test one audited AIT case end to end for real source resolution and repeat a paired run using the same artifact. No product tests or training runs were executed in Step 5.

## Evaluation and implementation handoff

M3 uses the offline `ai_soc.research` modules to prepare a case catalog and strict reference store, check exact archive payload overlap, and import source-linked judgments. The import checks the packet-set fingerprint and supporting records. The repeat import records agreement and the D022 timing deviation where applicable. `folds check` reconciles disagreements to unknown, applies duplicate quarantine and checks class support on each fit partition under both review policies. A ready report binds the case, review and protocol digests to the local `fit-examples.private.json` fingerprint. M5 consumes fit-eligible examples for its selected training partition and tests isolation of the resulting numeric bundles. [M3 runbook](../experiments/2026-12-04-m3-pre-fit/README.md)

The [approved evaluation protocol](EVALUATION.md) specifies the two unit policies, nested folds, cases, budgets, comparative rankers, rubric, masks and numeric fixture tolerance. The benchmark manifest records the protocol, case/reference/fold fingerprints, scorer, permitted-member digest and each expected run. The four-run browser comparison remains the pair for one chosen detector. The offline runner can reuse its full-source results for the other detector pairs and score nested budget prefixes from a saved rank list of up to 50 units. Reference and output-review artifacts remain offline. The approved cloud option leaves provider selection and any actual transfer for implementation. [Step 7 milestones and commands](IMPLEMENTATION.md)
