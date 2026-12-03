"""Command entry point for the local research prototype."""

import argparse
import csv
import json
import sqlite3
import sys
from importlib.metadata import version
from pathlib import Path
from time import perf_counter
from zipfile import BadZipFile

from ai_soc.artifacts import write_json
from ai_soc.ait_import import CorpusSpec, build_snapshot, verify_inputs
from ai_soc.contracts import snapshot_id
from ai_soc.evidence import DETECTORS, EvidenceRepository
from ai_soc.ranking import BASELINES
from ai_soc.replay import ALL_ARCHIVED, WITHHOLD_DETECTOR, ReplayEngine, ReplayError
from ai_soc.replay import ReplayRequest, failed_run, load_cases


def _run_replay(options: argparse.Namespace) -> int:
    cases = load_cases(options.config)
    if options.case not in cases:
        raise ReplayError("unknown_case", f"Unknown case: {options.case!r}")
    request = ReplayRequest(cases[options.case], options.method, options.condition, options.detector)
    started = perf_counter()
    try:
        repository = EvidenceRepository(options.snapshot_dir)
    except (OSError, ValueError, sqlite3.Error) as error:
        result = failed_run(request, "snapshot_unavailable", str(error), perf_counter() - started)
    else:
        try:
            result = ReplayEngine(repository).run(request)
        except ReplayError as error:
            result = failed_run(request, error.code, str(error), perf_counter() - started)
        except (OSError, ValueError, sqlite3.Error) as error:
            result = failed_run(request, "evidence_unavailable", str(error), perf_counter() - started)
    write_json(options.run_dir / f"{result['run_id']}.json", result)
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0 if result["status"] == "success" else 1


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m ai_soc",
        description="Local AIT-ADS evidence replay research prototype.",
    )
    parser.add_argument(
        "--version", action="version", version=f"ai-soc {version('ai-soc')}"
    )
    commands = parser.add_subparsers(dest="command")
    browser = commands.add_parser("serve", help="Open the loopback investigation browser")
    browser.add_argument("--bind", default="127.0.0.1")
    browser.add_argument("--port", type=int, default=5000)
    browser.add_argument("--config", type=Path, default=Path("configs/baseline_smoke_v1.json"))
    browser.add_argument("--snapshot-dir", type=Path, default=Path("data/snapshots/ait-ads-v1"))
    browser.add_argument("--run-dir", type=Path, default=Path("artifacts/replays"))
    data = commands.add_parser("data", help="Verify and import pinned AIT inputs")
    data_commands = data.add_subparsers(dest="action", required=True)
    for action in ("verify", "build"):
        action_parser = data_commands.add_parser(action)
        action_parser.add_argument("--input-dir", type=Path, required=True)
        action_parser.add_argument("--manifest", type=Path, required=True)
        if action == "build":
            action_parser.add_argument("--snapshot-dir", type=Path, required=True)
    replay = commands.add_parser("replay", help="Replay a registered evidence case")
    replay.add_argument("--case", required=True)
    replay.add_argument("--method", choices=BASELINES, required=True)
    replay.add_argument("--condition", choices=(ALL_ARCHIVED, WITHHOLD_DETECTOR), required=True)
    replay.add_argument("--detector", choices=sorted(DETECTORS))
    replay.add_argument("--config", type=Path, default=Path("configs/baseline_smoke_v1.json"))
    replay.add_argument("--snapshot-dir", type=Path, default=Path("data/snapshots/ait-ads-v1"))
    replay.add_argument("--run-dir", type=Path, default=Path("artifacts/replays"))

    options = parser.parse_args()
    if options.command is None:
        parser.print_help()
        return 0
    try:
        if options.command == "serve":
            from ai_soc.web.app import serve

            serve(options.snapshot_dir, options.config, options.run_dir, options.bind, options.port)
            return 0
        if options.command == "replay":
            return _run_replay(options)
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
        print(f"{options.command.capitalize()} operation interrupted", file=sys.stderr)
        for note in getattr(error, "__notes__", ()):
            print(note, file=sys.stderr)
        return 130
    except (OSError, ValueError, csv.Error, BadZipFile, sqlite3.Error) as error:
        code = f" [{error.code}]" if isinstance(error, ReplayError) else ""
        print(f"{options.command.capitalize()} operation failed{code}: {error}", file=sys.stderr)
        for note in getattr(error, "__notes__", ()):
            print(note, file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
