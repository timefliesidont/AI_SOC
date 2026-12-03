"""Gate supervised fitting on the approved case, review and coverage evidence."""

import json
import sqlite3
from collections import defaultdict
from contextlib import closing
from heapq import heappush, heapreplace
from pathlib import Path

from ai_soc.artifacts import write_json
from ai_soc.contracts import GROUP_POLICY, RECORD_POLICY, SCHEMA_VERSION, file_sha256, fingerprint
from ai_soc.evidence import EvidenceRepository
from ai_soc.replay import load_cases, unit_id
from ai_soc.research.folds import check_partitions
from ai_soc.research.references import sample_key
from ai_soc.research.review import _read_packet_set, _round_robin, verified_draft


def _checked_submission(packet_dir, review_file, draft, protocol):
    _, packet_index = _read_packet_set(packet_dir)
    review = json.loads(review_file.read_bytes())
    for key in ("stage", "snapshot_id", "draft_case_sha256", "protocol_sha256", "packet_set_sha256"):
        if review[key] != packet_index[key]:
            raise ValueError(f"Review import and packet manifest differ on {key}")
    if review["draft_case_sha256"] != draft["case_catalog_sha256"] or review["protocol_sha256"] != fingerprint(protocol):
        raise ValueError("Review import belongs to another case draft or rubric")
    if review["judgments"].keys() != packet_index["index"].keys():
        raise ValueError("Review import is missing assigned packets")
    return packet_index, review


def _review_layer(packet_dir, review_file, repeat_dir, repeat_file, draft, protocol):
    index, original = _checked_submission(packet_dir, review_file, draft, protocol)
    repeat_index, repeat = _checked_submission(repeat_dir, repeat_file, draft, protocol)
    if repeat["stage"] != original["stage"] + "-repeat" or repeat["agreement"] is None:
        raise ValueError("Missing matching initial and repeat reviews")
    judgments = {packet_id: {record_id: detail["judgment"] for record_id, detail in results.items()}
                 for packet_id, results in original["judgments"].items()}
    for packet_id, results in repeat["judgments"].items():
        original_id = repeat_index["index"][packet_id]["original_packet_id"]
        for record_id, result in results.items():
            if judgments[original_id][record_id] != result["judgment"]:
                judgments[original_id][record_id] = "unknown"
    return [(index["index"][packet_id], results) for packet_id, results in judgments.items()]


def _reference_gate(inventory, scenarios):
    failures = []
    for scenario in scenarios:
        cases = [item for key, item in inventory.items() if key.rsplit("-", 1)[0] == scenario]
        if not any(c["record_reference_count"] and c["group_reference_count"] for c in cases) or not any(
            len(c["group_reference_phase_occurrences"]) >= 2 and len(c["group_reference_by_detector"]) >= 2 for c in cases
        ):
            failures.append(scenario)
    return failures


def _positive_units(database, case, policy, quarantined, protocol):
    grouped = policy == GROUP_POLICY
    rows = database.execute("""
        SELECT record_id, group_id, detector, phase_name, phase_start, phase_end, in_group_reference
        FROM strict_records WHERE case_id = ? ORDER BY phase_start, phase_end, phase_name, record_id
        """, (case.case_id,))
    limit = protocol["positive_cap_per_case"]
    strata = defaultdict(list)
    visited = set()
    for record_id, group_id, detector, phase, start, end, in_group in rows:
        identity = group_id if grouped else record_id
        if identity in quarantined or (grouped and not in_group) or identity in visited:
            continue
        if grouped:
            visited.add(identity)
        rank = int(sample_key(protocol, "fit-positive", case.scenario_id, case.case_id, identity), 16)
        heap = strata[start, end, phase, detector]
        entry = (-rank, identity)
        if len(heap) < limit:
            heappush(heap, entry)
        elif entry > heap[0]:
            heapreplace(heap, entry)
    ranked = {stratum: [(-negative_rank, identity) for negative_rank, identity in heap]
              for stratum, heap in strata.items()}
    return [(identity, 1) for _, identity in _round_robin(ranked, limit)]


def _negative_units(layers, quarantined):
    examples = {GROUP_POLICY: defaultdict(list), RECORD_POLICY: defaultdict(list)}
    for packet, judgments in layers:
        if packet["kind"] not in {"distractor-fit", "distractor-reserve"}:
            continue
        all_unrelated = True
        case_id = packet["case_id"]
        for payload in packet["members"]:
            first, *aliases = payload["records"]
            resolved = judgments[first["record_id"]] == "unrelated"
            compatible = all((row["time_label"], row["event_label"]) == (first["time_label"], first["event_label"])
                             for row in aliases)
            all_unrelated &= resolved and compatible
            if resolved:
                for record in (payload["records"] if compatible else [first]):
                    if record["record_id"] not in quarantined[RECORD_POLICY]:
                        examples[RECORD_POLICY][case_id].append((record["record_id"], 0))
        if all_unrelated and packet["unit_id"] not in quarantined[GROUP_POLICY]:
            examples[GROUP_POLICY][case_id].append((packet["unit_id"], 0))
    return examples


def check_readiness(snapshot: Path, draft_dir: Path, protocol: dict, report_path: Path,
                    duplicate_dir: Path | None = None, initial: tuple | None = None,
                    reserve: tuple | None = None) -> dict:
    manifest = verified_draft(draft_dir, protocol)
    blockers = []
    failures = _reference_gate(manifest["cases"], protocol["scenarios"])
    if failures:
        blockers.append({"code": "reference_support", "scenarios": failures})
    if initial is None:
        blockers.append({"code": "missing_pre_fit_review_and_repeat"})
    if duplicate_dir is None:
        blockers.append({"code": "missing_duplicate_audit"})
    admitted = None
    initial_layers = []
    quarantine_manifest = None
    if initial is not None:
        initial_layers = _review_layer(*initial, manifest, protocol)
        for packet, decisions in initial_layers:
            if packet["kind"] in {"anchor", "positive-audit"} and set(decisions.values()) != {"relevant"}:
                blockers.append({"code": "unconfirmed_positive_or_anchor", "case_id": packet["case_id"],
                                 "unit_id": packet["unit_id"]})
    if not blockers:
        quarantine_manifest = json.loads((duplicate_dir / "manifest.json").read_bytes())
        duplicates = duplicate_dir.resolve() / "duplicates.sqlite"
        if (quarantine_manifest["snapshot_id"] != manifest["snapshot_id"]
            or quarantine_manifest["protocol_sha256"] != fingerprint(protocol)
            or quarantine_manifest["index_sha256"] != file_sha256(duplicates)):
            raise ValueError("Duplicate index does not match this corpus and evaluation plan")
        repository = EvidenceRepository(snapshot)
        if repository.snapshot_id != manifest["snapshot_id"]:
            raise ValueError("Snapshot does not match the provisional case inventory")
        quarantine = {RECORD_POLICY: set(), GROUP_POLICY: set()}
        with closing(sqlite3.connect(duplicates.as_uri() + "?mode=ro&immutable=1", uri=True)) as database:
            for record_id, in database.execute("SELECT record_id FROM quarantine"):
                identity = record_id.hex()
                quarantine[RECORD_POLICY].add(identity)
                quarantine[GROUP_POLICY].add(unit_id(repository.get_anchor(identity), GROUP_POLICY))
        layers = initial_layers + (_review_layer(*reserve, manifest, protocol) if reserve is not None else [])
        admitted = _negative_units(layers, quarantine)
        cases = load_cases(draft_dir / "cases.json")
        uri = (draft_dir.resolve() / "provisional.sqlite").as_uri()
        with closing(sqlite3.connect(uri + "?mode=ro&immutable=1", uri=True)) as database:
            for case in cases.values():
                for policy in protocol["review_unit_policies"]:
                    if case.anchor_record_id in quarantine[RECORD_POLICY]:
                        admitted[policy].pop(case.case_id, None)
                    else:
                        admitted[policy][case.case_id].extend(_positive_units(database, case, policy, quarantine[policy], protocol))
    report = check_partitions(protocol, manifest["cases"], admitted)
    if initial is not None and not blockers and not report["all_passed"]:
        blockers.append({"code": "fit_class_floor", "reserve_available": reserve is None and any(
            check["negative_units"] < protocol["min_distinct_fit_units_per_class"]
            or check["scenarios_with_both_classes"] < protocol["min_fit_scenarios_with_both_classes"]
            for check in report["checks"]
        )})
    if not report["all_passed"] and not blockers:
        blockers.append({"code": "fit_class_floor"})
    report |= {"snapshot_id": manifest["snapshot_id"], "case_catalog_sha256": manifest["case_catalog_sha256"],
               "protocol_sha256": manifest["protocol_sha256"], "status": "ready" if not blockers else "blocked",
               "blockers": blockers, "quarantine": quarantine_manifest,
               "initial_review_sha256": file_sha256(initial[1]) if initial else None,
               "initial_repeat_sha256": file_sha256(initial[3]) if initial else None,
               "reserve_review_sha256": file_sha256(reserve[1]) if reserve else None,
               "reserve_repeat_sha256": file_sha256(reserve[3]) if reserve else None}
    if not blockers:
        training = {"schema_version": SCHEMA_VERSION, "case_catalog_sha256": manifest["case_catalog_sha256"],
                    "examples": admitted}
        report["fit_examples_sha256"] = fingerprint(training)
        write_json(report_path.with_name("fit-examples.private.json"), training)
    write_json(report_path, report)
    return report
