# M1 pinned AIT data and source resolution

2026-12-04 · Step 8 engineering verification. This record covers archived evidence ingestion and citation integrity. The synthetic tests create a four-row archive. The real checks use the three pinned AIT-ADS v1 inputs and compare against the previously saved preflight locators. [Milestone plan](../../docs/IMPLEMENTATION.md#4-milestones-dependencies-and-acceptance) · [Data provenance and reuse terms](../2026-12-03-dataset-feasibility/README.md#inputs-and-reproduction)

The workspace base was M0 commit `51b4016` with M1 changes in the worktree. The build ran on macOS 15.1.1 ARM64 with CPython 3.12.4, SQLite 3.45.3 and uv 0.13.12 from the M0 lock. Archive input bytes, reference stores and raw evidence are local. [Environment verification](../2026-12-04-m0-environment-contracts/README.md)

## Implementation

`data verify` checks the three SHA-256 hashes, exact ZIP member inventories, phase CSV format, and expected phase counts. `data build` streams each scenario's normalized CSV against its raw Wazuh/Suricata member followed by its AMiner member. It checks the description, reporting IP and detector for every positional pair, and reconcilable raw timestamps for Suricata and AMiner. The importer preserves original JSONL bytes and line numbers. Wazuh normalized seconds are retained from the pinned export and raw timestamps remain available for inspection. [Input manifest](../../configs/ait_ads_v1.json) · [Importer](../../src/ai_soc/ait_import.py) · [Author export, Wazuh and AMiner loops](https://github.com/ait-aecid/alert-data-set/blob/main/analyze.py#L1300-L1553)

SQLite stores indexed observation rows and records with original bytes in `evidence.sqlite`. Source labels and published phase windows live in `references.sqlite`. The databases close after commit and `quick_check`. File sizes and hashes go in `manifest.json`. The completed private directory publishes with a rename on the same filesystem. Failed builds can retain a private sibling staging directory with a diagnostic. Rerunning the original command creates new staging and a completed destination is protected from overwrite. [Snapshot manifest schema](../../schemas/v1/snapshot-manifest.schema.json) · [Evidence repository](../../src/ai_soc/evidence.py)

`EvidenceRepository` validates the evidence identity, size and hash at initialization, opens the evidence file read-only and checks cited bytes again on lookup. Its window query places scenario, integer bounds, and visible detectors in SQL. Labels and phase windows enter research tooling after this boundary.

## Reproduce and inspect

Run from the repository root with the M0 environment. Set `AI_SOC_AIT_INPUT_DIR` to the prepared directory containing `ait_ads.zip`, `alerts_csv.zip` and `labels.csv`. The actual run used `/private/tmp/ai-soc-feasibility.JIGvTJ`. The snapshot destination must be absent for a new build. Use an unused sibling to reproduce an existing snapshot.

```sh
export AI_SOC_AIT_INPUT_DIR=/private/tmp/ai-soc-feasibility.JIGvTJ
export AI_SOC_AIT_SNAPSHOT_DIR=data/snapshots/ait-ads-v1
uv run --locked python -m ai_soc data verify \
  --input-dir "$AI_SOC_AIT_INPUT_DIR" --manifest configs/ait_ads_v1.json
/usr/bin/time -p uv run --locked python -m ai_soc data build \
  --input-dir "$AI_SOC_AIT_INPUT_DIR" --manifest configs/ait_ads_v1.json \
  --snapshot-dir "$AI_SOC_AIT_SNAPSHOT_DIR"
uv run --locked pytest -q -m 'not ait'
uv run --locked pytest -q -s -m ait
```

The replay and fitting milestones have their own resource measurements. Use the existing local snapshot to run only the two pytest commands during M1 review.

For a manual citation check, open one observation through the repository and print only its provenance. The real acceptance test compares the full byte strings with the original ZIP member lines independently.

```sh
uv run --locked python - <<'PY'
import json
import os
from pathlib import Path

from ai_soc.evidence import EvidenceRepository

preflight = json.loads(Path('experiments/2026-12-04-implementation-preflight/summary.json').read_bytes())
record_id = preflight['cases']['fox-early']['anchor']['record_id']
repo = EvidenceRepository(Path(os.environ['AI_SOC_AIT_SNAPSHOT_DIR']))
record = repo.read_raw(record_id)
print(repo.get_anchor(record_id).event_time_s)
print(record.locator.member, record.locator.line, record.locator.raw_line_sha256)
PY
```

## Observed results

| Check | Actual result |
|---|---|
| Verified inputs and joins | All three pinned hashes matched. The importer checked 2,655,821 positional pairs in eight normalized members and 16 raw members. Suricata and AMiner raw seconds matched on 362,193 rows. |
| Independent SQLite counts | 2,293,628 Wazuh, 306,635 Suricata and 55,558 AMiner observations. The same total appeared in the raw and offline label tables. The offline store held 79 published phase windows. Both approved endpoint addresses were present in all Suricata rows. The other detectors had null endpoint fields by policy. |
| Real source resolution | All 16 preflight anchors matched the original archived byte strings, saved line digests, detector and raw timestamp evidence. The manual `fox-early` query returned second `1642508247` and `fox_wazuh.json` line `35644`. |
| Tests | 35 synthetic and contract tests passed, with the two real tests deselected. The separate real acceptance run passed both tests in 33.42 seconds. A deliberately interrupted fixture build retained diagnostics without publishing a destination, and the identical retry published successfully. A missing input returned exit status 1 and named the absent archive. |
| Published stores | `evidence.sqlite` was 5,395,677,184 bytes and `references.sqlite` was 453,005,312 bytes, totaling 5.45 GiB. Both stores passed staging `quick_check`. The repository and acceptance checks reproduced their file hashes. |
| Build timing | The extended macOS timer recorded `1219.83 s` wall time, `77.28 s` user CPU and `326.71 s` system CPU. Its extended statistics query was denied by the sandbox, so the wrapper exited 1 and peak RSS is unavailable. The build had published both files and its CLI manifest matched the published manifest. Repeating the two timer variants on `/usr/bin/true` reproduced the extended wrapper's exit 1 and the wall timer's exit 0. |

The configured scratch inputs stayed local and the publish destination is ignored by Git. Wazuh timestamps use the accepted normalized export because its author derives time from several raw formats. Raw byte resolution is available for every imported record, with all 16 selected preflight anchors checked in this run. [Published manifest copy](snapshot-manifest.json) · [Verification transcript](verification.txt)
