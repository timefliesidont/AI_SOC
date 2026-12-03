"""Read observations and cited raw records from a verified local snapshot."""

import json
import sqlite3
from collections.abc import Iterable, Iterator, Set
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from ai_soc.contracts import SourceLocator, file_sha256, snapshot_id

RAW_ARCHIVE = "ait_ads.zip"
EVIDENCE_DB = "evidence.sqlite"
SNAPSHOT_MANIFEST = "manifest.json"
DETECTORS = {"aminer", "suricata", "wazuh"}


@dataclass(frozen=True, slots=True)
class ObservedAlert:
    record_id: str
    scenario_id: str
    event_time_s: int
    detector: str
    signature: str
    description: str
    reporting_host: str | None
    reporting_ip: str | None
    src_ip: str | None
    dest_ip: str | None


@dataclass(frozen=True, slots=True)
class RawRecord:
    record_id: str
    locator: SourceLocator
    payload: bytes


class EvidenceRepository:
    def __init__(self, snapshot_dir: Path) -> None:
        self._path = snapshot_dir.resolve() / EVIDENCE_DB
        if any(self._path.with_name(EVIDENCE_DB + suffix).exists() for suffix in (
            "-journal", "-wal", "-shm",
        )):
            raise ValueError("Published evidence snapshot has a SQLite sidecar")
        try:
            manifest = json.loads(self._path.with_name(SNAPSHOT_MANIFEST).read_bytes())
            computed_id = snapshot_id(
                schema_version=manifest["schema_version"],
                dataset_release_id=manifest["dataset_release_id"],
                input_sha256=manifest["input_sha256"],
                importer_version=manifest["importer_version"],
                observation_schema_version=manifest["observation_schema_version"],
            )
            self._archive_hash = manifest["input_sha256"][RAW_ARCHIVE]
            expected_id = manifest["snapshot_id"]
            evidence = manifest["files"][EVIDENCE_DB]
            expected_hash = evidence["sha256"]
            expected_size = evidence["size_bytes"]
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("Invalid snapshot manifest") from error
        if computed_id != expected_id:
            raise ValueError("Snapshot manifest ID does not match its input identity")
        if self._path.stat().st_size != expected_size or file_sha256(self._path) != expected_hash:
            raise ValueError("Evidence database does not match its published size or digest")
        with closing(self._connect()) as database:
            version, = database.execute("PRAGMA user_version").fetchone()
        if version != 1:
            raise ValueError(f"Unsupported evidence database schema version: {version}")
        self.snapshot_id = computed_id

    def _connect(self) -> sqlite3.Connection:
        database = sqlite3.connect(f"{self._path.as_uri()}?mode=ro&immutable=1", uri=True)
        database.row_factory = sqlite3.Row
        return database

    def get_anchor(self, record_id: str) -> ObservedAlert:
        with closing(self._connect()) as database:
            row = database.execute(
                "SELECT * FROM observations WHERE record_id = ?", (record_id,)
            ).fetchone()
        if row is None:
            raise LookupError(f"Unknown observation: {record_id!r}")
        return ObservedAlert(**row)

    def iter_observations(
        self, scenario_id: str, bounds: tuple[int, int], visible_detectors: Set[str]
    ) -> Iterator[ObservedAlert]:
        start, end = bounds
        if type(start) is not int or type(end) is not int or start >= end:
            raise ValueError("Observation bounds must be a nonempty half-open integer interval")
        if not visible_detectors <= DETECTORS:
            raise ValueError("Unknown detector in visibility set")
        if not visible_detectors:
            return
        detectors = sorted(visible_detectors)
        placeholders = ", ".join("?" for _ in detectors)
        with closing(self._connect()) as database:
            rows = database.execute(
                f"""
                SELECT * FROM observations
                WHERE scenario_id = ? AND event_time_s >= ? AND event_time_s < ?
                    AND detector IN ({placeholders})
                ORDER BY event_time_s, record_id
                """,
                (scenario_id, start, end, *detectors),
            )
            for row in rows:
                yield ObservedAlert(**row)

    def read_raw(self, record_id: str) -> RawRecord:
        with closing(self._connect()) as database:
            row = database.execute(
                "SELECT member, line, raw_line_sha256, payload FROM raw_records WHERE record_id = ?",
                (record_id,),
            ).fetchone()
        if row is None:
            raise LookupError(f"Unknown raw record: {record_id!r}")
        member, line, payload_hash, payload = row
        locator = self._checked_locator(record_id, member, line, payload_hash)
        locator.verify_payload(payload)
        return RawRecord(record_id, locator, payload)

    def read_locators(self, record_ids: Iterable[str]) -> dict[str, SourceLocator]:
        locators = {}
        with closing(self._connect()) as database:
            for record_id in record_ids:
                row = database.execute(
                    "SELECT member, line, raw_line_sha256 FROM raw_records WHERE record_id = ?",
                    (record_id,),
                ).fetchone()
                if row is None:
                    raise LookupError(f"Unknown raw record: {record_id!r}")
                locators[record_id] = self._checked_locator(record_id, *row)
        return locators

    def _checked_locator(self, record_id: str, member: str, line: int, payload_hash: str) -> SourceLocator:
        locator = SourceLocator(self._archive_hash, member, line, payload_hash)
        if locator.record_id != record_id:
            raise ValueError("Source locator does not match record ID")
        return locator
