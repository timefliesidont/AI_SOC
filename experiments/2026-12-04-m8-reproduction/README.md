# M8 clean reproduction and academic evidence

## Study and report evidence

The prototype retrieves source-linked incident evidence after an analyst provides an anchor. The benchmark uses 16 cases across eight held-out AIT-ADS v1 scenarios. It compares the host-and-time rule and a fitted logistic ranker across the same candidates and review budgets with all sources or one detector withheld. The published labels define a strict documented reference. E6 supplements that reference with a bounded output review. [AISOC evaluation protocol](../../docs/EVALUATION.md) · [Dataset and source register](../../sources/README.md)

At 20 grouped slots, the learned method averaged **+0.63 percentage points** of documented full-reference recall with all sources and **+0.62 points** across the three single-detector masks. The withheld average was positive in two scenarios and negative in six. With all sources, the signature-only control exceeded the contextual model by **2.00 percentage points**. With 20 raw-record slots, the contextual method trailed the host-and-time rule by about **0.002 percentage points** with all sources and across the equally weighted masks. The sensitivity uses the same numeric budget with a different review unit. [Primary table](primary-at-20.csv) · [Paired scenario values](primary-scenarios.csv) · [M7 results and controls](../2026-12-04-m7-evaluation/README.md)

The report illustration is `fox-early`, the lexicographically first eligible case with two or more visible documented phases under the AMiner mask. The error example is `wardbeck-later` under the same mask. It had the largest decline in learned full-reference recall from its all-archived result, from 18 of 116 documented groups to 13 of 116. The candidate count dropped from 840 to 773 and 73 documented groups remained visible. The report builder applies the prespecified case and detector tie-breaking order. [Illustrative timeline](figures/illustrative-timeline.svg) · [M7 benchmark selection rules](../../docs/EVALUATION.md#9-report-and-presentation-outputs)

The defense demonstration uses the registered `fox-later` case and the imported fold scorer. Open the supplied anchor, switch to the AMiner-withheld comparison, inspect a selected group and a secondary record, then export the four cells. The CLI can reproduce the export fingerprint. [Defense sequence and commands](../2026-12-04-m6-comparison/README.md)

## Figures for the report and presentation

| Figure | Use in the report |
|---|---|
| [Paired recall](figures/paired-recall.svg) | Eight scenario differences per condition and the macro mean at the primary budget |
| [Budget sensitivity](figures/budget-recall.svg) | Both methods at 5, 10, 20 and 50 slots, faceted by policy and mask |
| [Reference visibility](figures/reference-visibility.svg) | The documented share retained in each scenario after withholding |
| [Phase support](figures/phase-support.svg) | Learned grouped recovery, visible misses and unavailable phases with AMiner withheld |
| [Source-linked timeline](figures/illustrative-timeline.svg) | Both methods' chronological selections for the prespecified case. The local CSV maps each rank to its archive member, line and record hash. |

For a defense presentation, lead with the investigation workflow and the same-candidate constraint. Show the paired scenario plot alongside the visibility heatmap. Then show the signature control, record-level sensitivity and the selected error example to explain how the result depends on review units and detector evidence. Report D024 as immediate same-reviewer agreement and show E6 output coverage and bounds. Only 13 distinct unrelated case-units in one scenario were verified, below the comparison requirements. The sample under Suricata withholding included 131 retained Wazuh fast-log representations linked to archived Suricata EVE records. Interpret the masks as removal of archived detector rows. Restrict inference to these related scenarios and this partial reference. [M7 evidence](../2026-12-04-m7-evaluation/README.md) · [Review deviation](../../docs/DECISIONS.md#d024--e6-same-reviewer-interval-waiver--accepted-2026-12-04)

## Reproduce from the committed evaluation

The clean check archives M7 commit `3418b0d` into a fresh directory and installs locked development, training and report dependencies from a local uv cache. It verifies the raw release digests and the snapshot, case, reference and readiness fingerprints. It reuses the pinned snapshots and registered M5 weights from ignored local storage. It builds a fresh 448-cell matrix, verifies stable ranks, citations and chronology, and byte-compares the documented and E6 assessments. [Snapshot setup](../2026-12-04-m1-ait-snapshot/README.md) · [Training setup](../2026-12-04-m5-portable-ranker/README.md)

```sh
export UV_CACHE_DIR=/path/to/prepared-uv-cache
bash experiments/2026-12-04-m8-reproduction/reproduce.sh \
  /path/to/pinned-raw-inputs artifacts/research/m8-clean-reproduction
```

The script accepts `UV_BIN` for the installed uv executable and `AI_SOC_PYTHON` for a local Python 3.12 interpreter. For an environment with an empty cache, first use the locked setup procedure in the [M0 environment record](../2026-12-04-m0-environment-contracts/README.md).

## Build the report artifacts

Run the reporting command with the locked report dependency group. The output directory keeps the report tables, figures and a manifest that binds every file to the verified assessment and source predictions. The case metrics, phase occurrences, policy sensitivities, E6 bounds, timings and two source-locator tables are generated locally. The repository tracks the aggregate primary tables and figures.

```sh
m7=artifacts/research/m7
uv run --locked --group report python -m ai_soc report build \
  --predictions "$m7/locked" --assessment "$m7/assessment.json" \
  --output-assessment "$m7/output-assessment.json" --timing "$m7/timing/timing.json" \
  --output artifacts/research/m8-report-reproduction
```

## Product acceptance crosswalk

| Check | Verified evidence |
|---|---|
| AC-01 | The registered anchor resolves against the pinned manifest. The suite covers invalid cases, time bounds and missing inputs. |
| AC-02 | Both methods reproduce the 20-slot budget in all four defense cells, exclude the anchor and retain ranking and chronological order. |
| AC-03 | The defense verifier checks all 2,556 distinct cited records against original archive bytes and exercises the selected-member inspection endpoint. |
| AC-04 | AMiner withholding leaves the supplied anchor available and excludes withheld candidate records. Preserved case and candidate fingerprints check pairing. |
| AC-05 | The fixture suite distinguishes a valid empty or underfilled replay from an input or scorer failure. The clean demo rechecks the missing-scorer diagnostic. |
| AC-06 | CLI replays reproduce the browser comparison, and the offline assessment retains full and surviving denominators with separate E6 judgments and bounds. |

The shared replay engine consumes observation-only inputs. The browser loads a verified scorer and calls that engine. Reference and review stores remain separate until assessment, which uses the frozen prediction manifest. [PRD acceptance](../../docs/PRD.md#product-acceptance-criteria) · [HLD architecture](../../docs/HLD.md) · [LLD contracts](../../docs/LLD.md)

## Recorded checks

- The clean run used archived revision `3418b0d` and a fresh CPython 3.12.4 environment with the locked packages installed from the local uv cache. It passed all 64 tests and verified the pinned archives, frozen snapshot and reference digests, case catalog and all 128 readiness checks. The final report code also passed all 64 tests in the working tree.
- All 448 replay cells regenerated in 264.38 seconds with matching stable digests. Source and chronology verification passed across 1,108,711 citation occurrences. The clean documented assessment and E6 output matched the M7 files byte-for-byte.
- The defense browser adapter and CLI reproduced the four 20-slot cells using the imported scorer and original evidence snapshot. The verifier resolved 2,556 distinct source records to the original archive bytes. A separate synthetic snapshot directory with the same evidence and a deliberately invalid reference file produced the same comparison fingerprint.
- All 16 report files built byte-for-byte from the clean reproduction and from the M7 source artifacts. The five vector figures were rendered for inspection, and the CSV row counts and report manifest digests were checked. [Clean verification receipt](verification-summary.json) · [Report artifact manifest](report-manifest.json)
