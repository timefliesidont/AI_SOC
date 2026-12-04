# M6 paired investigation verification

2026-12-04 · The browser adapter and CLI use the same comparison runner. The recorded AIT-ADS smoke case is `fox-later` with AMiner withheld. Both learned cells use the registered grouped-context scorer from `holdout-fox`. This engineering verification uses the observation snapshot and the archived source bytes. The formal assessor and held-out judgments remain sealed.

## Reproduce

Use an M5 model directory with verified outer scorers, a verified M1 snapshot, and the original pinned raw archive. Run from the repository root.

```sh
export AI_SOC_AIT_INPUT_DIR=/private/tmp/ai-soc-feasibility.JIGvTJ
export AI_SOC_AIT_SNAPSHOT_DIR=data/snapshots/ait-ads-v1
uv run --locked --group train pytest -q
uv run --locked python experiments/2026-12-04-m6-comparison/verify.py \
  --archive "$AI_SOC_AIT_INPUT_DIR/ait_ads.zip" \
  --models-dir artifacts/research/m5-verified --run-dir artifacts/research/m6-reproduction
uv run --locked python -m ai_soc serve --bind 127.0.0.1 --port 5179 \
  --models-dir artifacts/research/m5-verified --run-dir artifacts/replays-m6-browser
```

Open the loopback page, select **AMiner withheld** and pick **Compare methods**. The comparison table links to the four timelines. Open a selected entry with multiple members and inspect a member. **Export comparison** downloads the case, conditions, ranks, locators and run statuses. The standalone `compare` command accepts the exported case, detector and scorer IDs.

```sh
uv run --locked python -m ai_soc compare --case fox-later --withhold aminer \
  --scorer da4a2888a1522b46b6eba71cb44d93c27177ae2ed68dc28e4d6f7cd7982937ad \
  --models-dir artifacts/research/m5-verified --run-dir artifacts/research/m6-cli
```

## Observed results

| Method | Condition | Eligible units | Selected slots | Citations including anchor |
|---|---|---:|---:|---:|
| Host and time | All archived | 4,286 | 20 | 1,725 |
| Learned context | All archived | 4,286 | 20 | 100 |
| Host and time | AMiner withheld | 3,445 | 20 | 2,449 |
| Learned context | AMiner withheld | 3,445 | 20 | 1,728 |

The HTTP adapter export and two actual CLI processes matched stable run fingerprints, ranks, chronology, membership digests, scorer identity, and locators. Across the four cells, 6,002 citation occurrences corresponded to 2,556 distinct source records. Every distinct citation resolved to the exact raw archive bytes. Twelve source endpoint checks covered the anchor, representative and a secondary member for each cell. All 60 tests passed in 70.00 s, including synthetic checks for zero available evidence with a preserved anchor, a missing scorer with retained baseline siblings, and reference-denominator arithmetic. [Aggregate results](summary.json)

The first shell server startup was denied permission to bind loopback and succeeded with approved execution. A direct HTTP POST to the native comparison form followed its redirect, returned 200 and rendered the four 20-slot cells with the expected AMiner column and export link. The desktop browser bridge timed out on the same live comparison even after a fresh connection. The native Brave attempt returned an expired continuation. An isolated headless Chromium profile then verified the native form, the learned AMiner-withheld timeline, navigation to a different group member, and the downloaded four-run comparison. The downloaded fingerprint matched the HTTP and CLI runs. The 1440 × 900 and 390 × 844 viewports had no horizontal overflow.

With the server running, the browser check can be repeated using Node 24 and a local Chromium executable. The test launches a separate temporary profile.

```sh
node experiments/2026-12-04-m6-comparison/browser.mjs \
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
```
