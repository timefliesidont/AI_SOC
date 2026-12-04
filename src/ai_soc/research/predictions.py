"""Freeze the E1–E5 replay matrix using observation-only inputs."""

import json
import platform
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path
from time import perf_counter

from ai_soc.artifacts import stage_directory, write_json
from ai_soc.contracts import GROUP_POLICY, RECORD_POLICY, SCHEMA_VERSION, file_sha256, fingerprint
from ai_soc.evidence import DETECTORS, EvidenceRepository
from ai_soc.model_registry import registered_scorer
from ai_soc.ranking import ABLATION, CONTEXT, SIGNATURE, SignatureScorer
from ai_soc.replay import ALL_ARCHIVED, WITHHOLD_DETECTOR, CasePreset, ReplayEngine, ReplayRequest, load_cases, unit_id

METHODS = {
    GROUP_POLICY: ("host_time", CONTEXT, "time_only", SIGNATURE, ABLATION),
    RECORD_POLICY: ("host_time", CONTEXT),
}


def read_json(path):
    return json.loads(path.read_bytes())


def seal(payload, field):
    return payload | {field: fingerprint(payload)}


def verify_seal(payload, field):
    actual = fingerprint({key: value for key, value in payload.items() if key != field})
    if payload[field] != actual or payload["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"Invalid frozen {field}")


def stable_run(run):
    return {key: value for key, value in run.items() if key not in {"run_id", "elapsed_s"}}


def condition_key(detector):
    return detector if detector is not None else ALL_ARCHIVED


def _models(models, case, case_catalog_digest, protocol_digest):
    fold = models / f"holdout-{case.scenario_id}" / case.review_unit_policy_id
    scorers = {}
    for method in METHODS[case.review_unit_policy_id]:
        if method in {"host_time", "time_only", SIGNATURE}:
            continue
        refit = fold / method / "refit"
        prep = read_json(refit / "preparation.local.json")
        if (prep["case_catalog_sha256"], prep["protocol_sha256"]) != (case_catalog_digest, protocol_digest):
            raise ValueError("Registered refit input digests differ from the frozen plan")
        scorers[method] = registered_scorer(models, case, method)
        if method == CONTEXT and case.review_unit_policy_id == GROUP_POLICY:
            table = read_json(refit / "signature.local.json")
            verify_seal(table, "artifact_id")
            if table["bundle_id"] != prep["bundle_id"]:
                raise ValueError("Signature table was fitted on a different bundle")
            entries = {(detector, signature): value for detector, signature, value in table["scores"]}
            if (len(entries) != len(table["scores"]) or not 0 <= table["prior"] <= 1
                or not all(detector in DETECTORS and signature and 0 <= value <= 1
                           for (detector, signature), value in entries.items())):
                raise ValueError("Invalid signature propensity table")
            scorers[SIGNATURE] = SignatureScorer(table["artifact_id"], case.snapshot_id, table["prior"], entries)
    return scorers


def plan_predictions(draft, protocol, models, output):
    manifest = read_json(draft / "manifest.json")
    catalog = read_json(draft / "cases.json")
    catalog_digest, protocol_digest = fingerprint(catalog), fingerprint(protocol)
    if (catalog_digest, protocol_digest) != (manifest["case_catalog_sha256"], manifest["protocol_sha256"]):
        raise ValueError("Frozen case catalog or protocol digest mismatch")
    if protocol["budgets"] != [5, 10, 20, 50] or set(protocol["detectors"]) != DETECTORS:
        raise ValueError("Budget and detector coverage must match the approved matrix")
    cases = load_cases(draft / "cases.json")
    if manifest["missing_strata"] or set(cases) != set(manifest["cases"]) or {
        (case.scenario_id, case.case_id.rsplit("-", 1)[-1]) for case in cases.values()
    } != {(scenario, label) for scenario in protocol["scenarios"] for label in protocol["anchor_strata"]}:
        raise ValueError("Expected every frozen scenario and anchor stratum")
    batches = []
    for _, case in sorted(cases.items()):
        for policy, methods in METHODS.items():
            replay_case = replace(case, review_unit_policy_id=policy, budget_k=max(protocol["budgets"]))
            if replay_case.snapshot_id != manifest["snapshot_id"]:
                raise ValueError("Case snapshot differs from the case manifest")
            scorers = _models(models, replay_case, catalog_digest, protocol_digest)
            batches.append({"case": asdict(replay_case),
                            "methods": {name: scorers[name].artifact_id if name in scorers else None for name in methods}})
    plan = seal({
        "schema_version": SCHEMA_VERSION, "snapshot_id": manifest["snapshot_id"],
        "case_manifest_sha256": file_sha256(draft / "manifest.json"),
        "case_catalog_sha256": catalog_digest, "protocol_sha256": protocol_digest,
        "reference_sha256": manifest["provisional_sha256"],
        "budgets": protocol["budgets"], "primary_budget": protocol["primary_budget"],
        "conditions": [None, *protocol["detectors"]], "batches": batches,
        "expected_predictions": len(protocol["detectors"] + [None]) * sum(len(batch["methods"]) for batch in batches),
    }, "plan_sha256")
    write_json(output, plan)
    return plan


def _run_key(case, detector, method):
    return "--".join((case.case_id, case.review_unit_policy_id, condition_key(detector), method))


def predict(plan_path, snapshot, models, output):
    plan = read_json(plan_path)
    verify_seal(plan, "plan_sha256")
    repo = EvidenceRepository(snapshot)
    if repo.snapshot_id != plan["snapshot_id"]:
        raise ValueError("Prediction snapshot differs from the frozen plan")
    rows = {}
    started = perf_counter()
    with stage_directory(output) as stage:
        write_json(stage / "plan.json", plan)
        for batch in plan["batches"]:
            case = CasePreset(**batch["case"])
            scorers = _models(models, case, plan["case_catalog_sha256"], plan["protocol_sha256"])
            method_ids = {method: scorers[method].artifact_id if method in scorers else None
                          for method in METHODS[case.review_unit_policy_id]}
            if method_ids != batch["methods"]:
                raise ValueError("A registered scorer differs from the frozen plan")
            engine = ReplayEngine(repo)
            for detector in plan["conditions"]:
                condition = WITHHOLD_DETECTOR if detector else ALL_ARCHIVED
                requests = tuple(ReplayRequest(case, method, condition, detector) for method in method_ids)
                for run in engine.run_methods(requests, scorers):
                    key = _run_key(case, detector, run["method"])
                    relative = Path("runs") / f"{key}.json"
                    path = stage / relative
                    write_json(path, run)
                    rows[key] = {
                        "path": relative.as_posix(), "sha256": file_sha256(path),
                        "stable_sha256": fingerprint(stable_run(run)),
                        "candidate_membership_sha256": run["candidate_membership_sha256"],
                        "selected_count": run["selected_count"], "candidate_count": run["candidate_count"],
                    }
        if len(rows) != plan["expected_predictions"]:
            raise ValueError("Prediction matrix did not cover the planned cells")
        write_json(stage / "predictions.json", seal({
            "schema_version": SCHEMA_VERSION, "plan_sha256": plan["plan_sha256"],
            "environment": {"python": platform.python_version(), "platform": platform.platform()},
            "elapsed_s": perf_counter() - started, "cells": rows,
            "stable_sha256": fingerprint({key: value["stable_sha256"] for key, value in rows.items()}),
        }, "prediction_sha256"))
    return {"predictions": len(rows), "elapsed_s": perf_counter() - started, "output": str(output)}


class FrozenPredictions:
    def __init__(self, root):
        self.root = root
        self.plan = read_json(root / "plan.json")
        self.manifest = read_json(root / "predictions.json")
        verify_seal(self.plan, "plan_sha256")
        verify_seal(self.manifest, "prediction_sha256")
        if self.manifest["plan_sha256"] != self.plan["plan_sha256"]:
            raise ValueError("Prediction manifest belongs to a different plan")
        expected = {_run_key(CasePreset(**batch["case"]), detector, method)
                    for batch in self.plan["batches"] for detector in self.plan["conditions"] for method in batch["methods"]}
        cells = self.manifest["cells"]
        if set(cells) != expected or len(cells) != self.plan["expected_predictions"]:
            raise ValueError("Prediction manifest has absent or unexpected cells")
        if fingerprint({key: cell["stable_sha256"] for key, cell in cells.items()}) != self.manifest["stable_sha256"]:
            raise ValueError("Stable prediction digest mismatch")

    def load(self, case, detector, method):
        key = _run_key(case, detector, method)
        cell = self.manifest["cells"][key]
        if cell["path"] != f"runs/{key}.json":
            raise ValueError("Invalid prediction result path")
        path = self.root / cell["path"]
        if file_sha256(path) != cell["sha256"]:
            raise ValueError(f"Prediction file digest mismatch for {key}")
        run = read_json(path)
        if (fingerprint(stable_run(run)) != cell["stable_sha256"] or run["status"] != "success"
            or (run["case"], run["withheld_detector"], run["method"]) != (asdict(case), detector, method)
            or run["condition"] != (WITHHOLD_DETECTOR if detector else ALL_ARCHIVED)
            or any(run[field] != cell[field] for field in
                   ("candidate_membership_sha256", "selected_count", "candidate_count"))):
            raise ValueError(f"Prediction contract failed for {key}")
        return run

    def verified(self):
        verification = read_json(self.root / "verification.json")
        verify_seal(verification, "verification_sha256")
        if verification["prediction_sha256"] != self.manifest["prediction_sha256"]:
            raise ValueError("Verification does not match the frozen prediction files")
        return verification


def _verify_run(repo, case, detector, run, cache, counts):
    anchor = run["anchor"]
    anchor_id = case.anchor_record_id

    def cite(identity, locator):
        if identity not in cache:
            raw = repo.read_raw(identity)
            cache[identity] = (asdict(raw.locator), repo.get_anchor(identity))
        seen, obs = cache[identity]
        if seen != locator or obs.scenario_id != case.scenario_id or not case.window_start_s <= obs.event_time_s < case.window_end_s:
            raise ValueError(f"Source or case integrity failure in {case.case_id}")
        counts["citation_occurrences"] += 1
        return obs

    supplied = cite(anchor_id, anchor["locator"])
    if anchor["observation"] != asdict(supplied) or anchor["from_withheld_detector"] != (supplied.detector == detector):
        raise ValueError("Supplied anchor provenance mismatch")
    ranked = run["ranked"]
    identities = [row["unit_id"] for row in ranked]
    keys = [row["rank_key"] for row in ranked]
    if (len(ranked) != run["selected_count"] or len(ranked) != min(run["candidate_count"], case.budget_k)
        or len(set(identities)) != len(identities) or unit_id(supplied, case.review_unit_policy_id) in identities
        or keys != sorted(keys)):
        raise ValueError("Budget, rank or anchor-exclusion integrity failure")
    chronological = []
    for rank, entry in enumerate(ranked, 1):
        members = entry["members"]
        member_ids = [row["record_id"] for row in members]
        if (rank != entry["rank"] or not members or entry["member_count"] != len(member_ids)
            or member_ids != sorted(set(member_ids))):
            raise ValueError("Rank or member integrity failure")
        for index, member in enumerate(members):
            obs = cite(member["record_id"], member["locator"])
            if obs.detector == detector or unit_id(obs, case.review_unit_policy_id) != entry["unit_id"]:
                raise ValueError("Selected record is in the wrong review unit or detector condition")
            if index == 0 and (entry["observation"] != asdict(obs) or entry["locator"] != member["locator"]):
                raise ValueError("Selected representative does not match its member")
        chronological.append((entry["observation"]["event_time_s"], rank, entry["unit_id"]))
    if run["timeline"] != [rank for _, rank, _ in sorted(chronological)]:
        raise ValueError("Timeline integrity failure")
    times = [chronological[rank - 1][0] for rank in run["timeline"]]
    counts["adjacent_timestamp_ties"] += sum(a == b for a, b in zip(times, times[1:]))


def verify_predictions(root, snapshot, compare=None):
    predictions = FrozenPredictions(root)
    if compare is not None:
        repeat = FrozenPredictions(compare)
        if (repeat.plan != predictions.plan or
            repeat.manifest["stable_sha256"] != predictions.manifest["stable_sha256"]):
            raise ValueError("Prediction ranks or provenance differ between reproductions")
    repo = EvidenceRepository(snapshot)
    if repo.snapshot_id != predictions.plan["snapshot_id"]:
        raise ValueError("Verification snapshot differs from the frozen plan")
    counts = Counter({"citation_occurrences": 0, "adjacent_timestamp_ties": 0})
    for batch in predictions.plan["batches"]:
        case = CasePreset(**batch["case"])
        cache = {}
        for detector in predictions.plan["conditions"]:
            candidate_counts = set()
            for method, expected in batch["methods"].items():
                run = predictions.load(case, detector, method)
                if compare is not None:
                    repeat.load(case, detector, method)
                if run["scorer_id"] != expected:
                    raise ValueError("Run did not use its planned scorer")
                _verify_run(repo, case, detector, run, cache, counts)
                candidate_counts.add((run["candidate_membership_sha256"], run["candidate_count"], run["candidate_member_count"]))
            if len(candidate_counts) != 1:
                raise ValueError("Methods received different candidate membership in one condition")
        counts["distinct_citations_by_case_policy"] += len(cache)
    report = seal({
        "schema_version": SCHEMA_VERSION, "prediction_sha256": predictions.manifest["prediction_sha256"],
        "stable_predictions_matched": compare is not None, "cells": len(predictions.manifest["cells"]),
        "chronology_violations": 0, "citation_integrity_failures": 0, **counts,
    }, "verification_sha256")
    write_json(root / "verification.json", report)
    return report
