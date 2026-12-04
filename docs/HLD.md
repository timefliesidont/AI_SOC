# High-level design — Incident evidence reconstruction

2026-12-03 · Step 4 accepted. The decision log records the approved browser workflow, saved comparison, core stack and portable fitting design. [D012](DECISIONS.md#d012--prototype-deliverables-and-analyst-workflow--accepted-2026-12-03) · [D013](DECISIONS.md#d013--local-application-and-core-stack--accepted-2026-12-03) · [D014](DECISIONS.md#d014--portable-cpu-training-with-a-cloud-option--accepted-2026-12-03)

## Design drivers

Provide one local investigation view and a repeatable comparison of a learned ranker and a host-and-time baseline on AIT-ADS v1. The same anchor, retrospective bounds and review budget apply to the full-source and one-detector-withheld conditions. Every returned timeline entry must resolve to the archived evidence it represents. The data audit found 2,655,821 alert rows, substantial repetition and differing event-level and time-window labels. The runtime therefore needs indexed window retrieval, exact source lookup, and separation of model-visible observations from evaluation references. [PRD](PRD.md) · [Dataset audit](../experiments/2026-12-03-dataset-feasibility/README.md)

## Architecture alternatives and recommended stack

| Option | Fit for this prototype | Trade-off |
|---|---|---|
| **Modular Python with Flask and Jinja (accepted)** | One same-origin browser application and one shared Python replay engine. Use local SQLite for evidence lookup and offline commands for preparation, training and evaluation. A small amount of browser JavaScript can support loading states and source inspection. | Gives the demo and benchmark an identical execution path. The team builds the timeline markup and a small set of request handlers. [Flask templating](https://flask.palletsprojects.com/en/stable/templating/) |
| **Streamlit with the same replay engine** | Python-native controls and a quick route to a presentable replay. Forms can batch interaction into explicit submissions. | Widget-driven reruns and session state require care to retain a comparison and keep record inspection from also rerunning scoring. Good fallback if implementing the browser interaction consumes too much time. [Streamlit forms](https://docs.streamlit.io/develop/concepts/architecture/forms) |
| **FastAPI with a separate browser frontend** | A typed HTTP boundary with OpenAPI and room for an independently evolving client. | Adds a frontend build and client/server integration to one local analyst workflow. Useful if the project later needs independent API consumers. [FastAPI features](https://fastapi.tiangolo.com/features/) |

| Concern | Recommended choice | Reason and alternative |
|---|---|---|
| Runtime | Python 3.12 as a starting environment | Matches the dataset audit runtime. Pin versions after checking dependencies and target hardware in implementation planning. [Audit reproduction](../experiments/2026-12-03-dataset-feasibility/README.md) |
| Evidence access | SQLite through Python's `sqlite3` module | The common workload is bounded scenario/time queries plus single-record lookups. Build an indexed local snapshot offline and open it read-only during replay. DuckDB/Parquet is a credible alternative for bulk analytical scans and column projection if profiling justifies it. Direct ZIP scans at replay time would repeat parsing and complicate source lookup. [SQLite query planning](https://www.sqlite.org/queryplanner.html) · [Python SQLite URIs](https://docs.python.org/3.12/library/sqlite3.html#how-to-work-with-sqlite-uris) · [DuckDB Parquet queries](https://duckdb.org/docs/current/guides/file_formats/query_parquet) |
| Initial learned scorer | scikit-learn for offline fitting, with regularized logistic regression as the first model to evaluate | A simple scorer makes the contextual-feature comparison interpretable and can run from explicit weights. The host-and-time rule is the primary baseline and signature-only scoring is a proposed shortcut control. A tree-based challenger would be a separate methodological choice if a stronger model comparison is needed. [scikit-learn logistic regression](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html) |
| View and exports | Jinja-rendered HTML with minimal browser JavaScript and versioned JSON run artifacts | The timeline is a view of the saved ranked selection. JSON can preserve structured provenance, ordered results, and multi-condition outcomes across browser and offline runs. Exact formats and contracts belong in Step 5. |

Flask is BSD-3-Clause, SQLite source is public domain, and scikit-learn is BSD-3-Clause. These checks describe candidate dependencies. Dataset and author artifact terms remain documented separately in the audit. [Flask license](https://flask.palletsprojects.com/en/stable/license/) · [SQLite copyright](https://www.sqlite.org/copyright.html) · [scikit-learn license](https://github.com/scikit-learn/scikit-learn/blob/main/COPYING)

## Component boundaries

```mermaid
flowchart LR
    subgraph Offline[Offline preparation and research]
        A[Versioned AIT alert archives] --> I[Corpus builder and verification]
        L[Published labels and reviewed judgments] --> R[Reference store]
        I --> S[Read-only evidence snapshot]
        S --> F[Local training-fold feature bundle]
        R -->|Training folds only| F
        F --> T[Offline CPU fit on local or cloud compute]
        T --> M[Versioned numeric scorer and manifest]
    end
    subgraph Replay[Local replay]
        U[Browser view] --> W[Web adapter]
        W --> E[Shared replay engine]
        S --> E
        M --> E
        E --> O[Ranked result and run manifest]
        O --> W
    end
    B[Batch comparison runner] --> E
    O --> V[Evaluation scorer]
    R -->|Held-out references| V
    V --> P[Paired comparison and metrics]
```

The boxes describe responsibilities and data access. The browser application calls the replay engine in the same Python process. Preparation and batch evaluation run as local commands. Fitting can use the same offline trainer locally or on a cloud CPU from a fold-specific feature bundle. The batch runner imports the replay engine directly, using the same candidate construction, masks and rankers as the browser. The evaluator reads ground truth after the engine returns a result.

| Component | Responsibilities and boundary |
|---|---|
| Corpus builder | Verify the input versions and hashes, stream released alerts, reconcile normalized rows with raw records, and build a checked snapshot and manifest offline. Preserve the exact source payload or a lossless local pointer to it. Keep reference-only fields in separate research artifacts. |
| Evidence repository and resolver | Retrieve observation fields by scenario and event-time window with the detector filter active. Resolve selected evidence back to its source payload using an immutable record locator. Store/index the narrow retrieval fields separately from larger payloads within the same local snapshot. |
| Replay engine | Validate a case and its snapshot, resolve the supplied anchor, apply source visibility to candidate records, build shared observation-only features, and call the chosen ranker. Select up to the common review budget, retain rank order, and return a stable chronological view with provenance. |
| Rankers and offline trainer | The rule scorer and learned scorer receive the same permitted inputs. Training assembles features through the shared path and joins eligible examples with training-fold references offline. Fit locally or ship only the fold bundle to a cloud CPU. Publish a versioned scorer artifact with feature and fit metadata. Use the same fitted fold artifact in both source conditions. |
| Browser adapter | Handle case selection, replay, timeline rendering, target record inspection and download of saved results. Render logged text as data. Display valid sparse results, input failure and the intentionally withheld condition distinctly. |
| Batch runner and evaluator | Execute the paired conditions for each frozen held-out case. Join selected and available evidence to the held-out reference outside the replay path. Report observable evidence, recovery of visible evidence, full-reference recovery at the budget, and adjudicated unrelated selections where the reference supports them. |
| Result and artifact writer | Preserve case, data and model versions, method configuration, condition, status, rank order, source locators and timing. Publish a comparison only when its required runs and references validate, with failed runs retained as diagnostics. |

## Replay flow and invariants

```mermaid
flowchart LR
    C[Case, fixed anchor, time bounds and budget] --> V[Validate corpus and case]
    V --> M[Apply detector visibility to archived rows]
    M --> F[Construct candidates and allowed context]
    F --> R[Run the selected ranker]
    R --> K[Select up to the review budget]
    K --> T[Show timeline with rank and source locators]
    K --> J[Save result and replay metadata]
```

1. **Validate the case.** Resolve the archive snapshot, case partition, time bounds, review budget, named detector condition and scorer. Load the selected alert separately as analyst-provided context. Artifact lookups use known local IDs and supported versions.
2. **Apply visibility first.** Filter detector rows before building any candidates, repeated-record groups, context features or test-case statistics. The separately supplied anchor can remain visible if its own detector is withheld. It is excluded from candidate evidence, budget accounting and the retrieval score. In a paired comparison, preserve the same anchor, review horizon, input-field policy, review-unit policy and budget across both methods and both conditions. Any derived feature cache would need to include the dataset, case, anchor, detector condition and feature-policy version in its identity.
3. **Rank shared input.** Construct a bounded common candidate universe and pass permitted observation fields to both methods. The host-and-time signal belongs in that baseline's ordering and does not silently remove cross-host candidates from the shared universe. Keep case/scenario identifiers for partitioning and provenance. Use relative time and observable metadata as scoring inputs, with exact features settled later. Define stable tie-breaking and handle a genuine underfilled result.
4. **Preserve the evidence trail.** Return the top entries with their original ranks, time ordering and record locators. A locator captures the approved archive version, member and line or a verified equivalent that distinguishes individual source records even when detector signatures and timestamps repeat. Read larger raw payloads on inspection or for the selected results rather than moving them through each candidate-scoring request.
5. **Score outside replay.** For each condition the assessor derives visible reference units from the archive, detector mask, case bounds and frozen reference mapping, before method-specific filtering. Record the total reference, visible reference and retrieved reference counts. An item that survives source removal but never reaches the selected output remains a retrieval miss. Unknown or disputed records retain their adjudication state. [Evaluation principles](EVALUATION.md) · [Proposed denominator definitions](LITERATURE_REVIEW.md#proposed-methodology-within-the-accepted-scope)

The offline prediction command uses the shared replay engine once per case, review policy and detector condition. It records ranked outputs for all planned methods over that candidate stream. A separate verification step seals the complete prediction matrix and checks source integrity before the reference assessor runs. The output review reads only the locked grouped primary results and keeps private adjudication artifacts under the local research directory. [M7 evaluation runbook](../experiments/2026-12-04-m7-evaluation/README.md)

### Training and evaluation isolation

The report command consumes the verified prediction manifest, the sealed documented-reference and E6 assessments, and their recorded timings. It matches the source fingerprints before building tables and figures. The tracked report evidence contains aggregate values and derived figures. Per-run source locators and review submissions stay in local artifacts. [M8 report pipeline](../experiments/2026-12-04-m8-reproduction/README.md#build-the-report-artifacts)

- Import published `event_label` and `time_label` plus any manual judgments into the research artifacts. The replay snapshot and observation-to-feature interface expose only approved observation fields and record locators. The browser displays case metadata known to the analyst and accesses the corresponding source record from the authorized replay result or supplied anchor.
- Split by whole scenario before fitting preprocessing, calibrating scores or selecting parameters. Training commands can read the selected training-fold judgments and the evidence they annotate. The held-out case references are read only by the assessment step. A run manifest records training and held-out grouping for formal results. Benchmark anchors may be curated offline and frozen before scoring, as specified in Step 2.
- Fit the learned scorer offline. For a linear model, prefer a versioned artifact containing numeric weights, intercept and the fitted feature-transform parameters, validated under a strict schema. Check that its application scores reproduce the training-library scores on fixed fixtures. Exact encoding and serialization tests belong in Step 5. [scikit-learn persistence and trust considerations](https://scikit-learn.org/stable/model_persistence.html)

### Portable offline training

The local machine reports an Apple M1 and 8 GB unified memory. The initial scorer is a CPU-fitting candidate. The full alert count does not predict fitting memory because samples are labeled anchor–candidate examples. For scale, a hypothetical dense matrix of 250,000 rows and 24 double-precision features occupies roughly 48 MB for values alone. That estimate excludes labels, candidate generation, pandas or NumPy copies, solver working memory and the simultaneous use of RAM by the OS. Measure feature preparation and fitting separately. [scikit-learn input and solver notes](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html)

1. **Prepare locally by outer fold.** Freeze case groups, build allowed features in bounded batches and write a training bundle with a feature schema version, dataset and fold identifiers, content hash, row count, and fitting configuration. The payload contains approved feature values, training labels, and opaque case/group identifiers as needed. Keep exact source locators and held-out case judgments in the local research workspace. Any inner validation is drawn only from the outer training groups.
2. **Fit using a pinned CPU environment.** Use the same trainer and declared dependencies in either location. In the hosted case, transfer the training-fold bundle and fitter inputs only. A standard Colab runtime is a candidate for a short pilot. Its sessions and resources vary. A dedicated CPU VM is an alternative if the user chooses that service and a fixed resource allocation is useful. [Colab resource limits](https://research.google.com/colaboratory/faq.html#resource-limits) · [Compute Engine machine families](https://docs.cloud.google.com/compute/docs/machine-resource)
3. **Bring back a portable artifact.** Return numeric weights, intercept, the fitted feature transforms, a feature order/schema ID, input and split fingerprints, library/Python versions, seed, compute environment and training diagnostics. Validate its schema, expected fold and provenance and compare scores on a fixed non-held-out fixture within a documented numerical tolerance. Use the validated artifact for both detector conditions on the local evaluator and for the browser demo.

The cloud option supplies temporary fitting compute. The replay service, evidence database, raw archive and held-out assessment are local, and the defense demo runs from already-imported artifacts. If local bundle preparation or replay becomes the limiting stage, record that result and propose a targeted change. Hosted provider choice and any transfer of real project bundles require a separate decision.

M5 implements this boundary with numeric-only fit directories and local model selection. Each inner validation replays the assigned scenario against its frozen documented reference. The portable artifact contains a linear score and one fitted scalar transform. The import path verifies parity with standard-library arithmetic. Registered scorers retain the expected fit provenance. [M5 evidence](../experiments/2026-12-04-m5-portable-ranker/README.md)

## Local operation and failure handling

- Prepare data and fit models outside the browser request path. Run one local browser application on a loopback address. Start with one bounded replay at a time and use the offline runner for full benchmark batches. There are no measured latency or throughput targets yet. Record build time, snapshot size, feature generation memory, fitting memory and time by host, and representative local replay timings during implementation and evaluation.
- Build snapshots in a staging location and publish a completed, versioned artifact after validation. Open a fixed version read-only for each run. Use a write location for results separate from the immutable inputs. If an input is missing, corrupt or incompatible with the selected scorer, mark any affected run incomplete, preserve valid independent output, and exclude the failed run from formal comparisons.
- Keep displayed records inert, use parameterized queries, and limit record inspection to approved archive locators. A record belonging only to a withheld detector can be displayed only when it is the externally supplied anchor. Timeline ordering communicates recorded time and leaves causality unresolved when source evidence is insufficient.

## Open details for the next phases

Steps 5 and 6 approve the replay contracts, portable artifact formats, cases, reference rubric, nested scenario folds and detector conditions. The case provenance and initial review support are documented. Each optional cloud fit receives only the relevant training partition, and inner validation stays local. The offline runner can reuse one full-source result per method and case across the three paired detector comparisons. Step 7 schedules a baseline-first slice and dense-case measurements before the complete evaluation. [LLD](LLD.md) · [Evaluation protocol](EVALUATION.md) · [Implementation plan](IMPLEMENTATION.md)

Step 8 M0 verified the package boundaries through separate base, training and reporting dependency groups. M1 publishes both stores in one versioned directory, with the evidence reader opening only the verified evidence file. The M4 loopback adapter uses the M2 baseline engine for the browser's run, source and export views. Training and formal scoring follow the adjudication gate. [M1 snapshot verification](../experiments/2026-12-04-m1-ait-snapshot/README.md) · [M4 browser evidence](../experiments/2026-12-04-m4-browser/README.md)

| PRD checks | Boundary to verify in Step 5 |
|---|---|
| AC-01 and AC-05 | Case validation and input readiness, with distinct valid-empty, under-budget and failed results |
| AC-02 and AC-03 | Deterministic selection, chronological display with ranks, and exact source-record resolution |
| AC-04 | A shared paired-run plan, source filtering before feature construction, and separate supplied-anchor handling |
| AC-06 | Replaying saved configuration against a verified snapshot, verifying artifact compatibility, and scoring reference denominators in the offline evaluator |
