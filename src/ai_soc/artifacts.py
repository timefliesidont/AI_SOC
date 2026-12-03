"""Local persistence for versioned research output."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from ai_soc.contracts import canonical_json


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
