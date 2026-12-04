"""Portable CPU fitting. This module's only model input is one numeric training bundle."""

import csv
import hashlib
import io
import json
import platform
import resource
import sys
import warnings
from collections import Counter, defaultdict
from math import isclose
from pathlib import Path
from time import perf_counter

from ai_soc.artifacts import stage_directory, write_json
from ai_soc.contracts import SCHEMA_VERSION, _check_sha256, file_sha256, fingerprint, require_schema_version
from ai_soc.scorers import (
    BINDING_FIELDS, C_GRID, FIT_SPEC, LABELS, TRANSFORM, binding_for, finite_number, fixture_rows,
    import_scorer, validate_binding,
)

DATA_FILE = "fit.csv"
MANIFEST_FILE = "bundle.json"
CSV_METADATA = ["label", "weight", "row_token", "group_token"]


def read_bundle_manifest(path: Path) -> dict:
    manifest = json.loads((path / MANIFEST_FILE).read_bytes())
    required = (set(BINDING_FIELDS) |
                {"schema_version", "fit_spec", "group_tokens", "csv_sha256", "rows", "columns", "classes"})
    if not isinstance(manifest, dict) or set(manifest) != required:
        raise ValueError("Invalid training bundle manifest")
    require_schema_version(manifest["schema_version"])
    validate_binding(binding_for(manifest))
    supplied = manifest["bundle_id"]
    if supplied != fingerprint({key: value for key, value in manifest.items() if key != "bundle_id"}):
        raise ValueError("Training bundle manifest digest mismatch")
    if manifest["fit_spec"] != FIT_SPEC or manifest["columns"] != len(manifest["features"]):
        raise ValueError("Unexpected trainer settings or matrix width")
    for key in ("rows", "columns"):
        if type(manifest[key]) is not int or manifest[key] <= 0:
            raise ValueError("Invalid numeric bundle dimensions")
    classes = manifest["classes"]
    if (not isinstance(classes, dict) or set(classes) != {"0", "1"}
        or any(type(count) is not int or count <= 0 for count in classes.values())
        or sum(classes.values()) != manifest["rows"]):
        raise ValueError("Training bundle must describe both classes")
    groups = manifest["group_tokens"]
    if not isinstance(groups, list) or not groups:
        raise ValueError("Training bundle requires a nonempty group inventory")
    for token in groups:
        _check_sha256(token, "group token")
    if groups != sorted(set(groups)):
        raise ValueError("Training bundle group inventory must be unique and sorted")
    _check_sha256(manifest["csv_sha256"], "training CSV digest")
    return manifest


def read_training_rows(path: Path, manifest: dict) -> tuple[list, list, list]:
    data = (path / DATA_FILE).read_bytes()
    if hashlib.sha256(data).hexdigest() != manifest["csv_sha256"]:
        raise ValueError("Training CSV digest mismatch")
    vector_width = manifest["columns"]
    reader = csv.reader(io.StringIO(data.decode("utf-8"), newline=""), strict=True)
    if next(reader, None) != manifest["features"] + CSV_METADATA:
        raise ValueError("Unexpected training CSV columns")
    vectors, labels, weights = [], [], []
    row_tokens = set()
    group_weights = defaultdict(float)
    for row in reader:
        if len(row) != vector_width + len(CSV_METADATA):
            raise ValueError("Training CSV row has incorrect width")
        values = tuple(map(float, row[:vector_width]))
        label, weight, row_token, group_token = row[vector_width:]
        weight = float(weight)
        if (not finite_number(values[0]) or values[0] < 0 or any(flag not in (0, 1) for flag in values[1:])
            or label not in ("0", "1") or not finite_number(weight) or weight <= 0):
            raise ValueError("Invalid feature value, training label or weight")
        _check_sha256(row_token, "opaque training row")
        _check_sha256(group_token, "opaque training group")
        if row_token in row_tokens:
            raise ValueError("Duplicate training row token")
        row_tokens.add(row_token)
        group_weights[group_token] += weight
        vectors.append(values)
        labels.append(int(label))
        weights.append(weight)
    if (len(vectors) != manifest["rows"] or Counter(map(str, labels)) != manifest["classes"]
        or sorted(group_weights) != manifest["group_tokens"]):
        raise ValueError("Training row, class or group inventory mismatch")
    expected_weight = len(vectors) / len(group_weights)
    if any(not isclose(weight, expected_weight, rel_tol=1e-10) for weight in group_weights.values()):
        raise ValueError("Training weights must sum to equal mass per group and have mean one")
    return vectors, labels, weights


def peak_rss_bytes() -> int:
    maximum = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return maximum if sys.platform == "darwin" else maximum * 1024


def fit_bundle(bundle: Path, c: float, output: Path) -> dict:
    if not finite_number(c) or c not in C_GRID:
        raise ValueError(f"Regularization C must be one of {C_GRID}")
    if output.exists():
        raise FileExistsError(f"Fit destination already exists: {output}")
    try:
        import numpy as np
        import sklearn
        from sklearn.exceptions import ConvergenceWarning
        from sklearn.linear_model import LogisticRegression
        from threadpoolctl import threadpool_limits
    except ImportError as error:
        raise ValueError("Install the locked train dependency group for CPU fitting") from error

    start = perf_counter()
    manifest = read_bundle_manifest(bundle)
    vectors, labels, weights = read_training_rows(bundle, manifest)
    X = np.asarray(vectors, dtype=np.float64)
    y = np.asarray(labels, dtype=np.int64)
    w = np.asarray(weights, dtype=np.float64)
    column = X[:, 0]
    if np.all(column == column[0]):
        mean, scale = float(column[0]), 1.0
    else:
        mean = float(np.average(column, weights=w))
        scale = float(np.sqrt(np.average((column - mean) ** 2, weights=w)))
    if not finite_number(mean) or not finite_number(scale) or scale <= 0:
        raise ValueError("Nonfinite or invalid fitted time transform")
    X[:, 0] = (column - mean) / scale
    numeric_fixture = np.asarray(fixture_rows(X.shape[1]), dtype=np.float64)
    numeric_fixture[:, 0] = (numeric_fixture[:, 0] - mean) / scale
    estimator = LogisticRegression(C=c, random_state=manifest["seed"], **FIT_SPEC)
    solver_start = perf_counter()
    with threadpool_limits(limits=1), warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        try:
            estimator.fit(X, y, sample_weight=w)
        except ConvergenceWarning as error:
            raise ValueError("Logistic solver did not converge") from error
        scores = estimator.decision_function(numeric_fixture)
        training_scores = estimator.decision_function(X)
    solver_wall_s = perf_counter() - solver_start
    if list(estimator.classes_) != [0, 1] or not np.isfinite(training_scores).all():
        raise ValueError("Unexpected class orientation or nonfinite fitted scores")
    trainer = {"source_sha256": file_sha256(Path(__file__)), "sklearn": sklearn.__version__,
               "numpy": np.__version__, "python": platform.python_version(), "platform": platform.platform(),
               "threads": 1, "fit_spec": FIT_SPEC}
    binding = binding_for(manifest)
    artifact = {
        "schema_version": SCHEMA_VERSION, "binding": binding, "regularization_c": c,
        "transform": {"kind": TRANSFORM, "mean": mean, "scale": scale},
        "coefficients": estimator.coef_[0].tolist(), "intercept": float(estimator.intercept_[0]),
        "labels": LABELS, "fixture_scores": scores.tolist(), "iterations": int(estimator.n_iter_[0]),
        "trainer": trainer,
    }
    artifact["artifact_id"] = fingerprint(artifact)
    _, parity = import_scorer(binding, artifact)
    report = {"schema_version": SCHEMA_VERSION, "status": "success", "artifact_id": artifact["artifact_id"],
              "bundle_id": manifest["bundle_id"], "regularization_c": c, "rows": manifest["rows"],
              "class_counts": manifest["classes"], "iterations": artifact["iterations"], "trainer": trainer,
              "solver_and_library_scoring_wall_s": solver_wall_s, "fit_wall_s": perf_counter() - start,
              "peak_process_rss_bytes": peak_rss_bytes(), "parity": parity}
    with stage_directory(output) as staging:
        write_json(staging / "scorer.json", artifact)
        write_json(staging / "fit-manifest.json", report)
    return report
