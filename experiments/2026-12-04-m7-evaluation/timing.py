"""Measure one fresh process and five warmed replays for each primary timing cell."""

import argparse
import json
import os
import platform
import statistics
import subprocess
import sys
from dataclasses import asdict, replace
from pathlib import Path
from time import perf_counter

from ai_soc.artifacts import stage_directory, write_json
from ai_soc.contracts import GROUP_POLICY
from ai_soc.evidence import EvidenceRepository
from ai_soc.model_registry import registered_scorer
from ai_soc.ranking import CONTEXT
from ai_soc.replay import ALL_ARCHIVED, WITHHOLD_DETECTOR, CasePreset, ReplayEngine, ReplayRequest
from ai_soc.research.predictions import FrozenPredictions, condition_key, read_json, stable_run, verify_seal

THREADS = {name: "1" for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS")}


def run_timing(root, snapshot, models, assessment, output):
    prediction = FrozenPredictions(root)
    prediction.verified()
    assessed = read_json(assessment)
    verify_seal(assessed, "assessment_sha256")
    if assessed["prediction_stable_sha256"] != prediction.manifest["stable_sha256"]:
        raise ValueError("Timing case selection is bound to the verified assessment")
    valid = [row for row in assessed["cells"] if row["policy"] == GROUP_POLICY and row["method"] == "host_time"
             and row["condition"] == ALL_ARCHIVED and row["metrics"]["20"]["reference_count"] > 0]
    selections = {"lexicographically_first": min(valid, key=lambda row: row["case_id"])["case_id"],
                  "densest": min(valid, key=lambda row: (-row["candidate_count"], row["case_id"]))["case_id"]}
    cases = {case["case_id"]: replace(CasePreset(**case), budget_k=prediction.plan["primary_budget"])
             for batch in prediction.plan["batches"] if (case := batch["case"])["review_unit_policy_id"] == GROUP_POLICY
             and case["case_id"] in selections.values()}
    repo = EvidenceRepository(snapshot)
    engine = ReplayEngine(repo)
    rows = []
    with stage_directory(output) as stage:
        config = stage / "cases.json"
        write_json(config, {"schema_version": 1, "cases": [asdict(case) for case in cases.values()]})
        for case_id, case in cases.items():
            scorer = registered_scorer(models, case, CONTEXT)
            for detector in prediction.plan["conditions"]:
                condition = WITHHOLD_DETECTOR if detector else ALL_ARCHIVED
                for method in ("host_time", CONTEXT):
                    command = [sys.executable, "-m", "ai_soc", "replay", "--config", str(config), "--case", case_id,
                               "--snapshot-dir", str(snapshot), "--models-dir", str(models), "--method", method,
                               "--condition", condition, "--run-dir", str(stage / "cold")]
                    if detector:
                        command.extend(("--detector", detector))
                    start = perf_counter()
                    process = subprocess.run(command, check=True, capture_output=True, env=dict(os.environ) | THREADS)
                    cold_wall = perf_counter() - start
                    cold = json.loads(process.stdout)
                    frozen = prediction.load(replace(case, budget_k=max(prediction.plan["budgets"])), detector, method)
                    if (frozen["candidate_membership_sha256"] != cold["candidate_membership_sha256"]
                        or frozen["scorer_id"] != cold["scorer_id"]
                        or frozen["ranked"][:case.budget_k] != cold["ranked"]):
                        raise ValueError("The timed selection differs from the frozen top-20 prefix")
                    scorer_arg = scorer if method == CONTEXT else None
                    warm = []
                    for _ in range(5):
                        run = engine.run(ReplayRequest(case, method, condition, detector), scorer_arg)
                        if stable_run(run) != stable_run(cold):
                            raise ValueError("Timed warm execution differs from the fresh process")
                        warm.append(run["elapsed_s"])
                    rows.append({
                        "case_id": case_id, "condition": condition_key(detector), "method": method,
                        "candidate_count": cold["candidate_count"], "selected_count": cold["selected_count"],
                        "fresh_process_wall_s": cold_wall, "fresh_process_replay_s": cold["elapsed_s"],
                        "warm_replay_s": warm, "warm_replay_median_s": statistics.median(warm),
                        "warm_replay_range_s": [min(warm), max(warm)],
                    })
                    print(f"{case_id} {condition_key(detector)} {method}", file=sys.stderr, flush=True)
        result = {"schema_version": 1, "selections": selections, "rows": rows, "threads": THREADS,
                  "platform": platform.platform(), "python": platform.python_version(),
                  "os_cache_controlled": False, "prediction_stable_sha256": prediction.manifest["stable_sha256"],
                  "source_assessment_sha256": assessed["assessment_sha256"]}
        write_json(stage / "timing.json", result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--snapshot-dir", type=Path, default=Path("data/snapshots/ait-ads-v1"))
    parser.add_argument("--models-dir", type=Path, required=True)
    parser.add_argument("--assessment", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    os.environ.update(THREADS)
    result = run_timing(args.run_dir, args.snapshot_dir, args.models_dir, args.assessment, args.output)
    print(json.dumps({"selections": result["selections"], "cells": len(result["rows"])}, sort_keys=True))
