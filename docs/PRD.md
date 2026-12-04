# Product requirements — Incident evidence reconstruction

2026-12-03 · Step 3 delivery approved. This document records the agreed workflow and its acceptance criteria for design. [Accepted delivery decision](DECISIONS.md#d012--prototype-deliverables-and-analyst-workflow--accepted-2026-12-03)

## Objective and users

A SOC analyst investigating an already-selected alert needs to locate relevant archived evidence within a limited review budget. The prototype ranks available AIT-ADS v1 records, selects up to the budget, and presents the selected records as a chronological, source-linked timeline. The research compares a learned evidence ranker with a host-and-time rule on held-out scenario variants, under paired conditions with every archived detector output available and with one detector's output withheld. An evaluator can reproduce the comparison and audit the provenance of individual results. [Accepted scope](DECISIONS.md#d008--incident-evidence-reconstruction-with-incomplete-telemetry--accepted-2026-12-03) · [Accepted research positioning](DECISIONS.md#d011--research-positioning-and-evidence-labeling--accepted-2026-12-03)

| User | Task | Useful result |
|---|---|---|
| Investigating analyst | Review the likely supporting evidence for one supplied alert | A compact timeline with the highest-ranked records, source pointers, and visible limits on evidence availability |
| Researcher or project examiner | Verify an example and compare methods and detector conditions | A reproducible run record, reviewable outputs and a comparison with stated reference and missingness assumptions |

The core workflow is retrospective and conditional on one externally supplied alert. The formal benchmark uses frozen anchors documented as related to the investigated incident. A single local browser timeline with source inspection and a saveable, machine-readable comparison are the approved deliverables. [Delivery decision](DECISIONS.md#d012--prototype-deliverables-and-analyst-workflow--accepted-2026-12-03)

## Core workflows

1. **Open a replay case.** Supply one anchor from the local AIT-ADS v1 archive or select it from the study cases. Review the anchor, retrospective time bounds and known source availability. Fixtures for the academic demo are identified as selected study cases.
2. **Review bounded evidence.** Run the selected ranking method over permitted records. Show up to the case's review budget in time order, with the original rank and a source reference on each entry. Inspect the source excerpt or record, distinguish the anchor from returned evidence, and show when few records were available or selected.
3. **Replay the paired comparison.** Reuse the same case, anchor, time bounds and review budget for both the learned ranker and host-and-time baseline. For each method, compare all archived sources with one named detector withheld. Save per-run outputs and enough provenance to reproduce the pairing. Evaluation references and manual judgments are maintained in research artifacts with the evaluation results.

```mermaid
flowchart LR
    A[Choose an archived case and one alert] --> B[Check time bounds and detector condition]
    B --> C[Review the bounded timeline]
    C --> D[Inspect a source record]
    C --> E[Compare the same case under the paired condition]
    E --> F[Save the comparison for review]
```

## Product inputs and outputs

| Item | Required information |
|---|---|
| Replay case input | Dataset version and local case reference, one anchor record, fixed time bounds, review budget, named method, and detector condition. An anchor supplied from the withheld detector is external context and stays outside the ranked records. |
| Timeline entry | Observed timestamp, short record description, detector, original evidence rank, and a stable source locator that resolves to the observed record. Show the reporting host separately from affected entities when both are known. |
| Timeline context | Anchor, time bounds, detector condition, actual count of returned entries, and any input or evidence limitation known for the run. Tied timestamps have a stable display order. |
| Research output | Case and anchor references, data and method identifiers, configuration and source condition, selected evidence in original rank order, source locators, and run outcome. Benchmark results include the reference or rubric version and denominators alongside availability, recovery, and any adjudicated unrelated selections. |

## Functional requirements

| ID | Requirement |
|---|---|
| FR-01 | Load version-identified local AIT-ADS v1 inputs and validate that the case, one anchor, detector condition and time bounds resolve. Report an invalid, missing or unreadable required input with an actionable error. |
| FR-02 | Return up to the fixed number of distinct review units using each core method. Build the timeline from the selected units in timestamp order. Preserve the anchor independently and exclude it from the review budget and retrieval score. |
| FR-03 | Let the reviewer inspect the observed source record behind every entry. Show the detector, observed timestamp and relevant entity information supported by that record. Treat scores as ordering signals. |
| FR-04 | Support full-archive and single-detector-withheld runs. Withhold the selected detector before constructing candidate evidence or context, and keep the supplied anchor fixed. Apply a consistent selection unit and review budget across methods. |
| FR-05 | Expose the case and run condition in each result and preserve comparison provenance. Save a machine-readable result that can be reviewed without reconstructing the output from the screen. |
| FR-06 | Distinguish a successful partial or empty result from a failed or incomplete data load. Say why a source was absent only when that information is known, such as a configured detector mask or an expected archive being unreadable. |
| FR-07 | Produce evaluation outputs using the review protocol. Keep time and event labels and manual judgments out of comparison ranking inputs. Save bounded distractor judgments and unknown or disputed labels in auditable research artifacts. |

### Handling sparse and unavailable evidence

| Situation | Expected product behavior |
|---|---|
| A detector is intentionally withheld | Name the detector in the comparison metadata. The anchor remains visible as supplied context even if it originated from that detector. |
| Some eligible evidence is returned below the budget | Show the returned evidence and actual count. Allow the reviewer to inspect what remains. |
| A valid run returns zero entries | Show the anchor, searched period, source condition and an empty timeline with a clear result message. Treat the state as limited observed evidence. |
| An expected archive or record locator is unreadable | Identify the failed input or source reference. Mark the affected result incomplete or failed and exclude it from formal scoring until repaired. Preserve any unaffected valid output separately. |
| Timestamps tie or entity attribution is uncertain | Show the recorded time with deterministic ordering for ties and label unresolved entity fields as unknown. Timeline entries represent observations supported by records. |

## Nonfunctional requirements and scope limits

- **Local and reproducible.** The prototype can be run locally from documented inputs. Capture dataset/version fingerprints, case parameters, method and model/configuration identifiers, run condition, and any seeds used. The same prepared artifacts and settings should reproduce selected evidence and order, or explain any documented nondeterminism.
- **Evidence integrity.** Read the archived sources as input. Render excerpts as inert data and retain source locators. A displayed statement about an event must be supported by the cited record. Chronology expresses observed order and leaves causal or completeness claims for separate evidence.
- **Evaluation integrity.** Hold out whole scenarios. Keep comparison inputs aligned. Report visibility separately from retrieval of surviving documented evidence. Report false selections only where the reference is adjudicated and retain unknowns. Cite dataset and artifact terms when sharing evaluation materials.
- **Usability.** Anchor, time window, detector condition, result count and evidence links are visible in the local review workflow. Record representative replay timings on the eventual evaluation hardware. Numeric runtime targets are open.
- **Core boundary.** One archived investigation at a time on AIT-ADS v1. Live ingestion, automated response, queue triage, autonomous investigation, inferred missing events, enterprise infrastructure and cross-dataset generalization are outside the core deliverable. B remains a possible follow-on after C.

## Product acceptance criteria

| ID | Acceptance check | Requirements |
|---|---|---|
| AC-01 | Use a documented replay case and one resolvable anchor. Invalid case, time or anchor inputs return a clear error. | FR-01 |
| AC-02 | Run both ranking methods and verify each result observes the same budget, excludes the anchor from the selected evidence, and produces a timestamp-ordered timeline while retaining the original ranking. | FR-02, FR-05 |
| AC-03 | Resolve every displayed evidence link in the acceptance cases to the exact archived source record. Check that recorded time, detector and visible evidence claims agree with it. | FR-03, FR-06 |
| AC-04 | Repeat a case with one detector withheld. Verify that withheld records enter neither the available candidate set nor test-time context. Keep the same anchor, within-case parameters and budget for the four method/condition combinations. The supplied anchor is the documented exception. | FR-04, FR-05, FR-07 |
| AC-05 | Demonstrate both a sparse or empty valid run and a missing-input failure. Check distinct statuses, actual evidence counts, and preserved anchor context. | FR-01, FR-06 |
| AC-06 | Use the saved result and recorded configuration to reproduce one paired comparison. Confirm that the resulting evaluation records its denominators and distinguishes visible reference evidence from reference evidence retrieved. Retain unrelated and unknown judgments under the rubric. | FR-05, FR-07 |

Product acceptance depends on a working, inspectable comparison. Whether the learned method improves recovery is a research outcome.

The executed acceptance crosswalk binds AC-01–AC-06 to the pinned defense demo, synthetic edge cases and the frozen assessment. It records source-byte verification, the withheld-anchor check, reference-store isolation and export reproduction. [Acceptance evidence](../experiments/2026-12-04-m8-reproduction/README.md#product-acceptance-crosswalk)

## Design and evaluation handoff

- **Architecture.** The [HLD](HLD.md) records the approved application, shared local replay and portable CPU fitting. The [LLD](LLD.md) records the approved replay, inspection and export contracts.
- **Protocol and delivery.** Step 6 approves grouped slots with inspectable members, fixed case windows, bounded judgments and reserve, scenario holdout and detector-specific comparisons. These specifications support FR-02–FR-07 and AC-02–AC-06. The approved Step 7 plan maps them to milestone acceptance and a working prototype. Product acceptance tests begin after the environment and identity contracts in M0. [Evaluation gates](EVALUATION.md#10-approval-and-acceptance-gates) · [Implementation plan](IMPLEMENTATION.md)
