# M3 pre-fit review and fit readiness

2026-12-04 · M3 passed the pre-fit gate after the approved reserve. The ready manifest identifies 16 cases, the reference database, reviewed labels and eight outer folds. Case data, raw packets, individual judgments and fit examples stay local. [Completion summary](completion-summary.json) · [Verification transcript](completion-verification.txt) · [Evaluation rubric](../../docs/EVALUATION.md#review-packets-and-freeze-order)

## Observed preparation

- All 16 proposed anchor IDs and per-case group and record reference counts matched the earlier preflight, including detector and supported-phase counts. No stratum was missing. The deterministic draft operation used the digested M1 stores and ran in 189.92 s. There were 8,196 eligible case–group distractor pairs before the prescribed bounded draw.
- The pre-fit draw made 295 blinded packets. It included the 16 anchors, 23 positive-audit records and 256 distractor groups. Each group packet contains every distinct payload within the two-payload cap. The packet file contains archival text. The private index preserves selection and payload alias details. Neither file enters Git.
- The label-blind audit indexed 2,655,821 records in 55.25 s. There were zero exact canonical payload hashes spanning more than one scenario under the detector-specific policy. Related variants may still share signatures and near-repeated activity.
- Eight nested outer folds and 128 policy/partition readiness checks were generated. The command reported `missing_pre_fit_review_and_repeat` and exited 1. No verified class floor was claimed. The approved reserve remains conditional on the completed base review and a failing fit floor.

## Initial review and verification

- The imported submission from `Codex AI (initial adjudication)` records a review time of `2026-12-04T01:53:07+05:30` and covers 373 record presentations across 295 packets. The first pass recorded 83 relevant presentations (16 anchors, 23 audited positives and 44 distractor packet members), 32 unrelated and 258 unknown. The 373 presentations include records that can appear in more than one case.
- The review cross-checked the pinned author event and phase labels and archived locators. Supplemental positive attribution used exact timestamp and network endpoint matches for mirrored alerts and case-linked HTTP or script activity. Unrelated judgments used affirmative routine-update, package-fetch or separate DNS incident evidence. Ambiguous encrypted traffic, account transitions and unattributed service activity stayed unknown. The catalogued reasons and packet digests are in the [first-pass summary](first-pass-summary.json).
- A diagnostic applying the candidate support count to only the initial judgments found six-scenario minima of 11 grouped negatives and 12 record-level negatives against a floor of 16. Seven of 28 candidate scenario sets fell below 16 with grouped units and six of 28 with record units. This is provisional. Repeat disagreements and alias checks must be resolved under the rubric before using the readiness report to trigger the reserve.
- The import and blind repeat preparation both exited 0. The repeat contains 52 packets with new identifiers and no first-pass decisions. The full suite passed 53 tests in 75.52 s, including the tests against the real M1 snapshot. [Verification commands and results](first-pass-verification.txt)

## Verify the base review

The repeat was submitted under [D022](../../docs/DECISIONS.md#d022--m3-same-reviewer-interval-waiver--accepted-2026-12-04). The repeat review used only the repeat packets and local source evidence for its per-record decisions. It took place in the same AI session, which had earlier context about the review. Keep the timing and reviewer identity in the methods record. Without the waiver the same reviewer would have been eligible at `2026-12-06T01:53:07+05:30`.

The local `m3-repeat` directory contains the packets and completed submission. Use a fresh destination for each reproduction of an import. Check that the output reports `mode` `intra_review`, `decision` `D022`, 52 packets and 66 agreements across 68 record judgments. The two disagreements are unknown in the reconciled layer.

```sh
uv run --locked python -m ai_soc review import --packet-dir artifacts/research/m3-repeat \
  --submission artifacts/research/m3-repeat/submission.json \
  --initial-judgments artifacts/research/m3-initial/judgments.json --interval-waiver D022 \
  --run-dir artifacts/research/m3-repeat-import
uv run --locked python -m ai_soc folds check --draft-dir artifacts/research/m3-pre-fit \
  --duplicate-dir artifacts/research/m3-duplicates --run-dir artifacts/research/m3-reviewed-readiness \
  --initial artifacts/research/m3-review artifacts/research/m3-initial/judgments.json \
            artifacts/research/m3-repeat artifacts/research/m3-repeat-import/judgments.json
```

## Verify the reserve and final gate

The reviewed base passed 49 of 64 grouped and 52 of 64 record-level checks. Minimum negative counts of 11 and 12 fell below 16 and triggered `reserve_available`. The reserve had eight additional groups per scenario. It yielded 64 groups and 74 unrelated record judgments. The evidence mix was 58 Wazuh antivirus-update groups, three Suricata Ubuntu-package groups and three Suricata groups from the separately attributed DNS incident. This evidence-enriched draw limits the variety of supervised negatives. The 13-packet repeat saw only antivirus-update records and matched all 15 judgments. Both repeats were by the same AI reviewer under D022, with elapsed times of 14 minutes 13 seconds and 19 seconds. Agreement can reflect recall and the reserve's single-category repeat. It measures neither human review agreement nor general label accuracy.

The completed local submissions live next to their packet files. To rebuild the reserve use `review prepare --stage pre-fit-reserve` with the draft, base packet directory and `--base-check` pointing to the reviewed base `readiness.json`. Then use `review prepare --stage pre-fit-reserve-repeat --packet-dir` with the reserve directory. To reimport existing submissions use fresh import destinations. The reserve repeat uses `--initial-judgments` for the reserve's initial import and `--interval-waiver D022`. Run the final gate from the repository root with the validated imports.

```sh
uv run --locked python -m ai_soc folds check --draft-dir artifacts/research/m3-pre-fit \
  --duplicate-dir artifacts/research/m3-duplicates --run-dir artifacts/research/m3-final-readiness \
  --initial artifacts/research/m3-review artifacts/research/m3-initial/judgments.json \
            artifacts/research/m3-repeat artifacts/research/m3-repeat-import/judgments.json \
  --reserve artifacts/research/m3-reserve artifacts/research/m3-reserve-import/judgments.json \
            artifacts/research/m3-reserve-repeat artifacts/research/m3-reserve-repeat-import/judgments.json
```

In `readiness.json` verify `status` is `ready`, `blockers` is empty, and all 128 checks pass under both policies. Match its case, protocol, review and fit-example digests against `completion-summary.json`. Use an unused `--run-dir` to verify a replay of the gate while preserving the original artifacts. The rerun reproduced both the ready report and fit inventory byte-for-byte. Each validation partition retained a strict reference. Removing held-out labels left the relevant fit support checks identical for all eight outer folds. This check covers the M3 readiness inputs. M5 verifies numeric training bundles and the trainer.

| Review policy | Checks passed | Minimum distinct positives | Minimum distinct negatives | Minimum fit scenarios with both classes |
|---|---:|---:|---:|---:|
| Grouped | 64 / 64 | 751 | 59 | 6 |
| Record | 64 / 64 | 970 | 67 | 6 |

## Rebuild preparation

Use unused local output directories when repeating preparation. The inputs are the checked M1 snapshot and the pinned raw archive in the M1 runbook.

```sh
uv run --locked python -m ai_soc cases prepare --run-dir artifacts/research/m3-pre-fit
uv run --locked python -m ai_soc cases audit-duplicates --input-dir /private/tmp/ai-soc-feasibility.JIGvTJ \
  --run-dir artifacts/research/m3-duplicates
uv run --locked python -m ai_soc review prepare --stage pre-fit --draft-dir artifacts/research/m3-pre-fit \
  --run-dir artifacts/research/m3-review
uv run --locked python -m ai_soc folds check --draft-dir artifacts/research/m3-pre-fit \
  --duplicate-dir artifacts/research/m3-duplicates --run-dir artifacts/research/m3-readiness
```
