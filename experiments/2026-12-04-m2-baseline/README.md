# M2 shared baseline replay

2026-12-04 · First end-to-end host-and-time replay on the preflight case `fox-later`. The case uses 20 grouped review slots and the fixed half-open ±60-minute window around the AMiner anchor. Both runs use the verified M1 snapshot. The smoke catalog and results are engineering verification inputs for the CLI and later local browser. [Replay catalog](../../configs/baseline_smoke_v1.json) · [M1 provenance](../2026-12-04-m1-ait-snapshot/README.md)

## Reproduce

```sh
uv run --locked python -m ai_soc replay --case fox-later --method host_time \
  --condition all_archived --config configs/baseline_smoke_v1.json \
  --snapshot-dir data/snapshots/ait-ads-v1 --run-dir artifacts/m2-baseline
uv run --locked python -m ai_soc replay --case fox-later --method host_time \
  --condition withhold_detector --detector aminer --config configs/baseline_smoke_v1.json \
  --snapshot-dir data/snapshots/ait-ads-v1 --run-dir artifacts/m2-baseline
AI_SOC_AIT_INPUT_DIR=/private/tmp/ai-soc-feasibility.JIGvTJ \
AI_SOC_AIT_SNAPSHOT_DIR=data/snapshots/ait-ads-v1 uv run --locked pytest -q -s
```

The CLI prints the JSON and saves a versioned copy to the run directory. `ranked` contains the original ranking. The `timeline` array refers to its one-based ranks in chronological order. Each selected unit stores its representative and all selected member locators. `status` distinguishes successful and failed runs. `evidence_status` distinguishes filled, underfilled and empty successful replays. A missing snapshot returns status 1 and saves a failed run. Raw alert payloads, case-specific ranked outputs and run files stay in ignored local storage.

## Observed smoke results

| Condition | Eligible grouped units | Eligible records represented | Selected slots | Members cited | Anchor supplied from withheld detector |
|---|---:|---:|---:|---:|---|
| All archived | 4,286 | 421,723 | 20 | 1,724 | No |
| AMiner withheld | 3,445 | 412,319 | 20 | 2,448 | Yes |

Both runs used the same anchor, window and budget. The engine measured 3.65 s with all archived rows and 3.61 s with AMiner withheld, after snapshot initialization, on the same Mac as M1. These are single execution timings. The separate held-out timing protocol follows later. Group member counts show that an equal slot budget can expose very different numbers of raw records. The smoke run supplies eligibility and source integrity evidence for the report. Retrieval quality still needs frozen references.

The synthetic tests check shared membership between host-and-time and temporal ranking, record and group policies, host fallback and confirmed IP mismatch, stable ties, both time bounds, the masked-source anchor exception, locator membership, and empty versus failed runs. The real acceptance test repeats the full-source run and checks stable ranks, chronology and fingerprints. It resolves all 4,172 selected citations across the pair. All 44 tests passed in 47.65 s. [Replay engine](../../src/ai_soc/replay.py) · [Ranking](../../src/ai_soc/ranking.py) · [Real acceptance test](../../tests/acceptance/test_baseline_replay.py) · [Run summaries](summary.json) · [Console output](verification.txt)
