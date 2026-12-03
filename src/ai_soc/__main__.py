"""Command entry point for the local research prototype."""

import argparse
import csv
import json
import sqlite3
import sys
from importlib.metadata import version
from pathlib import Path
from zipfile import BadZipFile

from ai_soc.ait_import import CorpusSpec, build_snapshot, verify_inputs
from ai_soc.contracts import snapshot_id


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m ai_soc",
        description="Local AIT-ADS evidence replay research prototype.",
    )
    parser.add_argument(
        "--version", action="version", version=f"ai-soc {version('ai-soc')}"
    )
    commands = parser.add_subparsers(dest="command")
    data = commands.add_parser("data", help="Verify and import pinned AIT inputs")
    data_commands = data.add_subparsers(dest="action", required=True)
    for action in ("verify", "build"):
        action_parser = data_commands.add_parser(action)
        action_parser.add_argument("--input-dir", type=Path, required=True)
        action_parser.add_argument("--manifest", type=Path, required=True)
        if action == "build":
            action_parser.add_argument("--snapshot-dir", type=Path, required=True)

    options = parser.parse_args()
    if options.command is None:
        parser.print_help()
        return 0
    try:
        spec = CorpusSpec.from_path(options.manifest)
        if options.action == "verify":
            phases = verify_inputs(options.input_dir, spec)
            result = spec.identity | {
                "snapshot_id": snapshot_id(**spec.identity),
                "scenario_count": len(spec.scenarios),
                "phase_window_count": len(phases),
            }
        else:
            result = build_snapshot(options.input_dir, spec, options.snapshot_dir)
    except KeyboardInterrupt as error:
        print("Data operation interrupted", file=sys.stderr)
        for note in getattr(error, "__notes__", ()):
            print(note, file=sys.stderr)
        return 130
    except (OSError, ValueError, csv.Error, BadZipFile, sqlite3.Error) as error:
        print(f"Data operation failed: {error}", file=sys.stderr)
        for note in getattr(error, "__notes__", ()):
            print(note, file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
