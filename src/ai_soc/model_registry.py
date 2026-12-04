"""Resolve and verify registered numeric scorers for runtime replay."""

import json
from pathlib import Path

from ai_soc.contracts import fingerprint, require_schema_version
from ai_soc.replay import CasePreset, ReplayError
from ai_soc.scorers import binding_for, import_scorer


def registered_scorer(root: Path | None, case: CasePreset, method: str, requested_id: str | None = None):
    if root is None:
        raise ReplayError("scorer_unavailable", "Configure the directory of imported scorers to run learned ranking.")
    fold_id = f"holdout-{case.scenario_id}"
    directory = root / fold_id / case.review_unit_policy_id / method
    try:
        with (directory / "refit/preparation.local.json").open("rb") as source:
            preparation = json.load(source)
        with (directory / "registered/bundle.json").open("rb") as source:
            bundle = json.load(source)
        with (directory / "registered/scorer.json").open("rb") as source:
            artifact = json.load(source)
        with (directory / "registered/import.json").open("rb") as source:
            registration = json.load(source)
        require_schema_version(bundle["schema_version"])
        require_schema_version(registration["schema_version"])
        expected_fold = fingerprint(["fold-v1", preparation["case_catalog_sha256"], fold_id])
        expected_split = fingerprint(["fit-split-v1", preparation["protocol_sha256"], expected_fold,
                                      "refit", preparation["fit_scenarios"]])
        bundle_id = bundle["bundle_id"]
        if (fingerprint({key: value for key, value in bundle.items() if key != "bundle_id"}) != bundle_id
            or bundle_id != preparation["bundle_id"] or bundle_id != registration["bundle_id"]
            or preparation["fold_id"] != fold_id or preparation["partition"] != "refit"
            or case.scenario_id in preparation["fit_scenarios"]
            or bundle["fold_token"] != expected_fold or bundle["split_sha256"] != expected_split
            or bundle["snapshot_id"] != case.snapshot_id or bundle["policy"] != case.review_unit_policy_id
            or bundle["model"] != method):
            raise ValueError("Registration does not match this case's outer fit.")
        scorer, _ = import_scorer(binding_for(bundle), artifact)
        if scorer.artifact_id != registration["scorer_id"] or (requested_id is not None and requested_id != scorer.artifact_id):
            raise ValueError("The expected scorer ID does not match the registration.")
        return scorer
    except FileNotFoundError as error:
        raise ReplayError("scorer_unavailable", "Import the scorer for this case's scenario before running learned ranking.") from error
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise ReplayError("scorer_incompatible", f"The imported scorer could not be verified. {error}") from error
