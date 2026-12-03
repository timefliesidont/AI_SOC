"""Verify the pinned AIT inputs and publish the two local snapshot stores."""

import csv
import hashlib
import io
import ipaddress
import json
import math
import os
import re
import sqlite3
import tempfile
from collections import Counter
from collections.abc import Iterator
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from itertools import islice
from pathlib import Path
from zipfile import ZipFile

from ai_soc.contracts import SourceLocator, canonical_json, file_sha256, snapshot_id
from ai_soc.evidence import DETECTORS, EVIDENCE_DB, RAW_ARCHIVE, SNAPSHOT_MANIFEST

NORMALIZED_ARCHIVE = "alerts_csv.zip"
PHASE_CSV = "labels.csv"
REFERENCES_DB = "references.sqlite"
INPUT_NAMES = {RAW_ARCHIVE, NORMALIZED_ARCHIVE, PHASE_CSV}
ALERT_HEADER = ["time", "name", "ip", "host", "short", "time_label", "event_label"]
PHASE_HEADER = ["scenario", "attack", "start", "end"]
DETECTOR_PREFIX = {"A": "aminer", "S": "suricata", "W": "wazuh"}
BATCH_ROWS = 4096
PhaseWindow = tuple[str, str, float, float]

EVIDENCE_SCHEMA = """
PRAGMA user_version = 1;
PRAGMA foreign_keys = ON;
CREATE TABLE observations (
    record_id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL,
    event_time_s INTEGER NOT NULL,
    detector TEXT NOT NULL CHECK (detector IN ('aminer', 'suricata', 'wazuh')),
    signature TEXT NOT NULL,
    description TEXT NOT NULL,
    reporting_host TEXT,
    reporting_ip TEXT,
    src_ip TEXT,
    dest_ip TEXT
) STRICT;
CREATE TABLE raw_records (
    record_id TEXT PRIMARY KEY REFERENCES observations (record_id),
    member TEXT NOT NULL,
    line INTEGER NOT NULL CHECK (line >= 1),
    raw_line_sha256 TEXT NOT NULL,
    payload BLOB NOT NULL
) STRICT;
"""

REFERENCE_SCHEMA = """
PRAGMA user_version = 1;
CREATE TABLE source_labels (
    record_id TEXT PRIMARY KEY,
    time_label TEXT NOT NULL,
    event_label TEXT NOT NULL
) STRICT;
CREATE TABLE phase_windows (
    scenario_id TEXT NOT NULL,
    phase_name TEXT NOT NULL,
    start_s REAL NOT NULL,
    end_s REAL NOT NULL CHECK (end_s > start_s),
    PRIMARY KEY (scenario_id, phase_name, start_s, end_s)
) STRICT;
"""


@dataclass(frozen=True)
class CorpusSpec:
    identity: dict
    scenarios: dict

    @classmethod
    def from_path(cls, path: Path) -> "CorpusSpec":
        manifest = json.loads(path.read_bytes())
        try:
            identity = {
                "schema_version": manifest["schema_version"],
                "dataset_release_id": manifest["dataset_release_id"],
                "input_sha256": manifest["input_sha256"],
                "importer_version": 1,
                "observation_schema_version": 1,
            }
            snapshot_id(**identity)
            scenarios = manifest["scenarios"]
        except (KeyError, TypeError) as error:
            raise ValueError("Invalid input manifest") from error
        if identity["input_sha256"].keys() != INPUT_NAMES:
            raise ValueError("Input manifest must name all three AIT inputs")
        if not isinstance(scenarios, dict) or not scenarios:
            raise ValueError("Input manifest must name at least one scenario")
        for name, expectation in scenarios.items():
            if re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name) is None:
                raise ValueError("Invalid scenario name in input manifest")
            counts = expectation.get("rows_by_detector") if isinstance(expectation, dict) else None
            if not isinstance(counts, dict) or counts.keys() != DETECTORS:
                raise ValueError(f"Missing detector counts for {name}")
            values = (*counts.values(), expectation.get("phase_windows"))
            if any(type(count) is not int or count < 0 for count in values):
                raise ValueError(f"Invalid expected count for {name}")
        return cls(identity, scenarios)


def _check_input_digests(input_dir: Path, spec: CorpusSpec) -> None:
    for name, expected in sorted(spec.identity["input_sha256"].items()):
        if file_sha256(input_dir / name) != expected:
            raise ValueError(f"Input SHA-256 mismatch for {name}")


def _raw_members(scenario: str) -> tuple[str, str]:
    return f"{scenario}_wazuh.json", f"{scenario}_aminer.json"


def _normalized_member(scenario: str) -> str:
    return f"alerts_csv/{scenario}_alerts.txt"


def _check_members(path: Path, expected: set[str]) -> None:
    with ZipFile(path) as archive:
        entries = archive.infolist()
        names = [entry.filename for entry in entries]
        if any(entry.filename != entry.orig_filename for entry in entries):
            raise ValueError(f"Ambiguous member name in {path.name}")
        if len(names) != len(set(names)):
            raise ValueError(f"Duplicate member in {path.name}")
        if set(names) != expected:
            raise ValueError(f"Archive members do not match manifest scenarios in {path.name}")


def _read_phases(path: Path, spec: CorpusSpec) -> list[PhaseWindow]:
    phases = []
    with path.open(encoding="utf-8", newline="") as source:
        rows = csv.reader(source, strict=True)
        if next(rows, None) != PHASE_HEADER:
            raise ValueError(f"Unexpected header in {PHASE_CSV}")
        for row in rows:
            try:
                scenario, phase, first, last = row
                start, end = float(first), float(last)
            except ValueError as error:
                raise ValueError(f"Malformed phase interval at {PHASE_CSV}:{rows.line_num}") from error
            if scenario not in spec.scenarios or not phase or not (
                math.isfinite(start) and math.isfinite(end) and start < end
            ):
                raise ValueError(f"Invalid phase window at {PHASE_CSV}:{rows.line_num}")
            phases.append((scenario, phase, start, end))
    counts = Counter(scenario for scenario, *_ in phases)
    if len(set(phases)) != len(phases):
        raise ValueError("Duplicate published phase window")
    for scenario, expected in spec.scenarios.items():
        if counts[scenario] != expected["phase_windows"]:
            raise ValueError(f"Phase window count mismatch for {scenario}")
    return phases


def verify_inputs(input_dir: Path, spec: CorpusSpec) -> list[PhaseWindow]:
    _check_input_digests(input_dir, spec)
    _check_members(input_dir / RAW_ARCHIVE, {
        member for scenario in spec.scenarios for member in _raw_members(scenario)
    })
    _check_members(input_dir / NORMALIZED_ARCHIVE, {
        _normalized_member(scenario) for scenario in spec.scenarios
    })
    return _read_phases(input_dir / PHASE_CSV, spec)


def _endpoint(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        return None


def _raw_projection(payload: bytes, is_aminer: bool) -> tuple:
    record = json.loads(payload)
    if is_aminer:
        return (
            "aminer", record["AnalysisComponent"]["AnalysisComponentName"],
            record["AMiner"]["ID"], int(record["LogData"]["DetectionTimestamp"][-1]), None, None,
        )
    description = record["rule"]["description"]
    ip = record["agent"]["ip"]
    if not isinstance(description, str):
        raise ValueError("Invalid raw rule description")
    if description.startswith("Suricata: "):
        data = record["data"]
        time = datetime.fromisoformat(data["timestamp"])
        if time.tzinfo is None:
            raise ValueError("Suricata timestamp has no offset")
        return (
            "suricata", description, ip, int(time.timestamp()),
            _endpoint(data.get("src_ip")), _endpoint(data.get("dest_ip")),
        )
    return "wazuh", description, ip, None, None, None


def _joined_rows(
    raw: ZipFile, normalized: ZipFile, scenario: str, archive_hash: str,
) -> Iterator[tuple[tuple, tuple, tuple]]:
    normalized_name = _normalized_member(scenario)
    with normalized.open(normalized_name) as file, io.TextIOWrapper(
        file, encoding="utf-8", newline="",
    ) as stream:
        rows = csv.reader(stream, strict=True)
        if next(rows, None) != ALERT_HEADER:
            raise ValueError(f"Unexpected header in {normalized_name}")
        wazuh_member, aminer_member = _raw_members(scenario)
        for member in (wazuh_member, aminer_member):
            with raw.open(member) as source:
                for line, payload in enumerate(source, 1):
                    row = next(rows, None)
                    if row is None:
                        raise ValueError(f"Normalized rows ended before {member}:{line}")
                    try:
                        normalized_time, name, ip, host, signature, time_label, event_label = row
                        event_time = int(normalized_time)
                        normalized_detector = DETECTOR_PREFIX[signature.split("-", 1)[0]]
                        detector, description, raw_ip, raw_time, src, dst = _raw_projection(
                            payload, is_aminer=member == aminer_member,
                        )
                        reporting_ip = str(ipaddress.ip_address(ip)) if ip else None
                        if not description or not time_label or not event_label:
                            raise ValueError("Missing required projection field")
                    except (ValueError, IndexError, KeyError, TypeError, OverflowError) as error:
                        raise ValueError(f"Malformed projection at {member}:{line}") from error
                    projected_name = f"Wazuh: {description}" if detector == "wazuh" else description
                    if (name, ip, normalized_detector) != (projected_name, raw_ip, detector):
                        raise ValueError(f"Raw/normalized order mismatch at {member}:{line}")
                    if raw_time is not None and raw_time != event_time:
                        raise ValueError(f"Raw/normalized timestamp mismatch at {member}:{line}")
                    locator = SourceLocator(archive_hash, member, line, hashlib.sha256(payload).hexdigest())
                    record_id = locator.record_id
                    yield (
                        (record_id, scenario, event_time, detector, signature, description,
                         host.strip().lower() or None, reporting_ip, src, dst),
                        (record_id, member, line, locator.raw_line_sha256, payload),
                        (record_id, time_label, event_label),
                    )
        if next(rows, None) is not None:
            raise ValueError(f"Unexpected surplus rows in {normalized_name}")


def _import_stores(input_dir: Path, staging: Path, spec: CorpusSpec, phases: list[PhaseWindow]) -> dict:
    archive_hash = spec.identity["input_sha256"][RAW_ARCHIVE]
    count_by_scenario = {}
    count_by_member = Counter()
    with (
        ZipFile(input_dir / RAW_ARCHIVE) as raw,
        ZipFile(input_dir / NORMALIZED_ARCHIVE) as normalized,
        closing(sqlite3.connect(staging / EVIDENCE_DB)) as evidence,
        closing(sqlite3.connect(staging / REFERENCES_DB)) as references,
    ):
        evidence.executescript(EVIDENCE_SCHEMA)
        references.executescript(REFERENCE_SCHEMA)
        references.executemany("INSERT INTO phase_windows VALUES (?, ?, ?, ?)", phases)
        for scenario, expected in sorted(spec.scenarios.items()):
            counts = dict.fromkeys(sorted(DETECTORS), 0)
            rows = _joined_rows(raw, normalized, scenario, archive_hash)
            while batch := tuple(islice(rows, BATCH_ROWS)):
                observations, raw_records, labels = zip(*batch, strict=True)
                evidence.executemany("INSERT INTO observations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", observations)
                evidence.executemany("INSERT INTO raw_records VALUES (?, ?, ?, ?, ?)", raw_records)
                references.executemany("INSERT INTO source_labels VALUES (?, ?, ?)", labels)
                for observation, record in zip(observations, raw_records, strict=True):
                    counts[observation[3]] += 1
                    count_by_member[record[1]] += 1
            if counts != expected["rows_by_detector"]:
                raise ValueError(f"Scenario/detector row counts do not match for {scenario}: {counts}")
            count_by_scenario[scenario] = counts
            for member in _raw_members(scenario):
                count_by_member.setdefault(member, 0)
        evidence.execute("CREATE INDEX observations_window ON observations (scenario_id, event_time_s, record_id)")
        for database in (evidence, references):
            database.commit()
            if database.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                raise ValueError("SQLite integrity check failed for a staged store")
    return {
        "rows_by_scenario_detector": count_by_scenario,
        "raw_rows_by_member": dict(count_by_member),
        "phase_windows_by_scenario": {name: spec.scenarios[name]["phase_windows"] for name in spec.scenarios},
    }


def build_snapshot(input_dir: Path, spec: CorpusSpec, snapshot_dir: Path) -> dict:
    """Publish both closed, validated stores and their manifest in one rename."""
    if os.path.lexists(snapshot_dir):
        raise FileExistsError(f"Snapshot destination already exists: {snapshot_dir}")
    phases = verify_inputs(input_dir, spec)
    snapshot_dir.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{snapshot_dir.name}.staging-", dir=snapshot_dir.parent))
    try:
        counts = _import_stores(input_dir, staging, spec, phases)
        _check_input_digests(input_dir, spec)
        files = {}
        for filename in (EVIDENCE_DB, REFERENCES_DB):
            path = staging / filename
            files[filename] = {"sha256": file_sha256(path), "size_bytes": path.stat().st_size}
            path.chmod(0o400)
        manifest = spec.identity | counts | {"files": files, "snapshot_id": snapshot_id(**spec.identity)}
        manifest_path = staging / SNAPSHOT_MANIFEST
        manifest_path.write_bytes(canonical_json(manifest) + b"\n")
        manifest_path.chmod(0o400)
        if os.path.lexists(snapshot_dir):
            raise FileExistsError(f"Snapshot destination already exists: {snapshot_dir}")
        staging.rename(snapshot_dir)
    except (Exception, KeyboardInterrupt) as error:
        error.add_note(f"Unpublished staging directory: {staging}")
        try:
            (staging / "failure.json").write_bytes(canonical_json({
                "error": type(error).__name__, "message": str(error),
            }) + b"\n")
        except OSError as diagnostic_error:
            error.add_note(f"Could not write staging diagnostic: {diagnostic_error}")
        raise
    return manifest
