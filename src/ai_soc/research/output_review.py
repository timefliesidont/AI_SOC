"""Blinded E6 adjudication restricted to the locked primary output pool."""

import sqlite3
from collections import Counter
from contextlib import closing
from math import ceil

from ai_soc.artifacts import stage_directory, write_json
from ai_soc.contracts import GROUP_POLICY, SCHEMA_VERSION, file_sha256, fingerprint
from ai_soc.ranking import CONTEXT
from ai_soc.replay import CasePreset
from ai_soc.research.predictions import FrozenPredictions, condition_key, read_json, seal, verify_seal
from ai_soc.research.references import offline_snapshot, sample_key
from ai_soc.research.review import _packet, _raw_view, _read_packet_set, _write_packet_set, verified_draft
from ai_soc.research.support import _review_layer


def _prior_group_judgments(reviews, draft, protocol):
    prior = {}
    for paths in reviews:
        for packet, decisions in _review_layer(*paths, draft, protocol):
            if packet["kind"] not in {"distractor-fit", "distractor-reserve"}:
                continue
            labels = {member["records"][0]["record_id"]: decisions[member["records"][0]["record_id"]]
                      for member in packet["members"]}
            flags = set(labels.values())
            status = ("relevant" if "relevant" in flags else
                      "unrelated" if flags == {"unrelated"} and all(
                          len({(record["event_label"], record["time_label"]) for record in member["records"]}) == 1
                          for member in packet["members"]) else "unknown")
            prior[packet["case_id"], packet["unit_id"]] = (status, {"unrelated", "relevant"} <= flags, labels)
    return prior


def _review_members(members):
    # Members are already sorted by record ID. Retain the earliest locator per raw digest.
    payloads = {}
    for source in members:
        digest = source["locator"]["raw_line_sha256"]
        payloads.setdefault(digest, {"sha256": digest, "records": []})["records"].append(
            {"record_id": source["record_id"]}
        )
    return list(payloads.values())


def _read_assessment(predict, assessment):
    result = read_json(assessment)
    verify_seal(result, "assessment_sha256")
    if (result["reference_sha256"], result["prediction_stable_sha256"]) != (
        predict.plan["reference_sha256"], predict.manifest["stable_sha256"]
    ):
        raise ValueError("Documented reference assessment does not match the locked predictions")
    return result


def prepare_output_review(snapshot, draft, protocol, root, assessment, reviews, output):
    predictions = FrozenPredictions(root)
    predictions.verified()
    scored = _read_assessment(predictions, assessment)
    manifest = verified_draft(draft, protocol)
    if file_sha256(draft / "manifest.json") != predictions.plan["case_manifest_sha256"]:
        raise ValueError("Output review case manifest differs from the frozen matrix")
    prior = _prior_group_judgments(reviews, manifest, protocol)
    packets, packet_index, anchors, pool, cells = [], {}, {}, {}, []
    uri = (draft.resolve() / "provisional.sqlite").as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(uri, uri=True)) as database, offline_snapshot(snapshot) as (repository, published):
        if repository.snapshot_id != predictions.plan["snapshot_id"]:
            raise ValueError("Output review snapshot differs from the frozen matrix")
        for batch in predictions.plan["batches"]:
            case = CasePreset(**batch["case"])
            if case.review_unit_policy_id != GROUP_POLICY:
                continue
            reference = {row[0] for row in database.execute("""
                SELECT DISTINCT group_id FROM strict_records WHERE case_id = ? AND in_group_reference = 1
            """, (case.case_id,))}
            units = {}
            for detector in predictions.plan["conditions"]:
                for method in ("host_time", CONTEXT):
                    run = predictions.load(case, detector, method)
                    ranked = run["ranked"][:predictions.plan["primary_budget"]]
                    cells.append({"case_id": case.case_id, "scenario_id": case.scenario_id,
                                  "condition": condition_key(detector), "method": method,
                                  "units": [row["unit_id"] for row in ranked]})
                    for row in ranked:
                        unit = units.setdefault(row["unit_id"], {"best_rank": row["rank"], "members": row["members"]})
                        if unit["members"] != row["members"]:
                            raise ValueError("One output group has inconsistent member provenance across runs")
                        unit["best_rank"] = min(unit["best_rank"], row["rank"])
            unknown = {True: [], False: []}
            local = {}
            for identity, unit in sorted(units.items()):
                status, mixed, labels = prior.get((case.case_id, identity), ("unknown", False, {}))
                if identity in reference:
                    local[identity] = {"label": "relevant", "origin": "documented", "mixed": mixed or status == "unrelated"}
                else:
                    local[identity] = {"label": status, "origin": "prior_review" if status != "unknown" else "unresolved",
                                       "mixed": mixed}
                if local[identity]["label"] == "unknown":
                    rank = sample_key(protocol, "output-review", case.scenario_id, case.case_id, identity)
                    unknown[unit["best_rank"] <= 5].append((rank, identity, labels))
            for stratum in unknown.values():
                for _, identity, prior_labels in sorted(stratum)[:6]:
                    members = _review_members(units[identity]["members"])
                    inspected = members[:protocol["distinct_payload_cap"]]
                    public, private = _packet(repository, protocol, case, "output-review", identity, inspected)
                    packet_id = public["packet_id"]
                    compatible = {}
                    for member in inspected:
                        rows = [published.execute(
                            "SELECT event_label, time_label FROM source_labels WHERE record_id = ?",
                            (record["record_id"],),
                        ).fetchone() for record in member["records"]]
                        if None in rows:
                            raise ValueError("Missing published label identity for an output member")
                        compatible[member["records"][0]["record_id"]] = len(set(rows)) == 1
                    private.update(distinct_payload_count=len(members), prior_labels=prior_labels,
                                   compatible_aliases=compatible)
                    packets.append(public)
                    packet_index[packet_id] = private
                    local[identity] |= {"origin": "sampled", "packet_id": packet_id, "distinct_payloads": len(members)}
            pool[case.case_id] = local
            if any(item["origin"] == "sampled" for item in local.values()):
                anchors[case.case_id] = _raw_view(repository, case.anchor_record_id)
    binding = {"prediction_sha256": predictions.manifest["prediction_sha256"], "assessment_sha256": scored["assessment_sha256"]}
    with stage_directory(output) as stage:
        manifest_out = _write_packet_set(stage / "review", "output-only", protocol, manifest, packets, packet_index, anchors, binding)
        coverage = Counter(item["origin"] for local in pool.values() for item in local.values())
        write_json(stage / "pool.private.json", seal({
            "schema_version": SCHEMA_VERSION, "packet_set_sha256": manifest_out["packet_set_sha256"], **binding,
            "cells": cells, "pool": pool, "coverage": dict(coverage),
        }, "pool_sha256"))
    return {"packets": len(packets), "payloads": sum(len(packet["records"]) for packet in packets),
            "coverage": dict(coverage), "cells": len(cells), **binding}


def output_bounds(packet_root, initial_dir, initial, repeat_dir, repeat, assessment, protocol, output):
    pool = read_json(packet_root / "pool.private.json")
    verify_seal(pool, "pool_sha256")
    scored = read_json(assessment)
    verify_seal(scored, "assessment_sha256")
    if pool["assessment_sha256"] != scored["assessment_sha256"]:
        raise ValueError("Output review belongs to another documented reference assessment")
    _, first_index = _read_packet_set(initial_dir)
    _, repeat_index = _read_packet_set(repeat_dir)
    for index in (first_index, repeat_index):
        if any(index.get(key) != pool[key] for key in ("prediction_sha256", "assessment_sha256")):
            raise ValueError("Output packet set belongs to another prediction freeze")
    if first_index["packet_set_sha256"] != pool["packet_set_sha256"]:
        raise ValueError("Initial output review does not cover the locked draw")
    original = read_json(initial)
    repeated = read_json(repeat)
    expected_repeat = len(first_index["index"]) * protocol["repeat_fraction"]
    if len(repeat_index["index"]) != ceil(expected_repeat):
        raise ValueError("Output repeat set does not cover the prescribed sample")
    layer = _review_layer(initial_dir, initial, repeat_dir, repeat, {
        "case_catalog_sha256": first_index["draft_case_sha256"],
    }, protocol)
    for packet, decisions in layer:
        key, identity = packet["case_id"], packet["unit_id"]
        flags = set()
        for record_id, current in decisions.items():
            prior = packet["prior_labels"].get(record_id, "unknown")
            if (prior != "unknown" and prior != current) or (
                current == "unrelated" and not packet["compatible_aliases"][record_id]
            ):
                current = "unknown"
            flags.add(current)
        row = pool["pool"][key][identity]
        complete = len(decisions) == packet["distinct_payload_count"]
        row["label"] = ("relevant" if "relevant" in flags else
                        "unrelated" if complete and flags == {"unrelated"} else "unknown")
        row["mixed"] = {"relevant", "unrelated"} <= flags
    outcomes = []
    unrelated = set()
    for cell in pool["cells"]:
        inventory = pool["pool"][cell["case_id"]]
        counts = Counter(inventory[identity]["label"] for identity in cell["units"])
        unrelated.update((cell["case_id"], cell["scenario_id"], identity)
                         for identity in cell["units"] if inventory[identity]["label"] == "unrelated")
        m = len(cell["units"])
        p, n, u = (counts[label] for label in ("relevant", "unrelated", "unknown"))
        outcomes.append({key: value for key, value in cell.items() if key != "units"} | {
            "returned": m, "relevant": p, "unrelated": n, "unknown": u,
            "judged_share": (p + n) / m if m else None,
            "precision_lower_bound": p / m if m else None, "precision_upper_bound": (p + u) / m if m else None,
            "mixed": sum(inventory[identity]["mixed"] for identity in cell["units"]),
        })
    scenario_count = len({scenario for _, scenario, _ in unrelated})
    report = seal({
        "schema_version": SCHEMA_VERSION, "assessment_sha256": scored["assessment_sha256"],
        "initial_review_sha256": file_sha256(initial), "repeat_review_sha256": file_sha256(repeat),
        "initial_reviewer": original["reviewer"], "repeat_reviewer": repeated["reviewer"],
        "agreement": repeated["agreement"], "cells": outcomes, "coverage": pool["coverage"],
        "distinct_unrelated_case_units": len(unrelated), "scenarios_with_unrelated": scenario_count,
        "unrelated_comparison_allowed": len(unrelated) >= 16 and scenario_count >= 4,
    }, "output_assessment_sha256")
    write_json(output, report)
    return report
