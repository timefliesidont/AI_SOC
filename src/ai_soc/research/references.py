"""Construct provisional cases and references from the pinned, offline labels."""

import json
import math
import os
import sqlite3
import tempfile
from collections import Counter, defaultdict
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass
from itertools import groupby
from pathlib import Path

from ai_soc.ait_import import REFERENCES_DB
from ai_soc.artifacts import write_json
from ai_soc.contracts import GROUP_POLICY, SCHEMA_VERSION, file_sha256, fingerprint, require_schema_version
from ai_soc.evidence import EVIDENCE_DB, SNAPSHOT_MANIFEST, EvidenceRepository, ObservedAlert
from ai_soc.ranking import reporting_identity
from ai_soc.replay import CasePreset, unit_id

OBSERVATION_COLUMNS = ", ".join(f"o.{field}" for field in ObservedAlert.__dataclass_fields__)
CASE_SCHEMA = """
CREATE TABLE strict_records (
    case_id TEXT NOT NULL, record_id TEXT NOT NULL, group_id TEXT NOT NULL,
    detector TEXT NOT NULL, phase_name TEXT NOT NULL, phase_start REAL NOT NULL,
    phase_end REAL NOT NULL, in_group_reference INTEGER NOT NULL,
    PRIMARY KEY (case_id, record_id)
) STRICT;
CREATE TABLE distractor_groups (
    case_id TEXT NOT NULL, group_id TEXT NOT NULL, detector TEXT NOT NULL,
    signature TEXT NOT NULL, identity_stratum TEXT NOT NULL, time_stratum TEXT NOT NULL,
    members_json TEXT NOT NULL,
    PRIMARY KEY (case_id, group_id)
) STRICT;
"""


@dataclass(frozen=True, order=True, slots=True)
class Phase:
    start: float
    end: float
    name: str


@dataclass(frozen=True, slots=True)
class LabeledAlert:
    observation: ObservedAlert
    time_label: str
    event_label: str


def load_protocol(path: Path) -> dict:
    protocol = json.loads(path.read_bytes())
    require_schema_version(protocol["schema_version"])
    if protocol["rubric_version"] != "step6-v1":
        raise ValueError("Unsupported reference rubric")
    return protocol


def sample_key(protocol: dict, stage: str, scenario: str, case_id: str, identity: str) -> str:
    return fingerprint([protocol["rubric_version"], protocol["seed"], stage, scenario, case_id, identity])


@contextmanager
def offline_snapshot(snapshot_dir: Path):
    snapshot_dir = snapshot_dir.resolve()
    evidence = EvidenceRepository(snapshot_dir)
    manifest = json.loads((snapshot_dir / SNAPSHOT_MANIFEST).read_bytes())
    references = snapshot_dir / REFERENCES_DB
    expected = manifest["files"][REFERENCES_DB]
    if references.stat().st_size != expected["size_bytes"] or file_sha256(references) != expected["sha256"]:
        raise ValueError("Offline reference database does not match the snapshot manifest")
    with closing(sqlite3.connect(references.as_uri() + "?mode=ro&immutable=1", uri=True)) as source:
        source.execute("ATTACH DATABASE ? AS evidence", (
            (snapshot_dir / EVIDENCE_DB).as_uri() + "?mode=ro&immutable=1",
        ))
        yield evidence, source


def _observations(source: sqlite3.Connection, scenario: str, bounds: tuple[int, int]):
    rows = source.execute(f"""
        SELECT {OBSERVATION_COLUMNS}, l.time_label, l.event_label
        FROM evidence.observations o CROSS JOIN source_labels l ON l.record_id = o.record_id
        WHERE o.scenario_id = ? AND o.event_time_s >= ? AND o.event_time_s < ?
        ORDER BY o.event_time_s, o.record_id
        """, (scenario, *bounds))
    for row in rows:
        yield LabeledAlert(ObservedAlert(*row[:-2]), *row[-2:])


def strict_phase(alert: LabeledAlert, main: list[Phase], crosswalk: dict[str, str]) -> Phase | None:
    phase_name = crosswalk.get(alert.event_label)
    if phase_name is None or phase_name != alert.time_label:
        return None
    second = alert.observation.event_time_s
    active = [phase for phase in main if phase.start <= second < phase.end]
    return active[0] if len(active) == 1 and active[0].name == phase_name else None


def _anchor_key(alert: ObservedAlert) -> tuple:
    return (
        alert.detector, alert.signature, alert.reporting_host is None, alert.reporting_host or "",
        alert.reporting_ip is None, alert.reporting_ip or "", alert.record_id,
    )


def choose_anchor(
    source: sqlite3.Connection, scenario: str, main: list[Phase], phase_names: list[str],
    crosswalk: dict[str, str], rejected: set[str],
) -> tuple[ObservedAlert, Phase] | None:
    for phase in main:
        if phase.name not in phase_names:
            continue
        occupied = set()
        best = {}
        for row in _observations(source, scenario, (math.ceil(phase.start), math.ceil(phase.end))):
            if strict_phase(row, main, crosswalk) != phase:
                continue
            obs = row.observation
            second = obs.event_time_s
            occupied.add(second)
            if obs.record_id not in rejected and (second not in best or _anchor_key(obs) < _anchor_key(best[second])):
                best[second] = obs
        if best:
            seconds = sorted(occupied)
            median = seconds[(len(seconds) - 1) // 2]
            chosen_second = min(best, key=lambda second: (abs(second - median), second))
            return best[chosen_second], phase
    return None


def _packet_members(source: sqlite3.Connection, rows: list, limit: int) -> list | None:
    payloads = {}
    for labeled, _ in rows:
        record_id = labeled.observation.record_id
        result = source.execute(
            "SELECT raw_line_sha256 FROM evidence.raw_records WHERE record_id = ?", (record_id,),
        ).fetchone()
        if result is None:
            raise ValueError(f"Missing raw locator for {record_id}")
        digest, = result
        payloads.setdefault(digest, []).append({
            "record_id": record_id, "event_label": labeled.event_label, "time_label": labeled.time_label,
        })
        if len(payloads) > limit:
            return None
    return [{"sha256": digest, "records": members} for digest, members in sorted(payloads.items())]


def _collect_case(source, target, case, anchor, phase_windows, protocol) -> dict:
    group_counts = Counter()
    occurrences = set()
    record_count = 0
    group_candidates = 0
    eligible_distractors = 0
    anchor_group = unit_id(anchor, GROUP_POLICY)
    observations = _observations(source, case.scenario_id, (case.window_start_s, case.window_end_s))
    for _, rows in groupby(observations, key=lambda row: row.observation.event_time_s):
        groups = defaultdict(list)
        for row in rows:
            identity = unit_id(row.observation, GROUP_POLICY)
            groups[identity].append((row, strict_phase(row, phase_windows, protocol["crosswalk"])))
        strict_batch = []
        distractor_batch = []
        for identity, members in groups.items():
            obs = members[0][0].observation
            positives = [(labeled.observation, phase) for labeled, phase in members if phase is not None]
            in_group_reference = identity != anchor_group
            group_candidates += in_group_reference
            if positives and in_group_reference:
                group_counts[obs.detector] += 1
                occurrences.update(phase for _, phase in positives)
            for record, phase in positives:
                if record.record_id != anchor.record_id:
                    strict_batch.append((case.case_id, record.record_id, identity, record.detector,
                                         phase.name, phase.start, phase.end, in_group_reference))
            if positives or not in_group_reference:
                continue
            distinct = _packet_members(source, members, protocol["distinct_payload_cap"])
            if distinct:
                matches, _ = reporting_identity(anchor, obs)
                near = abs(obs.event_time_s - anchor.event_time_s) <= protocol["distractor_near_s"]
                distractor_batch.append((case.case_id, identity, obs.detector, obs.signature,
                                         "same" if matches else "other_or_unknown", "near" if near else "far",
                                         json.dumps(distinct, separators=(",", ":"))))
        target.executemany("INSERT INTO strict_records VALUES (?, ?, ?, ?, ?, ?, ?, ?)", strict_batch)
        target.executemany("INSERT INTO distractor_groups VALUES (?, ?, ?, ?, ?, ?, ?)", distractor_batch)
        record_count += len(strict_batch)
        eligible_distractors += len(distractor_batch)
    return {
        "record_reference_count": record_count, "group_reference_count": sum(group_counts.values()),
        "group_reference_by_detector": dict(group_counts), "group_reference_phases": sorted({p.name for p in occurrences}),
        "group_reference_phase_occurrences": [asdict(p) for p in sorted(occurrences)],
        "candidate_group_count": group_candidates, "eligible_distractor_groups": eligible_distractors,
    }


def prepare_cases(snapshot_dir: Path, protocol: dict, output: Path, rejected: dict | None = None) -> dict:
    rejected = rejected or {}
    if os.path.lexists(output):
        raise FileExistsError(f"Case preparation destination already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{output.name}.staging-", dir=output.parent))
    cases = []
    inventory = {}
    missing = []
    try:
        with offline_snapshot(snapshot_dir) as (evidence, source), closing(sqlite3.connect(staging / "provisional.sqlite")) as target:
            target.executescript(CASE_SCHEMA)
            main_names = set().union(*protocol["anchor_strata"].values())
            for scenario in protocol["scenarios"]:
                phase_windows = [Phase(start, end, name) for name, start, end in source.execute(
                    "SELECT phase_name, start_s, end_s FROM phase_windows WHERE scenario_id = ? ORDER BY start_s, end_s, phase_name",
                    (scenario,),
                ) if name in main_names]
                observed_bounds = source.execute(
                    "SELECT min(event_time_s), max(event_time_s) FROM evidence.observations WHERE scenario_id = ?",
                    (scenario,),
                ).fetchone()
                for stratum, phases in protocol["anchor_strata"].items():
                    case_id = f"{scenario}-{stratum}"
                    candidate = choose_anchor(source, scenario, phase_windows, phases,
                                              protocol["crosswalk"], set(rejected.get(case_id, {})))
                    if candidate is None:
                        missing.append(case_id)
                        continue
                    anchor, phase = candidate
                    raw = evidence.read_raw(anchor.record_id)
                    window = protocol["half_window_s"]
                    case = CasePreset(case_id, evidence.snapshot_id, scenario, anchor.record_id,
                                      anchor.event_time_s - window, anchor.event_time_s + window,
                                      protocol["primary_budget"], GROUP_POLICY)
                    cases.append(asdict(case))
                    inventory[case_id] = {
                        "stratum": stratum, "anchor_detector": anchor.detector, "anchor_second": anchor.event_time_s,
                        "anchor_locator": asdict(raw.locator), "anchor_phase": asdict(phase),
                        "observed_time_range": observed_bounds, "window_within_observed_time_range": (
                            observed_bounds[0] <= case.window_start_s and case.window_end_s - 1 <= observed_bounds[1]
                        ),
                    } | _collect_case(source, target, case, anchor, phase_windows, protocol)
                    target.commit()
            target.execute("CREATE INDEX strict_record_audit ON strict_records (record_id, case_id)")
            target.commit()
        catalog = {"schema_version": SCHEMA_VERSION, "cases": cases}
        manifest = {
            "schema_version": SCHEMA_VERSION, "status": "provisional", "snapshot_id": evidence.snapshot_id,
            "case_catalog_sha256": fingerprint(catalog), "protocol_sha256": fingerprint(protocol),
            "case_count": len(cases), "missing_strata": missing, "rejected_anchors": rejected,
            "cases": inventory, "provisional_sha256": file_sha256(staging / "provisional.sqlite"),
        }
        write_json(staging / "cases.json", catalog)
        write_json(staging / "manifest.json", manifest)
        staging.rename(output)
    except (Exception, KeyboardInterrupt) as error:
        error.add_note(f"Unpublished case preparation: {staging}")
        raise
    return manifest
