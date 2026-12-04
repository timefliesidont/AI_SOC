"""Versioned numeric contextual scorers and dependency-free import checks."""

import json
from dataclasses import dataclass
from itertools import combinations
from math import fsum, isclose, isfinite
from pathlib import Path

from ai_soc.contracts import _check_sha256, fingerprint, require_schema_version
from ai_soc.ranking import FEATURE_SCHEMAS, LEARNED_VARIANTS, feature_names, features

C_GRID = (0.1, 1, 10)
ABS_TOL = 1e-10
REL_TOL = 1e-8
LABELS = {"unrelated": 0, "relevant": 1}
TRANSFORM = "weighted-log-time-standardization-v1"
FIT_SPEC = {"solver": "lbfgs", "l1_ratio": 0.0, "max_iter": 1000, "tol": 1e-6,
            "fit_intercept": True, "class_weight": None}
# Fixed numeric rows independent of every input set. The final pair exercises exact ties.
_FIXTURE_ROWS = (
    (0.0, 0, 0, 0, 0, 0, 0, 0),
    (0.7, 1, 1, 1, 1, 1, 1, 1),
    (2.4, 0, 1, 1, 0, 1, 1, 0),
    (4.2, 1, 0, 1, 1, 1, 0, 0),
    (7.8, 0, 0, 1, 0, 0, 1, 1),
    (8.2, 1, 0, 0, 0, 0, 0, 0),
    (8.2, 1, 0, 0, 0, 0, 0, 0),
)
BINDING_FIELDS = ("bundle_id", "snapshot_id", "fold_token", "split_sha256", "policy", "model",
                  "feature_schema_id", "features", "seed")


def fixture_rows(width: int) -> tuple:
    return tuple(row[:width] for row in _FIXTURE_ROWS)


def finite_number(value: object) -> bool:
    return type(value) in (int, float) and abs(value) <= 1.7976931348623157e308 and isfinite(value)


def binding_for(manifest: dict) -> dict:
    return {name: manifest[name] for name in BINDING_FIELDS}


def validate_binding(binding: dict) -> None:
    if not isinstance(binding, dict) or set(binding) != set(BINDING_FIELDS):
        raise ValueError("Invalid scorer binding")
    for name in ("bundle_id", "snapshot_id", "fold_token", "split_sha256"):
        _check_sha256(binding[name], name)
    model = binding["model"]
    if (binding["policy"], model) not in LEARNED_VARIANTS:
        raise ValueError("Unsupported review policy and model combination")
    if binding["features"] != list(feature_names(model)) or binding["feature_schema_id"] != FEATURE_SCHEMAS[model]:
        raise ValueError("Invalid feature schema or feature order")
    if type(binding["seed"]) is not int or not 0 <= binding["seed"] < 2**32:
        raise ValueError("Invalid training seed")


@dataclass(frozen=True, slots=True)
class ContextScorer:
    artifact_id: str
    snapshot_id: str
    policy: str
    model: str
    feature_schema_id: str
    mean: float
    scale: float
    coefficients: tuple[float, ...]
    intercept: float

    def score_vector(self, row: tuple[float, ...]) -> float:
        width = len(self.coefficients)
        if len(row) != width:
            raise ValueError("Incorrect feature vector width")
        standardized = ((row[0] - self.mean) / self.scale, *row[1:])
        try:
            score = fsum([self.intercept, *(a * b for a, b in zip(standardized, self.coefficients))])
        except OverflowError as error:
            raise ValueError("Nonfinite contextual score") from error
        if not isfinite(score):
            raise ValueError("Nonfinite contextual score")
        return score

    def rank_key(self, anchor, observation, unit_id: str) -> tuple[float, str]:
        row = features(anchor, observation)[:len(self.coefficients)]
        return -self.score_vector(row), unit_id


def _check_parity(scorer: ContextScorer, expected: list) -> dict:
    rows = fixture_rows(len(scorer.coefficients))
    if not isinstance(expected, list) or len(expected) != len(rows) or not all(map(finite_number, expected)):
        raise ValueError("Invalid score parity fixture")
    observed = [scorer.score_vector(row) for row in rows]
    if any(not isclose(library, portable, abs_tol=ABS_TOL, rel_tol=REL_TOL)
           for library, portable in zip(expected, observed)):
        raise ValueError("Portable scorer failed numeric fixture parity")
    order_checks = 0
    for i, j in combinations(range(len(rows)), 2):
        if not isclose(expected[i], expected[j], abs_tol=ABS_TOL, rel_tol=REL_TOL):
            if (expected[i] > expected[j]) != (observed[i] > observed[j]) or observed[i] == observed[j]:
                raise ValueError("Portable scorer failed fixture ordering")
            order_checks += 1
    if expected[-2] != expected[-1] or observed[-2] != observed[-1]:
        raise ValueError("Portable scorer failed exact fixture tie")
    ties = [(-observed[-1], "b"), (-observed[-2], "a")]
    if [identity for _, identity in sorted(ties)] != ["a", "b"]:
        raise ValueError("Portable scorer failed stable fixture tie order")
    return {"fixture_rows": len(rows), "order_pairs_checked": order_checks, "exact_tie_checked": True,
            "max_abs_error": max(abs(a - b) for a, b in zip(expected, observed))}


def import_scorer(expected_binding: dict, artifact: dict) -> tuple[ContextScorer, dict]:
    fields = {"schema_version", "artifact_id", "binding", "regularization_c", "transform", "coefficients",
              "intercept", "labels", "fixture_scores", "trainer", "iterations"}
    if not isinstance(artifact, dict) or set(artifact) != fields:
        raise ValueError("Invalid numeric scorer shape")
    require_schema_version(artifact["schema_version"])
    supplied_id = artifact["artifact_id"]
    _check_sha256(supplied_id, "artifact_id")
    if fingerprint({key: value for key, value in artifact.items() if key != "artifact_id"}) != supplied_id:
        raise ValueError("Scorer content digest does not match")
    binding = artifact["binding"]
    validate_binding(binding)
    if binding != expected_binding:
        raise ValueError("Scorer belongs to a different bundle or fold")
    if artifact["labels"] != LABELS or any(type(value) is not int for value in artifact["labels"].values()):
        raise ValueError("Scorer class convention does not match")
    c = artifact["regularization_c"]
    if not finite_number(c) or c not in C_GRID:
        raise ValueError("Invalid scorer regularization")
    iterations = artifact["iterations"]
    if type(iterations) is not int or not 0 <= iterations < FIT_SPEC["max_iter"]:
        raise ValueError("Missing scorer convergence")
    trainer = artifact["trainer"]
    if (not isinstance(trainer, dict) or set(trainer) != {"source_sha256", "sklearn", "numpy", "python",
        "platform", "threads", "fit_spec"} or trainer["fit_spec"] != FIT_SPEC or trainer["sklearn"] != "1.8.0"
        or type(trainer["threads"]) is not int or trainer["threads"] != 1
        or any(not isinstance(trainer[key], str) or not trainer[key] for key in ("numpy", "python", "platform"))):
        raise ValueError("Incompatible trainer metadata")
    _check_sha256(trainer["source_sha256"], "trainer source digest")
    transform = artifact["transform"]
    if (not isinstance(transform, dict) or set(transform) != {"kind", "mean", "scale"}
        or transform["kind"] != TRANSFORM or not finite_number(transform["mean"]) or transform["mean"] < 0
        or not finite_number(transform["scale"]) or transform["scale"] <= 0):
        raise ValueError("Invalid numeric scorer transform")
    coefficients = artifact["coefficients"]
    if (not isinstance(coefficients, list) or len(coefficients) != len(binding["features"])
        or not all(map(finite_number, coefficients)) or not finite_number(artifact["intercept"])):
        raise ValueError("Invalid numeric scorer dimensions or coefficients")
    scorer = ContextScorer(supplied_id, binding["snapshot_id"], binding["policy"], binding["model"],
                           binding["feature_schema_id"], transform["mean"], transform["scale"],
                           tuple(coefficients), artifact["intercept"])
    return scorer, _check_parity(scorer, artifact["fixture_scores"])


def load_scorer(bundle_manifest: dict, artifact_path: Path) -> tuple[ContextScorer, dict]:
    return import_scorer(binding_for(bundle_manifest), json.loads(artifact_path.read_bytes()))
