# AI-augmented SOC

This semester research project studies incident evidence reconstruction under incomplete telemetry. Given an analyst-selected AIT-ADS v1 alert, the planned prototype will compare learned evidence ranking with a host-and-time baseline at a fixed review budget. It will replay each case with all archived detector outputs and with one detector withheld.

## Project status

Research scope, literature review, product requirements, and high-level architecture are complete. The low-level design is drafted for review. The evaluation protocol and prototype implementation are pending. [Roadmap](docs/ROADMAP.md) · [Decisions](docs/DECISIONS.md) · [Worklog](docs/WORKLOG.md)

## Research and reproduction

- [Literature review](docs/LITERATURE_REVIEW.md) and [source register](sources/README.md)
- [Product requirements](docs/PRD.md), [high-level design](docs/HLD.md), and [low-level design](docs/LLD.md)
- [Dataset feasibility audit](experiments/2026-12-03-dataset-feasibility/README.md) with reproduction commands, archive checksums, and observed counts

The repository tracks the audit script and its aggregate results. Obtain the dataset inputs from the releases listed in the audit instructions.
