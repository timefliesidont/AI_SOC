"""Audit all local M5 bundles and scorers and publish aggregate-only results."""

import argparse
import json
from collections import Counter
from math import fsum, isclose
from pathlib import Path

from ai_soc.contracts import file_sha256, fingerprint
from ai_soc.ranking import LEARNED_VARIANTS
from ai_soc.research.fit import read_bundle_manifest, read_training_rows
from ai_soc.research.folds import nested_folds
from ai_soc.research.references import load_protocol
from ai_soc.research.training import REFIT, select_c
from ai_soc.scorers import ABS_TOL, C_GRID, REL_TOL, load_scorer


def read(path):
    return json.loads(path.read_bytes())


def audit(root, protocol):
    import numpy as np

    stats = read(root / "summary.json")["folds"]
    models = {}
    for fold in nested_folds(protocol["scenarios"]):
        fold_id = fold["fold_id"]
        for policy, model in LEARNED_VARIANTS:
            variant = root / fold_id / policy / model
            selection = read(variant / "selection.json")
            selected = selection["selected_c"]
            registered = read(variant / "registered/import.json")
            partitions = [(row["validation"], row["fit"]) for row in fold["inner"]] + [(REFIT, fold["refit"])]
            per_variant = models.setdefault(f"{policy}/{model}", {
                "fit_count": 0, "bundles": 0, "inner_validations": 0, "selected_c_counts": Counter(),
                "outer_scorer_ids": [], "refit_bundle_rows": [], "max_refit_training_score_error": 0.0,
            })
            validation_logs = []
            for partition, expected_scenarios in partitions:
                path = variant / partition
                local = read(path / "preparation.local.json")
                assert local["fit_scenarios"] == expected_scenarios
                assert fold["test"] not in local["fit_scenarios"] and partition not in local["fit_scenarios"]
                bundle_path = path / "bundle"
                assert {file.name for file in bundle_path.iterdir()} == {"bundle.json", "fit.csv"}
                bundle = read_bundle_manifest(bundle_path)
                assert len(bundle["group_tokens"]) == len(expected_scenarios)
                vector_rows, _, _ = read_training_rows(bundle_path, bundle)
                per_variant["bundles"] += 1
                for c in ((selected,) if partition == REFIT else C_GRID):
                    task = path / f"c-{c}"
                    scorer, _ = load_scorer(bundle, task / "scorer.json")
                    run = read(task / "fit-manifest.json")
                    assert run["artifact_id"] == scorer.artifact_id
                    assert run["regularization_c"] == c and run["status"] == "success"
                    assert run["bundle_id"] == bundle["bundle_id"] and run["rows"] == len(vector_rows)
                    per_variant["fit_count"] += 1
                    if partition == REFIT:
                        assert scorer.artifact_id == registered["scorer_id"]
                        assert bundle["bundle_id"] == registered["bundle_id"]
                        assert (task / "scorer.json").read_bytes() == (variant / "registered/scorer.json").read_bytes()
                        X = np.asarray(vector_rows, dtype=np.float64)
                        X[:, 0] = (X[:, 0] - scorer.mean) / scorer.scale
                        expected = X @ np.asarray(scorer.coefficients) + scorer.intercept
                        actual = [scorer.score_vector(row) for row in vector_rows]
                        assert all(isclose(a, b, abs_tol=ABS_TOL, rel_tol=REL_TOL) for a, b in zip(actual, expected))
                        error = max(abs(a - b) for a, b in zip(actual, expected))
                        per_variant["max_refit_training_score_error"] = max(per_variant["max_refit_training_score_error"], error)
                        per_variant["refit_bundle_rows"].append(bundle["rows"])
                        per_variant["outer_scorer_ids"].append(scorer.artifact_id)
                    else:
                        validation = read(task / "inner-validation.local.json")
                        assert validation["validation"] == partition and validation["scorer_id"] == scorer.artifact_id
                        assert validation["bundle_id"] == bundle["bundle_id"] and validation["regularization_c"] == c
                        recalls = []
                        for result in validation["cases"]:
                            assert result["case_id"].startswith(f"{partition}-")
                            assert 0 <= result["hits"] <= result["selected_count"] <= 20
                            assert result["hits"] <= result["reference_count"] <= result["candidate_count"]
                            recalls.append(result["hits"] / result["reference_count"])
                        assert validation["scenario_recall_at_20"] == fsum(recalls) / len(recalls)
                        per_variant["inner_validations"] += 1
                        validation_logs.append(validation)
            assert select_c(protocol, fold_id, policy, model, validation_logs) == selection
            per_variant["selected_c_counts"][str(selected)] += 1

    for row in models.values():
        row["outer_scorer_set_sha256"] = fingerprint(row.pop("outer_scorer_ids"))
        rows = row.pop("refit_bundle_rows")
        row["min_refit_rows"], row["max_refit_rows"] = min(rows), max(rows)
    return {"outer_folds": len(protocol["scenarios"]), "variants": models,
            "bundles": sum(row["bundles"] for row in stats),
            "converged_fits": sum(row["converged_fits"] for row in stats),
            "inner_validations": sum(row["inner_validations"] for row in stats),
            "outer_imports": len(stats),
            "max_fit_iterations": max(row["max_solver_iterations"] for row in stats),
            "fixture_max_abs_error": max(row["numeric_parity_max_abs_error"] for row in stats),
            "phase_wall_s": {phase: fsum(row[f"{phase}_wall_s"] for row in stats)
                             for phase in ("preparation", "fit", "validation")},
            "combined_process_peak_rss_bytes": max(
                row[f"{phase}_peak_process_rss_bytes"] for row in stats for phase in ("preparation", "fit", "validation")
            )}


def check_repeat(first, second):
    patterns = ("**/bundle/fit.csv", "**/bundle/bundle.json", "**/scorer.json", "**/selection.json",
                "**/signature.local.json", "**/inner-validation.local.json")
    counts = {}
    for pattern in patterns:
        paths = {path.relative_to(first) for path in first.glob(pattern)}
        assert paths == {path.relative_to(second) for path in second.glob(pattern)}
        for path in paths:
            if path.name == "inner-validation.local.json":
                timings = {"validation_wall_s", "peak_process_rss_bytes"}
                a = {key: value for key, value in read(first / path).items() if key not in timings}
                b = {key: value for key, value in read(second / path).items() if key not in timings}
                assert a == b, path
            else:
                assert file_sha256(first / path) == file_sha256(second / path), path
        counts[pattern] = len(paths)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--compare", type=Path, help="Verify immutable training outputs against a second run")
    args = parser.parse_args()
    result = audit(args.run_dir, load_protocol(Path("configs/evaluation_v1.json")))
    if args.compare:
        result["reproduced"] = check_repeat(args.run_dir, args.compare)
    print(json.dumps(result, indent=2, sort_keys=True))
