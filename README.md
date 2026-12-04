# AI-augmented SOC

This semester research project studies incident evidence reconstruction under incomplete telemetry. Given an analyst-selected AIT-ADS v1 alert, the planned prototype will compare learned evidence ranking with a host-and-time baseline at a fixed review budget. It will replay each case with all archived detector outputs and with one detector withheld.

## Project status

Step 8 is underway under approved decision D021. The real-case baseline is available through the CLI and local investigation browser. M3 passed pre-fit readiness for both review policies. M5 verified the portable ranker across eight outer folds. The next milestone connects the imported ranker to the browser and CLI comparison. [M5 verification](experiments/2026-12-04-m5-portable-ranker/README.md) · [Roadmap](docs/ROADMAP.md) · [Decisions](docs/DECISIONS.md) · [Worklog](docs/WORKLOG.md)

## Verify the current milestone

With CPython 3.12 and `uv` 0.13.12 available, run these commands from the repository root.

```sh
uv sync --locked
uv run --locked python -m ai_soc --help
uv run --locked pytest -q -m 'not ait'
```

For commands to build the snapshot or verify the existing stores against the original ZIP, see the M1 runbook. The M0 runbook includes base, training and reporting dependency checks and the Linux wheel check. [M1 snapshot verification](experiments/2026-12-04-m1-ait-snapshot/README.md) · [M0 environment verification](experiments/2026-12-04-m0-environment-contracts/README.md)

```sh
uv run --locked python -m ai_soc replay --case fox-later --method host_time --condition all_archived
```

The M2 runbook covers the paired AMiner withholding replay, expected counts and source checks. [M2 baseline replay](experiments/2026-12-04-m2-baseline/README.md)

```sh
uv run --locked python -m ai_soc serve --bind 127.0.0.1 --port 5000
```

Open [the local investigation view](http://127.0.0.1:5000/) to run the baseline and inspect the original source records. [M4 baseline browser](experiments/2026-12-04-m4-browser/README.md)

## Research and reproduction

- [Literature review](docs/LITERATURE_REVIEW.md) and [source register](sources/README.md)
- [Product requirements](docs/PRD.md), [high-level design](docs/HLD.md), and [low-level design](docs/LLD.md)
- [Evaluation methodology](docs/EVALUATION.md) with the experiment matrix, metrics, and acceptance gates
- [Implementation plan](docs/IMPLEMENTATION.md) and [raw-anchor and negative-label preflight](experiments/2026-12-04-implementation-preflight/README.md)
- [Dataset feasibility audit](experiments/2026-12-03-dataset-feasibility/README.md) with reproduction commands, archive checksums, and observed counts

The repository tracks the audit script and its aggregate results. Obtain the dataset inputs from the releases listed in the audit instructions.
