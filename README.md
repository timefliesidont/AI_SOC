# AI-augmented SOC

This semester research project studies incident evidence reconstruction under incomplete telemetry. Given an analyst-selected AIT-ADS v1 alert, the planned prototype will compare learned evidence ranking with a host-and-time baseline at a fixed review budget. It will replay each case with all archived detector outputs and with one detector withheld.

## Project status

Step 8 is underway under approved decision D021. M0 verified the local Python environment and identity contracts. M1, pinned data and source resolution, awaits milestone review. [Roadmap](docs/ROADMAP.md) · [Decisions](docs/DECISIONS.md) · [Worklog](docs/WORKLOG.md)

## Verify the current milestone

With CPython 3.12 and `uv` 0.13.12 available, run these commands from the repository root.

```sh
uv sync --locked
uv run --locked python -m ai_soc --help
uv run --locked pytest -q -m 'not ait'
```

The M0 runbook includes base, training and reporting dependency checks, the Linux wheel check, and expected output. [M0 verification](experiments/2026-12-04-m0-environment-contracts/README.md)

## Research and reproduction

- [Literature review](docs/LITERATURE_REVIEW.md) and [source register](sources/README.md)
- [Product requirements](docs/PRD.md), [high-level design](docs/HLD.md), and [low-level design](docs/LLD.md)
- [Evaluation methodology](docs/EVALUATION.md) with the experiment matrix, metrics, and acceptance gates
- [Implementation plan](docs/IMPLEMENTATION.md) and [raw-anchor and negative-label preflight](experiments/2026-12-04-implementation-preflight/README.md)
- [Dataset feasibility audit](experiments/2026-12-03-dataset-feasibility/README.md) with reproduction commands, archive checksums, and observed counts

The repository tracks the audit script and its aggregate results. Obtain the dataset inputs from the releases listed in the audit instructions.
