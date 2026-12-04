# AI-augmented SOC

This semester research project studies incident evidence reconstruction under incomplete telemetry. Given an analyst-selected AIT-ADS v1 alert, the local prototype compares learned evidence ranking with a host-and-time baseline at a fixed review budget. It replays each case with all archived detector outputs and with one detector withheld.

## Project status

The browser and CLI reproduce the paired investigation on a pinned archive with an imported numeric scorer. The held-out evaluation covers 448 ranked cells, both review-unit policies and the frozen E6 review. Report-ready tables, figures and clean reproduction commands are in the M8 record. [M7 evaluation](experiments/2026-12-04-m7-evaluation/README.md) · [M8 report evidence](experiments/2026-12-04-m8-reproduction/README.md) · [Roadmap](docs/ROADMAP.md) · [Decisions](docs/DECISIONS.md) · [Worklog](docs/WORKLOG.md)

## Run the local prototype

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
uv run --locked python -m ai_soc serve --bind 127.0.0.1 --port 5000 \
  --models-dir artifacts/research/m5-verified
```

Open [the local investigation view](http://127.0.0.1:5000/) to compare the two rankers and inspect cited source records. Prepare the local model registry with the M5 runbook before using the learned scorer. [M5 training](experiments/2026-12-04-m5-portable-ranker/README.md) · [M6 defense demo](experiments/2026-12-04-m6-comparison/README.md)

## Research and reproduction

- [Literature review](docs/LITERATURE_REVIEW.md) and [source register](sources/README.md)
- [Product requirements](docs/PRD.md), [high-level design](docs/HLD.md), and [low-level design](docs/LLD.md)
- [Evaluation methodology](docs/EVALUATION.md) with the experiment matrix, metrics, and acceptance gates
- [Implementation plan](docs/IMPLEMENTATION.md) and [raw-anchor and negative-label preflight](experiments/2026-12-04-implementation-preflight/README.md)
- [Dataset feasibility audit](experiments/2026-12-03-dataset-feasibility/README.md) with reproduction commands, archive checksums, and observed counts

The repository tracks the audit script and its aggregate results. Obtain the dataset inputs from the releases listed in the audit instructions.
