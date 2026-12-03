# EVALUATION

Status: formal evaluation protocol pending Step 6. AIT-ADS v1 and the fixed-budget detector-removal comparison are accepted as the study scope. Bounded manual distractor review is accepted as the labeling plan.

## Feasibility evidence — Option C, 2026-12-03

The AIT-ADS audit supports a study of incident evidence retrieval with detector output withheld across held-out testbed variants. It shows a need for grouped evaluation by scenario and phase, explicit treatment of unmatched rows as unknown, and a baseline that tests whether detector signatures alone explain apparent performance. Phase and event labels have different semantics. Positive-reference coverage and the share of evidence remaining after source removal are observable from the release. Scoring unrelated selections would additionally require a documented adjudicated subset. Exact metrics, anchor selection, adjudication, the review-budget value, train/test allocations and model remain open. [Audit and reproduction](../experiments/2026-12-03-dataset-feasibility/README.md) · [Accepted dataset decision](DECISIONS.md#d009--ait-ads-v1-for-the-scoped-option-c-study--accepted-2026-12-03)

## Candidate measures from Step 2

Use the same reviewed reference, available-source record mapping and review budget across ranking methods. Report the observable fraction, recovery among observable reference units, and recovery against the full reference. Record zero-visibility cases and phase coverage explicitly. A host-and-time rule is the accepted baseline family. Temporal proximity and signature-only scores are proposed diagnostic comparators. The approved bounded manual review is intended to support counts of verified unrelated records among the outputs. If the judged subset is insufficient, retain documented-evidence recovery as the primary outcome and report the limits on unrelated-record scoring. The rubric, sampling, and protocol details await the evaluation design phase. [Proposed methodology](LITERATURE_REVIEW.md#proposed-methodology-within-the-accepted-scope) · [Accepted labeling plan](DECISIONS.md#d011--research-positioning-and-evidence-labeling--accepted-2026-12-03)

## Architecture traceability — accepted in Step 4

The HLD uses one shared replay engine for browser and batch comparisons, with detector filtering before context construction and evaluation labels accessed only in offline training or scoring. Each successful run should record the dataset and case references, condition, budget, method or model identity, settings, selected record locators and timing. Score held-out references separately from replay. This arrangement supports repeatable masking and denominator checks without deciding the final measurement protocol. [HLD replay invariants](HLD.md#replay-flow-and-invariants)

For portable fitting, retain the fold bundle and artifact fingerprints and the fitting environment in the run provenance. Validate the imported scorer on a fixed non-held-out fixture. Record feature-preparation time and memory, fitting time and memory on the selected compute host, and local replay latency separately. Train/validation examples transferred for a fold come only from its outer training groups. The held-out references remain on the local evaluator. [Portable training design](HLD.md#portable-offline-training)

## Step 5 inputs to the evaluation protocol

The replay contract proposes one candidate universe for both rankers, detector removal before candidate construction, and the same fold-specific scorer under both conditions. The anchor stays visible as supplied context and its review unit stays outside every measured selection. The artifact records the provenance needed for a separate evaluator to count full reference units, observable units and hits. [LLD evaluation boundary](LLD.md#evaluation-boundary)

Step 6 must define what counts as one review unit, how to judge mixed groups, and which repeat-aware comparison to use. It must also specify anchor and window selection, outer splits, review budgets, the bounded adjudication sample, model features and tuning, and the aggregation and uncertainty measures. The Step 5 logistic-regression and review-unit proposals are candidates for this protocol. [Replay and ranking interfaces](LLD.md#replay-and-ranking-interfaces)
