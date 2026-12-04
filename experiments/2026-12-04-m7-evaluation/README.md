# M7 held-out evaluation

Run from the repository root with the M1 snapshot, frozen M3 case catalog and M5 registered scorers. The prediction commands read observations, case presets and fitted artifacts. The score command opens the frozen references only after the prediction-verification receipt exists.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
m7=artifacts/research/m7-reproduction
models=artifacts/research/m5-verified
mkdir -p "$m7"
uv run --locked python -m ai_soc evaluate plan --models-dir "$models" --output "$m7/plan.json"
uv run --locked python -m ai_soc evaluate predict --plan "$m7/plan.json" \
  --models-dir "$models" --run-dir "$m7/locked"
uv run --locked python -m ai_soc evaluate predict --plan "$m7/plan.json" \
  --models-dir "$models" --run-dir "$m7/repeat"
uv run --locked python -m ai_soc evaluate verify-predictions --run-dir "$m7/locked" --compare "$m7/repeat"
uv run --locked python -m ai_soc evaluate verify-predictions --run-dir "$m7/repeat" --compare "$m7/locked"
uv run --locked python -m ai_soc evaluate score --run-dir "$m7/locked" --output "$m7/assessment.json"
uv run --locked python -m ai_soc evaluate score --run-dir "$m7/repeat" --output "$m7/assessment-repeat.json"
cmp "$m7/assessment.json" "$m7/assessment-repeat.json"
uv run --locked python experiments/2026-12-04-m7-evaluation/timing.py \
  --run-dir "$m7/locked" --models-dir "$models" --assessment "$m7/assessment.json" --output "$m7/timing"
```

The on-disk prediction manifest checks every expected run file and binds its scorer, candidate membership and selected units. The reproducibility digest excludes generated run IDs and elapsed time. The verifier checks all anchor, representative and secondary-member locators against the published observation snapshot. The offline score checks complete selected-group memberships and visible reference units against the replay stream, then writes per-case metrics and paired scenario summaries for all approved budgets. Confirm the reference and review digests against the M3 runbook before preparing the output review.

## Blinded output review

The E6 pool derives from the locked primary top-20 runs. The preparation command below uses both completed M3 reviews to carry forward case-specific judgments.

```sh
m3=artifacts/research
uv run --locked python -m ai_soc review prepare --stage output-only \
  --draft-dir "$m3/m3-pre-fit" --predictions "$m7/locked" --assessment "$m7/assessment.json" \
  --prior-review "$m3/m3-review" "$m3/m3-initial/judgments.json" \
    "$m3/m3-repeat" "$m3/m3-repeat-import/judgments.json" \
  --prior-review "$m3/m3-reserve" "$m3/m3-reserve-import/judgments.json" \
    "$m3/m3-reserve-repeat" "$m3/m3-reserve-repeat-import/judgments.json" \
  --run-dir "$m7/e6"
uv run --locked python -m ai_soc review prepare --stage output-only-repeat \
  --packet-dir "$m7/e6/review" --run-dir "$m7/e6-repeat"
```

Each reviewer receives their own `packets.json`, the rubric and a fresh copy of `review-template.json`. Preserve the reviewer identity and actual review time. The standard procedure uses an independent repeat reviewer or at least 48 hours for repetition by the same reviewer. D024 authorizes the immediate same-reviewer E6 run below. Keep the private pool and mapping outside reviewer copies and Git.

```sh
uv run --locked python -m ai_soc review import --packet-dir "$m7/e6/review" \
  --submission "$m7/initial-submission.json" --run-dir "$m7/e6-initial-import"
uv run --locked python -m ai_soc review import --packet-dir "$m7/e6-repeat" \
  --submission "$m7/repeat-submission.json" --initial-judgments "$m7/e6-initial-import/judgments.json" \
  --interval-waiver D024 --run-dir "$m7/e6-repeat-import"
uv run --locked python -m ai_soc evaluate score-output \
  --assessment "$m7/assessment.json" --packet-root "$m7/e6" \
  --initial-dir "$m7/e6/review" --initial "$m7/e6-initial-import/judgments.json" \
  --repeat-dir "$m7/e6-repeat" --repeat "$m7/e6-repeat-import/judgments.json" \
  --output "$m7/output-assessment.json"
```

## Observed prediction and assessment checkpoint

Two one-thread prediction runs produced 448 cells each in about 230.2 s and 228.7 s. Their stable roots matched. Both verifications checked 1,108,711 citation occurrences with zero integrity failures or chronology inversions. There were 13,496 adjacent timestamp ties. The run used the locally registered M5 artifacts on the M1 snapshot. The runbase was M6 commit `35b717a` with the M7 implementation in the worktree. The full suite passed 63 tests in 97.00 s after fixing an import path caught by the synthetic CLI coverage.

### Primary grouped benchmark at 20 slots

Each row includes 16 cases across eight scenarios. Recall and visibility are scenario-macro percentages. Lift and change in lift are percentage points. Rounding is for display.

| Condition | Visibility | Host and time recall | Learned recall | Lift | Change in lift |
|---|---:|---:|---:|---:|---:|
| All archived | 100.00% | 4.41% | 5.04% | +0.63 | 0.00 |
| AMiner withheld | 70.21% | 4.84% | 5.05% | +0.20 | −0.43 |
| Suricata withheld | 95.99% | 3.86% | 4.76% | +0.89 | +0.26 |
| Wazuh withheld | 33.80% | 5.05% | 5.82% | +0.77 | +0.13 |
| Withheld conditions, equal weight | 66.67% | 4.59% | 5.21% | +0.62 | −0.01 |

The equal-weight withheld lift was positive in two scenarios and negative in six. These are descriptive estimates from related AIT-ADS scenarios and a partial documented reference. The local assessment retains case metrics, all four budgets, three mask-specific results, the record and feature sensitivities, controls, phase timelines and leave-one-scenario-out summaries.

The observation-only overlap audit found that 71 of 75 detector–signature keys appeared in multiple scenarios, covering 2,655,716 of 2,655,821 records. Including reporting host and IP left 65 shared keys among 1,355, covering 122,727 records. To rerun the audit, invoke `uv run --locked python experiments/2026-12-04-m7-evaluation/overlap.py`.

### E6 review checkpoint

The 128 primary top-20 cells contributed 846 distinct case-unit pairs. Of those, 407 were documented positives, 25 had resolved prior judgments and 414 were still unknown. The blinded draw produced 138 packets with 221 payloads. The repeat draw contains 28 packets with 42 payloads. The remaining 276 unknown pairs were outside the draw. The Codex first pass and D024 repeat are imported. The E6 scoring command materializes bounds for all 128 cells.

The two independently verified prediction directories produced byte-identical assessment JSON. The local hashes, primary scenario summaries, reproducibility counts and blinded-draw inventory are in the [aggregate checkpoint](checkpoint-summary.json).

### Coupling audit and replay timing

In the two grouped top-20 Suricata-withheld outputs per case, 294 case-distinct Wazuh representatives were inspected. Of these, 131 came from the Suricata fast log and each linked uniquely to an archived Suricata EVE record. The match used the emitted microsecond clock, rule tuple, transport and endpoint pair, with an EVE search within 30 seconds of the observed Wazuh time. This confirms surviving evidence from the same underlying Suricata alerts for this sample. To reproduce, add `--predictions "$m7/locked"` to the overlap command.

Timing covered the first eligible case, `fox-early`, and the densest case, `harrison-later`. Across the 16 method/condition cells, fresh-process wall time ranged from 5.07 to 11.96 s. The medians of five warmed repeats ranged from 0.19 to 3.88 s. Every timed selection matched the frozen top-20 prefix. Filesystem caches were uncontrolled, and local assessment and audit work overlapped part of the timing session. Per-cell timings are in the aggregate checkpoint.

### Codex initial review

The approved first pass reviewed 221 payloads in 138 blinded packets. Codex linked 22 Wazuh fast-log payloads to unique EVE records in the documented reference for their cases. Twelve payloads had affirmative source evidence of the separately attributed Harrison DNS incident. The other 187 remained unknown when the source evidence could not establish attribution. The decisions used the rules and actual source evidence in `first_pass.py`. The imported timestamp was 2026-12-04 08:04 IST. These are first-pass payload counts. The reconciled group counts and repeat agreement are recorded below.

The actual first-pass invocation wrote a new local submission before the standard import described above. A reproduction should use an unused destination. Its reviewer timestamp will reflect the reproduction.

```sh
uv run --locked python experiments/2026-12-04-m7-evaluation/first_pass.py \
  --packet-dir "$m7/e6/review" --output "$m7/initial-submission.json"
```

The blinded repeat packet set and blank template are under `artifacts/research/m7/e6-repeat/`. The repeat submission used the fresh packet IDs and verified evidence in that set. Keep the first-pass judgments and the private output-pool index separate.

### E6 reconciliation

Under D024, Codex repeated the review of 28 blinded packets 253.74 seconds after the initial submission. It used the repeat packets and source corroboration to make 42 decisions before the importer compared them to the initial judgments. The labels agreed on 42 of 42 payloads, with 5 relevant, 5 unrelated and 32 unknown in both passes. The same reviewer, short interval, shared conversation and shared evidence tools limit the agreement interpretation.

Across 128 primary cells, the reconciled output counts were 1,611 relevant, 26 unrelated and 923 unknown among 2,560 returned slots. Overlapping cells can contain the same case-unit. There were 13 distinct unrelated case-units in one scenario, below the thresholds of 16 and four. Report counts, reviewed coverage and precision bounds. A second E6 scoring run produced byte-identical output, and the retained E1–E5 assessment remained byte-identical to its reproduction. [Aggregate checkpoint](checkpoint-summary.json)
