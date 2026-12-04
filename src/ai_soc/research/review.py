"""Generate blinded review packets and import provenance-linked judgments."""

import json
import math
import re
import sqlite3
from collections import defaultdict, deque
from contextlib import closing
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ai_soc.artifacts import write_json
from ai_soc.contracts import SCHEMA_VERSION, file_sha256, fingerprint, require_schema_version
from ai_soc.evidence import EvidenceRepository
from ai_soc.replay import load_cases
from ai_soc.research.references import sample_key

JUDGMENTS = ("relevant", "unrelated", "unknown")
INTERVAL_WAIVER_STAGES = {
    "D022": ("pre-fit-repeat", "pre-fit-reserve-repeat"),
    "D024": ("output-only-repeat",),
}


def verified_draft(draft: Path, protocol: dict) -> dict:
    manifest = json.loads((draft / "manifest.json").read_bytes())
    require_schema_version(manifest["schema_version"])
    catalog = json.loads((draft / "cases.json").read_bytes())
    if (manifest["case_catalog_sha256"] != fingerprint(catalog)
        or manifest["protocol_sha256"] != fingerprint(protocol)
        or manifest["provisional_sha256"] != file_sha256(draft / "provisional.sqlite")):
        raise ValueError("Provisional case artifacts do not match their manifest")
    return manifest


def _round_robin(strata: dict, limit: int):
    queues = [deque(sorted(strata[key])) for key in sorted(strata)]
    selected = []
    while queues and len(selected) < limit:
        for queue in queues:
            selected.append(queue.popleft())
            if len(selected) == limit:
                break
        queues = [queue for queue in queues if queue]
    return selected


def _raw_view(repository: EvidenceRepository, record_id: str) -> dict:
    record = repository.read_raw(record_id)
    observation = repository.get_anchor(record_id)
    return {"record_id": record_id, "detector": observation.detector,
            "locator": asdict(record.locator), "raw_text": record.payload.decode("utf-8")}


def _packet(repository, protocol, case, kind, identity, members, published_reference=None):
    packet_id = sample_key(protocol, kind, case.scenario_id, case.case_id, identity)
    packet = {
        "packet_id": packet_id, "case_id": case.case_id,
        "kind": "group" if kind in {"distractor-fit", "distractor-reserve"} else kind,
        "anchor_record_id": case.anchor_record_id,
        "records": [_raw_view(repository, member["records"][0]["record_id"]) for member in members],
    }
    if published_reference is not None:
        packet["published_reference"] = published_reference
    return packet, {"case_id": case.case_id, "kind": kind, "unit_id": identity, "members": members}


def _record_members(record_id: str) -> list:
    return [{"records": [{"record_id": record_id}]}]


def _positive_samples(database, cases, protocol):
    chosen = {}
    for case_id, record_id, detector in database.execute("""
        SELECT min(case_id), record_id, detector FROM strict_records GROUP BY record_id, detector
        """):
        scenario = cases[case_id].scenario_id
        key = sample_key(protocol, "positive-audit", scenario, case_id, record_id), record_id
        stratum = (scenario, detector)
        if stratum not in chosen or key < chosen[stratum][0]:
            chosen[stratum] = (key, case_id, record_id)
    return [(case_id, record_id) for _, case_id, record_id in sorted(chosen.values())]


def _base_samples(database, case, protocol):
    strata = defaultdict(list)
    for group, detector, identity, time, members in database.execute("""
        SELECT group_id, detector, identity_stratum, time_stratum, members_json
        FROM distractor_groups WHERE case_id = ?
        """, (case.case_id,)):
        key = sample_key(protocol, "distractor-fit", case.scenario_id, case.case_id, group)
        strata[detector, identity, time].append((key, group, members))
    return [(group, json.loads(members)) for _, group, members in _round_robin(strata, protocol["distractor_cap"])]


def _write_packet_set(output, stage, protocol, manifest, packets, index, anchors, binding=None):
    if output.exists():
        raise FileExistsError(f"Review destination already exists: {output}")
    output.mkdir(mode=0o700, parents=True)
    public = {
        "schema_version": SCHEMA_VERSION, "rubric_version": protocol["rubric_version"],
        "case_anchors": anchors, "packets": sorted(packets, key=lambda packet: packet["packet_id"]),
    }
    packet_sha256 = fingerprint(public)
    template = {
        "schema_version": SCHEMA_VERSION, "rubric_version": protocol["rubric_version"],
        "packet_set_sha256": packet_sha256, "reviewer": None, "reviewed_at": None,
        "decisions": [{"packet_id": packet["packet_id"], "records": [
            {"record_id": record["record_id"], "judgment": None, "reason": None, "supporting_record_ids": []}
            for record in packet["records"]]} for packet in public["packets"]],
    }
    write_json(output / "packets.json", public)
    write_json(output / "review-template.json", template)
    private = {
        "schema_version": SCHEMA_VERSION, "stage": stage, "snapshot_id": manifest["snapshot_id"],
        "draft_case_sha256": manifest["case_catalog_sha256"], "protocol_sha256": manifest["protocol_sha256"],
        "packet_set_sha256": packet_sha256, "packet_count": len(packets), "index": index,
        **(binding or {}),
    }
    write_json(output / "index.private.json", private)
    return {key: value for key, value in private.items() if key != "index"}


def prepare_base_review(snapshot: Path, draft: Path, protocol: dict, output: Path) -> dict:
    manifest = verified_draft(draft, protocol)
    repository = EvidenceRepository(snapshot)
    if repository.snapshot_id != manifest["snapshot_id"]:
        raise ValueError("Case draft belongs to another snapshot")
    cases = load_cases(draft / "cases.json")
    packets = []
    index = {}
    anchors = {}

    def append(case, kind, identity, members, published=None):
        packet, metadata = _packet(repository, protocol, case, kind, identity, members, published)
        packets.append(packet)
        index[packet["packet_id"]] = metadata

    uri = (draft.resolve() / "provisional.sqlite").as_uri()
    with closing(sqlite3.connect(uri + "?mode=ro&immutable=1", uri=True)) as database:
        for case in cases.values():
            info = manifest["cases"][case.case_id]
            anchors[case.case_id] = _raw_view(repository, case.anchor_record_id)
            append(case, "anchor", case.anchor_record_id, _record_members(case.anchor_record_id), info["anchor_phase"])
            for identity, members in _base_samples(database, case, protocol):
                append(case, "distractor-fit", identity, members)
        for case_id, record_id in _positive_samples(database, cases, protocol):
            phase_name, start, end = database.execute("""
                SELECT phase_name, phase_start, phase_end FROM strict_records WHERE case_id = ? AND record_id = ?
                """, (case_id, record_id)).fetchone()
            append(cases[case_id], "positive-audit", record_id, _record_members(record_id),
                   {"name": phase_name, "start": start, "end": end})
    return _write_packet_set(output, "pre-fit", protocol, manifest, packets, index, anchors)


def _reserve_cue(scenario, signature, raw, labels):
    description = raw.get("rule", {}).get("description")
    if signature == "W-Sys-Cav" and labels == {"-"}:
        log = raw.get("full_log", "")
        if (description == "ClamAV database update" and re.search(r"\bfreshclam\[\d+\]:", log)
            and "ClamAV update process started" in log):
            return "clamav_update"
    if signature == "S-Flw-Apt" and labels == {"-"}:
        http = raw.get("data", {}).get("http", {})
        if (http.get("hostname") == "security.ubuntu.com" and "apt" in http.get("http_user_agent", "").lower()
            and http.get("http_method") == "GET" and http.get("url", "").startswith("/ubuntu/")):
            return "ubuntu_package_request"
    if scenario == "harrison" and signature == "S-Dns-Qry3" and labels == {"dnsteal"}:
        queries = raw.get("data", {}).get("dns", {}).get("query", [])
        if (len(queries) == 1 and queries[0].get("rrname", "").endswith(".biz")
            and description == "Suricata: Alert - ET INFO Observed DNS Query to .biz TLD"):
            return "documented_other_case"
    return None


def prepare_reserve_review(snapshot: Path, draft: Path, protocol: dict, output: Path,
                           base_packets: Path, base_check: Path) -> dict:
    manifest = verified_draft(draft, protocol)
    _, base = _read_packet_set(base_packets)
    check = json.loads(base_check.read_bytes())
    if (base["stage"] != "pre-fit" or check["case_catalog_sha256"] != manifest["case_catalog_sha256"]
        or base["draft_case_sha256"] != manifest["case_catalog_sha256"]
        or check["protocol_sha256"] != fingerprint(protocol)
        or not any(blocker.get("reserve_available") for blocker in check["blockers"])):
        raise ValueError("Reserve requires a confirmed base review and a matching failed fit floor")
    repository = EvidenceRepository(snapshot)
    if repository.snapshot_id != manifest["snapshot_id"]:
        raise ValueError("Case draft belongs to another snapshot")
    cases = load_cases(draft / "cases.json")
    used = {packet["unit_id"] for packet in base["index"].values() if packet["kind"] == "distractor-fit"}
    examined = used.copy()
    strata = defaultdict(lambda: defaultdict(list))
    packets, index, anchors = [], {}, {}
    uri = (draft.resolve() / "provisional.sqlite").as_uri()
    with closing(sqlite3.connect(uri + "?mode=ro&immutable=1", uri=True)) as database:
        rows = database.execute("""
            SELECT case_id, group_id, signature, members_json FROM distractor_groups
            WHERE signature IN ('W-Sys-Cav', 'S-Flw-Apt', 'S-Dns-Qry3') ORDER BY case_id, group_id
            """)
        for case_id, identity, signature, encoded in rows:
            if identity in examined:
                continue
            examined.add(identity)
            case = cases[case_id]
            members = json.loads(encoded)
            cues = {_reserve_cue(case.scenario_id, signature,
                                 json.loads(repository.read_raw(item["records"][0]["record_id"]).payload),
                                 {row["event_label"] for row in item["records"]}) for item in members}
            if len(cues) == 1 and None not in cues:
                cue = cues.pop()
                rank = sample_key(protocol, "distractor-reserve", case.scenario_id, case_id, identity)
                strata[case.scenario_id][cue].append((rank, identity, case_id, cue, members))
    for scenario in sorted(strata):
        for _, identity, case_id, cue, members in _round_robin(strata[scenario], protocol["reserve_cap_per_scenario"]):
            case = cases[case_id]
            if case_id not in anchors:
                anchors[case_id] = _raw_view(repository, case.anchor_record_id)
            packet, metadata = _packet(repository, protocol, case, "distractor-reserve", identity, members)
            packets.append(packet)
            index[packet["packet_id"]] = metadata | {"screened_evidence_type": cue}
    return _write_packet_set(output, "pre-fit-reserve", protocol, manifest, packets, index, anchors)


def _read_packet_set(directory: Path) -> tuple[dict, dict]:
    public = json.loads((directory / "packets.json").read_bytes())
    private = json.loads((directory / "index.private.json").read_bytes())
    if private["packet_set_sha256"] != fingerprint(public) or set(private["index"]) != {
        packet["packet_id"] for packet in public["packets"]
    }:
        raise ValueError("Review packets do not match their private index")
    return public, private


def prepare_repeat_review(first: Path, protocol: dict, output: Path) -> dict:
    public, private = _read_packet_set(first)
    if private["stage"] not in {"pre-fit", "pre-fit-reserve", "output-only"} or private["protocol_sha256"] != fingerprint(protocol):
        raise ValueError("Repeat review requires the corresponding first-pass packet set")
    groups = {key: item for key, item in private["index"].items()
              if item["kind"] in {"distractor-fit", "distractor-reserve", "output-review"}}
    batch = sorted(groups, key=lambda key: (sample_key(
        protocol, "review-repeat", groups[key]["case_id"].rsplit("-", 1)[0], groups[key]["case_id"], groups[key]["unit_id"],
    ), key))[:math.ceil(len(groups) * protocol["repeat_fraction"])]
    packet_map = {item["packet_id"]: item for item in public["packets"]}
    packets = []
    index = {}
    for original in batch:
        packet_id = fingerprint(["review-repeat", original])
        packets.append(packet_map[original] | {"packet_id": packet_id})
        index[packet_id] = groups[original] | {"original_packet_id": original}
    manifest = {"snapshot_id": private["snapshot_id"], "case_catalog_sha256": private["draft_case_sha256"],
                "protocol_sha256": private["protocol_sha256"]}
    anchors = {case_id: public["case_anchors"][case_id] for case_id in {item["case_id"] for item in packets}}
    binding = {key: private[key] for key in ("prediction_sha256", "assessment_sha256") if key in private}
    return _write_packet_set(output, private["stage"] + "-repeat", protocol, manifest, packets, index, anchors, binding)


def _reviewed_at(value: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError("Review time must be an ISO 8601 timestamp with an offset")
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("Review time must include a timezone offset")
    return parsed


def import_review(snapshot: Path, packet_dir: Path, review_file: Path, protocol: dict,
                  output: Path, initial: Path | None = None, *, interval_waiver: str | None = None) -> dict:
    public, private = _read_packet_set(packet_dir)
    if output.exists():
        raise FileExistsError(f"Review result already exists: {output}")
    if private["protocol_sha256"] != fingerprint(protocol):
        raise ValueError("Review packet protocol mismatch")
    submitted = json.loads(review_file.read_bytes())
    require_schema_version(submitted["schema_version"])
    if submitted["packet_set_sha256"] != private["packet_set_sha256"] or submitted["rubric_version"] != protocol["rubric_version"]:
        raise ValueError("Review submission does not match its packet set and rubric")
    reviewer = submitted["reviewer"]
    if not isinstance(reviewer, str) or not reviewer.strip():
        raise ValueError("A named reviewer is required")
    time = _reviewed_at(submitted["reviewed_at"])
    if time > datetime.now(timezone.utc):
        raise ValueError("Review time is in the future")
    repository = EvidenceRepository(snapshot)
    if repository.snapshot_id != private["snapshot_id"]:
        raise ValueError("Review packets belong to a different snapshot")
    packets = {packet["packet_id"]: packet for packet in public["packets"]}
    submitted_packets = {item["packet_id"]: item["records"] for item in submitted["decisions"]}
    if len(submitted_packets) != len(submitted["decisions"]) or submitted_packets.keys() != packets.keys():
        raise ValueError("Review must contain one decision per assigned packet")

    agreement = None
    previous_packets = {}
    if interval_waiver is not None and private["stage"] not in INTERVAL_WAIVER_STAGES.get(interval_waiver, ()):
        raise ValueError(f"Interval waiver {interval_waiver} does not apply to {private['stage']}")
    if private["stage"].endswith("-repeat"):
        if initial is None:
            raise ValueError("Repeat review requires the initial imported judgment file")
        previous = json.loads(initial.read_bytes())
        if (previous["stage"] + "-repeat" != private["stage"]
            or previous["draft_case_sha256"] != private["draft_case_sha256"]
            or previous["protocol_sha256"] != private["protocol_sha256"]
            or any(private.get(key) != previous.get(key) for key in ("prediction_sha256", "assessment_sha256"))):
            raise ValueError("Repeat review does not match the initial import")
        previous_time = _reviewed_at(previous["reviewed_at"])
        if time < previous_time:
            raise ValueError("Repeat review time precedes the initial review")
        same_reviewer = previous["reviewer"].strip().casefold() == reviewer.strip().casefold()
        elapsed = time - previous_time
        interval_hours = protocol["repeat_interval_hours"]
        early_same_reviewer = same_reviewer and elapsed < timedelta(hours=interval_hours)
        if early_same_reviewer and interval_waiver is None:
            raise ValueError(f"Same-reviewer re-review requires the approved {interval_hours}-hour interval")
        if interval_waiver is not None and not early_same_reviewer:
            raise ValueError("The interval waiver applies only to an early repeat by the same reviewer")
        agreement = {"mode": "intra_review" if same_reviewer else "independent", "matrix": {
            first: dict.fromkeys(JUDGMENTS, 0) for first in JUDGMENTS}, "agreed": 0, "total": 0}
        if interval_waiver is not None:
            agreement["interval_waiver"] = {"decision": interval_waiver, "required_hours": interval_hours,
                                             "elapsed_seconds": elapsed.total_seconds()}
        previous_packets = previous["judgments"]
    judgments = {}
    for packet_id, records in submitted_packets.items():
        packet = packets[packet_id]
        expected_ids = {item["record_id"] for item in packet["records"]}
        by_record = {item["record_id"]: item for item in records}
        if len(by_record) != len(records) or by_record.keys() != expected_ids:
            raise ValueError(f"Review records do not match packet {packet_id}")
        judgments[packet_id] = {}
        for record_id, item in by_record.items():
            judgment, reason, support = item["judgment"], item["reason"], item["supporting_record_ids"]
            if judgment not in JUDGMENTS or not isinstance(reason, str) or not reason.strip() or (
                not isinstance(support, list) or (judgment != "unknown" and not support)
            ):
                raise ValueError(f"Incomplete decision for {record_id}")
            for supporting_id in support:
                if repository.get_anchor(supporting_id).scenario_id != packet["case_id"].rsplit("-", 1)[0]:
                    raise ValueError("Supporting source belongs to another scenario")
                repository.read_raw(supporting_id)
            judgments[packet_id][record_id] = {"judgment": judgment, "reason": reason.strip(),
                                                "supporting_record_ids": support}
            if agreement is not None:
                first = previous_packets[private["index"][packet_id]["original_packet_id"]][record_id]["judgment"]
                agreement["matrix"][first][judgment] += 1
                agreement["agreed"] += first == judgment
                agreement["total"] += 1
    if agreement is not None:
        agreement["raw_agreement"] = agreement["agreed"] / agreement["total"] if agreement["total"] else None
    result = {key: private[key] for key in ("schema_version", "stage", "snapshot_id", "draft_case_sha256",
                                           "protocol_sha256", "packet_set_sha256")}
    result |= {key: private[key] for key in ("prediction_sha256", "assessment_sha256") if key in private}
    result |= {"reviewer": reviewer.strip(), "reviewed_at": time.isoformat(), "judgments": judgments,
               "agreement": agreement}
    write_json(output, result)
    return {key: value for key, value in result.items() if key != "judgments"} | {"packet_count": len(judgments)}
