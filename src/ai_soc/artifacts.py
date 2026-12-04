"""Local persistence for versioned research output."""

import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile, mkdtemp

from ai_soc.contracts import canonical_json


@contextmanager
def stage_directory(path: Path):
    """Publish a complete artifact directory and retain failed staging for diagnosis."""
    if os.path.lexists(path):
        raise FileExistsError(f"Artifact destination already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(mkdtemp(prefix=f".{path.name}.staging-", dir=path.parent))
    try:
        yield staging
        staging.rename(path)
    except (Exception, KeyboardInterrupt) as error:
        error.add_note(f"Unpublished artifact: {staging}")
        raise


def write_json(path: Path, result: dict) -> None:
    data = canonical_json(result) + b"\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(prefix=f".{path.name}.", suffix=".staging", dir=path.parent,
                            delete=False) as staging:
        staged_path = Path(staging.name)
        try:
            staging.write(data)
            staging.flush()
            os.fsync(staging.fileno())
            staging.close()
            staged_path.replace(path)
        finally:
            staged_path.unlink(missing_ok=True)


def save_comparison(run_dir: Path, comparison: dict) -> None:
    for result in comparison["runs"]:
        write_json(run_dir / f"{result['run_id']}.json", result)
    write_json(run_dir / "comparisons" / f"{comparison['comparison_id']}.json", comparison)
