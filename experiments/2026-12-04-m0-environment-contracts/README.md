# M0 environment and contract verification

2026-12-04 · Engineering verification at the M0 review boundary. The fixture archive name, timestamps, observation fields and payload are synthetic. The preflight ID comparison reads the existing derived anchor metadata. [Milestone plan](../../docs/IMPLEMENTATION.md#4-milestones-dependencies-and-acceptance) · [Console output](verification.txt)

## Inputs and environment

- Workspace base revision `b561dc92f21f1046f4cc87621bc0c09275a9f4f7` with local planning changes and the M0 implementation in a dirty worktree. Lock SHA-256 `5598043a538d3b6c07145582059ef325a44fb2c07a50664856e133a983735cd8`. [Dependency lock](../../uv.lock)
- macOS 15.1.1 build 24B91, Darwin 24.1.0, ARM64, CPython 3.12.4, SQLite 3.45.3 and uv 0.13.12. `sysctl` hardware queries were denied by the sandbox. The planning record identifies the workstation as an M1 with 8 GB. [Planning hardware record](../../docs/HLD.md#portable-offline-training)
- Resolved project `0.1.0`, Flask `3.1.3`, scikit-learn `1.8.0`, NumPy `2.5.5`, SciPy `1.18.1`, Matplotlib `3.10.8` and pytest `9.0.2`. `hatchling==1.29.0` is the declared build backend. [Package configuration](../../pyproject.toml)
- Astral's macOS ARM64 uv wheel was downloaded to scratch space and matched PyPI's SHA-256 `b936899bf70be332514f79d405d9c5ffaf9b3a76b9a300b6d377e3b5bc6ecb83`. Local `.venv` holds the project and dependency groups. The scratch bootstrap leaves the user's shell configuration alone. [uv release files](https://pypi.org/project/uv/0.13.12/#files)

## Reproduce from the repository root

Use CPython 3.12 and uv 0.13.12. On this workstation, `export PATH="/private/tmp/ai-soc-m0/uv-bootstrap/bin:$PATH"` selects the verified scratch copy while it is available. Use `UV_SYSTEM_CERTS=true` if your configured proxy is trusted by the system store.

```sh
uv --version
uv lock --check
uv sync --locked --no-default-groups
uv pip check
uv run --locked --no-default-groups --no-sync python -m ai_soc --help
uv run --locked --no-default-groups --no-sync python -m ai_soc --version
uv sync --locked --group train --group report
uv pip check
uv run --locked pytest -q -m 'not ait'
uv run --locked --no-sync python -m ai_soc --unknown
```

Expect `ai-soc 0.1.0`, 26 passing tests and exit code 2 from the last command. The help lists `--help` and `--version`. Confirm the grouped and record IDs, distinct physical-line IDs, original CRLF bytes, and rejected corrupt inputs against the [golden fixture](../../tests/fixtures/identity-v1.json) and [contract tests](../../tests/unit/test_contracts.py).

Run these additional checks from the same root. The first isolates the Matplotlib cache and selects the noninteractive backend. The second installs matching Linux wheels into a disposable path for inspection.

```sh
ai_soc_check_dir="$(mktemp -d)"
MPLCONFIGDIR="$ai_soc_check_dir/matplotlib" MPLBACKEND=Agg \
  uv run --locked --no-sync python -c \
  'import ai_soc.contracts, flask, matplotlib, numpy, pytest, scipy, sklearn; print(matplotlib.get_backend())'
UV_PROJECT_ENVIRONMENT="$ai_soc_check_dir/linux-x86_64-venv" \
  uv sync --locked --group train --group report \
  --python-platform x86_64-manylinux_2_28 --no-build --no-install-project
```

To repeat the metadata-only check against the earlier preflight, run the following against the checked-in aggregate. M1 verifies the archive lines themselves.

```sh
uv run --locked --no-sync python - <<'PY'
import json
from pathlib import Path

from ai_soc.contracts import SourceLocator

preflight = json.loads(Path('experiments/2026-12-04-implementation-preflight/summary.json').read_text())
for case_id, case in preflight['cases'].items():
    anchor = case['anchor']
    locator = SourceLocator(
        preflight['input_sha256']['ait_ads.zip'], anchor['member'],
        anchor['line'], anchor['raw_line_sha256'],
    )
    assert locator.record_id == anchor['record_id'], case_id
print(f'{len(preflight["cases"])} preflight locator IDs matched from recorded metadata')
PY
```

## Observed outcomes and limits

| Check | Actual result |
|---|---|
| Lock and native base install | 28 packages resolved across groups. Eight installed for the base including the project. Dependency check, package/Flask import and CLI help passed. NumPy, scikit-learn, Matplotlib and pytest were absent in the base-only environment. |
| Native macOS optional groups | All 28 installed packages passed the dependency check. Native Flask and numerical/test imports passed. The Matplotlib backend check printed `Agg`. |
| Linux x86-64 wheels | Cross-platform sync installed 27 dependency wheels for CPython 3.12 and the manylinux 2.28 target, with source builds disabled and the local editable project excluded. Confirmed wheel tags for scikit-learn, NumPy, SciPy and Matplotlib. Native Linux execution and scorer parity remain future checks. |
| CLI and contracts | Help and version exited 0, unknown option exited 2, both schema files parsed as JSON, and 26 contract tests passed. The implementation also reproduced all 16 expected record IDs from the saved preflight locator metadata. |

The initial PyPI bootstrap failed certificate verification in pip and a direct retry returned no versions. The macOS curl trust path succeeded and the wheel digest matched before offline installation. The sandbox denied the first uv registry connection. The escalated retry used the system TLS store and completed the sync. The first Matplotlib import used a temporary configuration directory because the default was unwritable inside the sandbox. Repeating with explicit `MPLCONFIGDIR` and `MPLBACKEND=Agg` succeeded without the warning.

M0 exercised installation and identity contracts. The CLI's data and replay commands start in M1 and M2. Source bytes for real data, observed candidate rules, review and label gates, fitted models, and study outcomes have their own later acceptance checks.
