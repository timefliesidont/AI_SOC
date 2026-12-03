"""Scenario-only nested fold planning and label-blind exact payload quarantine."""

import hashlib
import json
import os
import sqlite3
import tempfile
from collections import Counter
from contextlib import closing
from itertools import islice
from pathlib import Path
from zipfile import ZipFile

from ai_soc.artifacts import write_json
from ai_soc.contracts import SCHEMA_VERSION, canonical_json, file_sha256, fingerprint
from ai_soc.evidence import RAW_ARCHIVE, SNAPSHOT_MANIFEST


def nested_folds(scenarios: list[str]) -> list[dict]:
    ordered = sorted(set(scenarios))
    if ordered != scenarios or len(ordered) < 3:
        raise ValueError("Scenario IDs must be unique, sorted and contain at least three scenarios")
    folds = []
    for test in ordered:
        development = [name for name in ordered if name != test]
        folds.append({
            "fold_id": f"holdout-{test}", "test": test, "development": development,
            "inner": [{"validation": validation, "fit": [name for name in development if name != validation]}
                      for validation in development],
            "refit": development,
        })
    return folds


def _payload_entries(archive, scenario: str, archive_hash: str):
    for detector_file in ("wazuh", "aminer"):
        member = f"{scenario}_{detector_file}.json"
        with archive.open(member) as stream:
            for line, payload in enumerate(stream, 1):
                raw = json.loads(payload)
                detector = detector_file
                if detector == "wazuh" and raw["rule"]["description"].startswith("Suricata: "):
                    detector = "suricata"
                payload_key = hashlib.sha256(canonical_json([detector, raw])).digest()
                record_id = hashlib.sha256(f"{archive_hash}\n{member}\n{line}".encode("utf-8")).digest()
                yield payload_key, scenario, record_id


def audit_duplicates(input_dir: Path, snapshot_dir: Path, protocol: dict, output: Path) -> dict:
    """Publish a full-corpus exact-copy index without opening the reference database."""
    if os.path.lexists(output):
        raise FileExistsError(f"Duplicate audit destination already exists: {output}")
    snapshot = json.loads((snapshot_dir / SNAPSHOT_MANIFEST).read_bytes())
    archive_hash = snapshot["input_sha256"][RAW_ARCHIVE]
    archive_path = input_dir / RAW_ARCHIVE
    if file_sha256(archive_path) != archive_hash:
        raise ValueError("Raw archive hash does not match snapshot")
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{output.name}.staging-", dir=output.parent))
    path = staging / "duplicates.sqlite"
    rows_by_scenario = {}
    try:
        with ZipFile(archive_path) as archive, closing(sqlite3.connect(path)) as database:
            database.executescript("""
                CREATE TABLE payloads (payload_fingerprint BLOB NOT NULL, scenario_id TEXT NOT NULL,
                                       record_id BLOB NOT NULL) STRICT;
                """)
            for scenario in protocol["scenarios"]:
                entries = _payload_entries(archive, scenario, archive_hash)
                before = database.total_changes
                while batch := tuple(islice(entries, 4096)):
                    database.executemany("INSERT INTO payloads VALUES (?, ?, ?)", batch)
                count = database.total_changes - before
                if count != sum(snapshot["rows_by_scenario_detector"][scenario].values()):
                    raise ValueError(f"Duplicate audit row count mismatch for {scenario}")
                rows_by_scenario[scenario] = count
            database.executescript("""
                CREATE INDEX payload_scenario ON payloads (payload_fingerprint, scenario_id);
                CREATE TABLE cross_scenario_payloads (payload_fingerprint BLOB PRIMARY KEY) STRICT;
                INSERT INTO cross_scenario_payloads
                    SELECT payload_fingerprint FROM payloads GROUP BY payload_fingerprint
                    HAVING min(scenario_id) != max(scenario_id);
                CREATE TABLE quarantine (record_id BLOB PRIMARY KEY, scenario_id TEXT NOT NULL) STRICT;
                INSERT INTO quarantine SELECT p.record_id, p.scenario_id
                    FROM cross_scenario_payloads d JOIN payloads p USING (payload_fingerprint);
                """)
            unique, = database.execute("SELECT count(*) FROM cross_scenario_payloads").fetchone()
            quarantined = dict(database.execute("SELECT scenario_id, count(*) FROM quarantine GROUP BY scenario_id"))
            database.commit()
            if database.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
                raise ValueError("Duplicate index failed integrity check")
        if file_sha256(archive_path) != archive_hash:
            raise ValueError("Input archive changed during duplicate audit")
        manifest = {
            "schema_version": SCHEMA_VERSION, "snapshot_id": snapshot["snapshot_id"],
            "protocol_sha256": fingerprint(protocol), "raw_archive_sha256": archive_hash,
            "rows_by_scenario": rows_by_scenario, "duplicate_payload_count": unique,
            "quarantined_record_counts": quarantined, "index_sha256": file_sha256(path),
        }
        write_json(staging / "manifest.json", manifest)
        staging.rename(output)
    except (Exception, KeyboardInterrupt) as error:
        error.add_note(f"Unpublished duplicate audit: {staging}")
        raise
    return manifest


def check_partitions(protocol: dict, inventory: dict, fit_cases: dict[str, dict[str, list]] | None = None) -> dict:
    """Check fold-local distinct class support from explicitly admitted examples."""
    folds = nested_folds(protocol["scenarios"])
    checked = []
    cases_by_scenario = {scenario: sorted(key for key in inventory if key.rsplit("-", 1)[0] == scenario)
                         for scenario in protocol["scenarios"]}
    for fold in folds:
        partitions = [(inner["validation"], inner["fit"]) for inner in fold["inner"]]
        partitions.append((None, fold["refit"]))
        for validation, fit in partitions:
            for policy in protocol["review_unit_policies"]:
                distinct = {0: set(), 1: set()}
                classes = Counter()
                for scenario in fit:
                    seen = set()
                    for case_id in cases_by_scenario[scenario]:
                        for unit, label in (fit_cases or {}).get(policy, {}).get(case_id, []):
                            distinct[label].add((scenario, unit))
                            seen.add(label)
                    if seen == {0, 1}:
                        classes["both"] += 1
                validation_defined = validation is None or any(
                    inventory[key]["group_reference_count" if policy == "second-signature-v1" else "record_reference_count"] > 0
                    for key in cases_by_scenario[validation]
                )
                passed = (classes["both"] >= protocol["min_fit_scenarios_with_both_classes"] and validation_defined
                          and min(len(values) for values in distinct.values()) >= protocol["min_distinct_fit_units_per_class"])
                checked.append({"fold_id": fold["fold_id"], "validation": validation, "policy": policy,
                                "fit_scenarios": fit, "negative_units": len(distinct[0]), "positive_units": len(distinct[1]),
                                "scenarios_with_both_classes": classes["both"], "validation_defined": validation_defined,
                                "passed": passed})
    return {"schema_version": SCHEMA_VERSION, "folds": folds, "checks": checked,
            "all_passed": all(item["passed"] for item in checked)}
