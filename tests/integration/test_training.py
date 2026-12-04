import csv
import json
import math
import sqlite3
import subprocess
import sys
from collections import Counter
from contextlib import closing
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path

import pytest

from ai_soc.artifacts import write_json
from ai_soc.contracts import GROUP_POLICY, RECORD_POLICY, file_sha256, fingerprint
from ai_soc.evidence import ObservedAlert
from ai_soc.ranking import ABLATION, CONTEXT, features
from ai_soc.replay import CasePreset, unit_id
from ai_soc.research.fit import read_bundle_manifest
from ai_soc.research.folds import check_partitions
from ai_soc.research.references import CASE_SCHEMA, load_protocol
from ai_soc.research.training import TrainingWorkspace, select_c, train_fold
from ai_soc.scorers import binding_for, import_scorer

ROOT = Path(__file__).resolve().parents[2]


class FixtureEvidence:
    snapshot_id = "a" * 64

    def __init__(self):
        self.records = {}
        self.queries = []

    def get_anchor(self, record_id):
        return self.records[record_id]

    def iter_observations(self, scenario, bounds, detectors):
        self.queries.append(scenario)
        if scenario == "outer":
            raise AssertionError("Outer holdout observation was requested during training")
        return iter(sorted((record for record in self.records.values()
                             if record.scenario_id == scenario and record.detector in detectors),
                            key=lambda row: (row.event_time_s, row.record_id)))


@pytest.fixture
def training_inputs(tmp_path):
    protocol = load_protocol(ROOT / "configs/evaluation_v1.json")
    protocol.update(scenarios=["inner-a", "inner-b", "inner-c", "outer"], min_fit_scenarios_with_both_classes=2,
                    min_distinct_fit_units_per_class=2)
    # The real catalog uses one hyphen before the stratum. Scenario IDs here do likewise.
    repository = FixtureEvidence()
    catalogs = []
    inventory = {}
    samples = {policy: {} for policy in (GROUP_POLICY, RECORD_POLICY)}
    reference_rows = []
    for scenario in protocol["scenarios"]:
        for stratum in ("early", "later"):
            case_id = f"{scenario}-{stratum}"
            alerts = [
                ObservedAlert(fingerprint([scenario, i]), scenario, second, "aminer", signature,
                              "synthetic", "sensor", host_ip, endpoint, None)
                for i, (second, signature, host_ip, endpoint) in enumerate([
                    (100, "anchor", "1.1.1.1", "2.2.2.2"),
                    (101, "near-match", "1.1.1.1", "2.2.2.2"),
                    (102, "near-other", "2.2.2.2", "3.3.3.3"),
                    (130, "later", "2.2.2.2", None),
                ])
            ]
            for alert in alerts:
                repository.records[alert.record_id] = alert
            anchor = alerts[0]
            catalogs.append(asdict(CasePreset(case_id, repository.snapshot_id, scenario, anchor.record_id,
                                              50, 150, 20, GROUP_POLICY)))
            inventory[case_id] = {"record_reference_count": 1, "group_reference_count": 1}
            for policy in samples:
                examples = [(unit_id(alerts[1], policy), 1), (unit_id(alerts[2], policy), 0)]
                if stratum == "early":
                    examples.append((unit_id(alerts[3], policy), 0))
                samples[policy][case_id] = examples
            positive = alerts[1]
            if scenario != "outer":
                reference_rows.append((case_id, positive.record_id, unit_id(positive, GROUP_POLICY),
                                       positive.detector, "phase", 50, 150, 1))
    draft, ready = tmp_path / "draft", tmp_path / "ready"
    draft.mkdir()
    with closing(sqlite3.connect(draft / "provisional.sqlite")) as database:
        database.executescript(CASE_SCHEMA)
        database.executemany("INSERT INTO strict_records VALUES (?, ?, ?, ?, ?, ?, ?, ?)", reference_rows)
        database.commit()
    catalog = {"schema_version": 1, "cases": catalogs}
    identity = {"schema_version": 1, "case_catalog_sha256": fingerprint(catalog)}
    binding = identity | {"snapshot_id": repository.snapshot_id, "protocol_sha256": fingerprint(protocol)}
    examples = identity | {"examples": samples}

    def write_ready():
        readiness = check_partitions(protocol, inventory, samples)
        assert readiness["all_passed"]
        write_json(ready / "readiness.json", readiness | binding | {
            "status": "ready", "blockers": [], "fit_examples_sha256": fingerprint(examples),
            "quarantine": {"quarantined_record_counts": {}},
        })
        write_json(ready / "fit-examples.private.json", examples)

    write_json(draft / "cases.json", catalog)
    write_json(draft / "manifest.json", binding | {"cases": inventory,
                                                 "provisional_sha256": file_sha256(draft / "provisional.sqlite")})
    write_ready()
    return repository, protocol, draft, ready, samples, write_ready


def test_observable_feature_order_and_available_flags():
    anchor = ObservedAlert("a", "fixture", 100, "suricata", "sig", "fixture",
                           "host", "192.0.2.1", "192.0.2.2", None)
    mismatched_sensor = ObservedAlert("b", "fixture", 103, "suricata", "sig", "other",
                                      "host", "192.0.2.7", None, "192.0.2.2")
    assert features(anchor, mismatched_sensor) == (math.log1p(3), 1, 0, 1, 1, 1, 1, 1)
    no_endpoint = ObservedAlert("c", "fixture", 95, "wazuh", "sig", "other",
                               "host", None, None, None)
    assert features(anchor, no_endpoint) == (math.log1p(5), 0, 1, 1, 0, 0, 0, 0)


@pytest.mark.parametrize(("policy", "model"), [(GROUP_POLICY, CONTEXT), (GROUP_POLICY, ABLATION),
                                               (RECORD_POLICY, CONTEXT)])
def test_synthetic_fold_fit_and_scorer_contract(training_inputs, tmp_path, policy, model):
    pytest.importorskip("sklearn")
    repository, protocol, draft, ready, samples, write_ready = training_inputs
    workspace = TrainingWorkspace(repository, protocol, draft, ready)
    out = tmp_path / "fold"
    report = train_fold(workspace, "holdout-outer", policy, model, out)
    assert report["inner_validations"] == 9 and report["converged_fits"] == 10
    assert report["selected_c"] == 0.1
    assert report["numeric_parity_max_abs_error"] < 1e-10
    assert "outer" not in repository.queries

    bundle = out / "inner-a" / "bundle"
    manifest = read_bundle_manifest(bundle)
    assert len(manifest["group_tokens"]) == 2
    with (bundle / "fit.csv").open(newline="") as source:
        rows = list(csv.DictReader(source))
    assert len(rows) == 10
    assert {row["label"] for row in rows} == {"0", "1"}
    assert manifest["columns"] == (6 if model == ABLATION else 8)
    by_class = Counter()
    for row in rows:
        by_class[row["group_token"], row["label"]] += float(row["weight"])
    assert set(by_class.values()) == {2.5}
    assert set(path.name for path in bundle.iterdir()) == {"bundle.json", "fit.csv"}
    assert all(scenario not in (bundle / "fit.csv").read_text() for scenario in protocol["scenarios"])

    with pytest.raises(ValueError, match="ineligible inner validation"):
        workspace.prepare("holdout-outer", "outer", policy, model, tmp_path / "invalid")
    artifact_path = out / "inner-a" / "c-0.1" / "scorer.json"
    with pytest.raises(ValueError, match="different partition"):
        workspace.validate("holdout-outer", "inner-b", bundle, artifact_path)

    scorer_doc = json.loads(artifact_path.read_bytes())
    expected = binding_for(manifest)
    scorer, parity = import_scorer(expected, scorer_doc)
    assert parity["fixture_rows"] == 7
    assert parity["exact_tie_checked"]
    assert scorer.score_vector((1.0, *(0.0,) * (manifest["columns"] - 1))) > -100
    for mutation in (
        {"transform": scorer_doc["transform"] | {"scale": 0}},
        {"labels": {"relevant": 0, "unrelated": 1}},
        {"coefficients": scorer_doc["coefficients"][:-1]},
        {"fixture_scores": [15.0] * 7},
        {"iterations": 1000},
        {"binding": scorer_doc["binding"] | {"features": list(reversed(expected["features"]))}},
    ):
        bad = deepcopy(scorer_doc) | mutation
        del bad["artifact_id"]
        bad["artifact_id"] = fingerprint(bad)
        with pytest.raises(ValueError):
            import_scorer(expected, bad)
    with pytest.raises(ValueError, match="different bundle or fold"):
        import_scorer(expected | {"fold_token": "0" * 64}, scorer_doc)

    # Changing outer labels can change other folds, while this fold's portable bytes stay identical.
    for unit in samples[policy]["outer-early"]:
        identity, label = unit
        samples[policy]["outer-early"][samples[policy]["outer-early"].index(unit)] = (identity, 1 - label)
    write_ready()
    regenerated = tmp_path / "fresh"
    TrainingWorkspace(repository, protocol, draft, ready).prepare("holdout-outer", "inner-a", policy, model, regenerated)
    assert (bundle / "fit.csv").read_bytes() == (regenerated / "bundle/fit.csv").read_bytes()
    assert (bundle / "bundle.json").read_bytes() == (regenerated / "bundle/bundle.json").read_bytes()

    # The shipped importer runs when third-party modules and raw inputs are absent.
    env_free = subprocess.run(
        [sys.executable, "-S", "-c",
         "import sys; sys.path.insert(0, sys.argv[1]); from ai_soc.research.training import register_scorer; "
         "from pathlib import Path; register_scorer(*map(Path,sys.argv[2:]))",
         str(ROOT / "src"), str(bundle), str(artifact_path), str(tmp_path / "fresh-import")],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert env_free.returncode == 0, env_free.stderr
    with (bundle / "fit.csv").open("a") as destination:
        destination.write("corruption")
    from ai_soc.research.fit import read_training_rows

    with pytest.raises(ValueError, match="CSV digest"):
        read_training_rows(bundle, manifest)


def test_selection_requires_complete_eligible_c_and_uses_tolerance(training_inputs):
    _, protocol, *_ = training_inputs
    candidates = [{"fold_id": "holdout-outer", "validation": scenario, "policy": GROUP_POLICY, "model": CONTEXT,
                   "regularization_c": c, "scenario_recall_at_20": score, "bundle_id": scenario}
                  for scenario in protocol["scenarios"][:-1] for c, score in ((0.1, 0.5), (1, 0.5000000000005))]
    candidates.append(candidates[0] | {"regularization_c": 10, "scenario_recall_at_20": 1.0})
    assert select_c(protocol, "holdout-outer", GROUP_POLICY, CONTEXT, candidates)["selected_c"] == 0.1
    with pytest.raises(ValueError, match="complete inner"):
        select_c(protocol, "holdout-outer", GROUP_POLICY, CONTEXT, candidates[:2])
