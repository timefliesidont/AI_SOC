import json
import subprocess
import sys
from dataclasses import asdict, replace

import pytest

from ai_soc.contracts import GROUP_POLICY, RECORD_POLICY, SourceLocator
from ai_soc.evidence import ObservedAlert
from ai_soc.replay import ALL_ARCHIVED, WITHHOLD_DETECTOR, CasePreset, ReplayEngine, ReplayError
from ai_soc.replay import ReplayRequest, unit_id


class FixtureRepository:
    snapshot_id = "2" * 64

    def __init__(self):
        self.locators = {}
        self.records = {}
        self.queries = []

    def add(self, second, detector, signature, ip="192.0.2.1", host="probe"):
        locator = SourceLocator("1" * 64, "fixture.jsonl", len(self.records) + 1, "3" * 64)
        record = ObservedAlert(locator.record_id, "fixture", second, detector, signature,
                               signature, host, ip, None, None)
        self.locators[record.record_id] = locator
        self.records[record.record_id] = record
        return record

    def get_anchor(self, record_id):
        return self.records[record_id]

    def iter_observations(self, scenario, bounds, visible):
        self.queries.append((scenario, bounds, visible))
        return iter(sorted((record for record in self.records.values() if (
            record.scenario_id == scenario and bounds[0] <= record.event_time_s < bounds[1]
            and record.detector in visible
        )), key=lambda record: (record.event_time_s, record.record_id)))

    def read_locators(self, record_ids):
        return {record_id: self.locators[record_id] for record_id in record_ids}


@pytest.fixture
def demo():
    repo = FixtureRepository()
    anchor = repo.add(100, "aminer", "anchor")
    twin = repo.add(100, "aminer", "anchor")
    repo.add(90, "wazuh", "start", ip=None, host=None)
    repo.add(97, "wazuh", "host-fallback", ip=None)
    repo.add(101, "wazuh", "different-ip", ip="192.0.2.8")
    repo.add(101, "wazuh", "unknown", ip=None, host=None)
    first = repo.add(110, "suricata", "repeat")
    second = repo.add(110, "suricata", "repeat")
    repo.add(120, "wazuh", "end")
    case = CasePreset("fixture", repo.snapshot_id, "fixture", anchor.record_id, 90, 120, 10, GROUP_POLICY)
    return repo, case, twin, (first, second)


def test_shared_membership_grouping_boundaries_and_ranking(demo):
    repo, case, twin, repetitions = demo
    engine = ReplayEngine(repo)
    request = ReplayRequest(case, "host_time", ALL_ARCHIVED)
    result = engine.run(request)
    temporal = engine.run(replace(request, method="time_only"))

    assert result["candidate_count"] == 5
    assert result["candidate_member_count"] == 6
    assert result["evidence_status"] == "underfilled"
    assert result["candidate_membership_sha256"] == temporal["candidate_membership_sha256"]
    assert result["ranked"][0]["observation"]["signature"] == "host-fallback"
    repeat = result["ranked"][1]
    expected_members = sorted(record.record_id for record in repetitions)
    assert repeat["observation"]["record_id"] == expected_members[0]
    assert repeat["member_count"] == 2
    assert [member["record_id"] for member in repeat["members"]] == expected_members
    assert [member["locator"] for member in repeat["members"]] == [
        asdict(repo.locators[identity]) for identity in expected_members
    ]
    assert result["ranked"][2]["unit_id"] < result["ranked"][3]["unit_id"]
    records = [result["ranked"][rank - 1]["observation"] for rank in result["timeline"]]
    assert [record["event_time_s"] for record in records] == [90, 97, 101, 101, 110]
    assert twin.record_id not in {member["record_id"] for entry in result["ranked"] for member in entry["members"]}
    assert engine.run(request)["config_fingerprint"] == result["config_fingerprint"]


def test_record_policy_and_masked_anchor(demo):
    repo, group_case, twin, _ = demo
    case = replace(group_case, review_unit_policy_id=RECORD_POLICY)
    engine = ReplayEngine(repo)
    result = engine.run(ReplayRequest(case, "host_time", ALL_ARCHIVED))
    assert result["candidate_count"] == result["candidate_member_count"] == 7
    assert result["ranked"][0]["unit_id"] == twin.record_id
    masked = engine.run(ReplayRequest(case, "host_time", WITHHOLD_DETECTOR, "aminer"))
    assert repo.queries[-1][2] == {"suricata", "wazuh"}
    assert masked["anchor"]["from_withheld_detector"]
    assert masked["anchor"]["observation"]["record_id"] == case.anchor_record_id
    assert masked["candidate_count"] == 6
    assert all(entry["observation"]["detector"] != "aminer" for entry in masked["ranked"])


def test_empty_valid_replay_preserves_anchor(demo):
    repo, case, _, _ = demo
    case = replace(case, window_start_s=100, window_end_s=101, budget_k=1)
    replay = ReplayEngine(repo).run(ReplayRequest(case, "host_time", WITHHOLD_DETECTOR, "aminer"))
    assert replay["status"] == "success"
    assert replay["evidence_status"] == "empty"
    assert replay["candidate_count"] == replay["selected_count"] == 0
    assert replay["ranked"] == replay["timeline"] == []
    assert replay["anchor"]["observation"]["record_id"] == case.anchor_record_id


def test_missing_group_value_remains_a_singleton(demo):
    repo, case, _, _ = demo
    first = repo.add(113, "wazuh", "no-host", host=None)
    second = repo.add(113, "wazuh", "no-host", host=None)
    assert unit_id(first, case.review_unit_policy_id) == first.record_id
    assert unit_id(second, case.review_unit_policy_id) == second.record_id


def test_incompatible_snapshot_and_condition_fail_before_reading(demo):
    repo, case, _, _ = demo
    with pytest.raises(ReplayError, match="another snapshot"):
        ReplayEngine(repo).run(ReplayRequest(replace(case, snapshot_id="4" * 64), "host_time", ALL_ARCHIVED))
    with pytest.raises(ReplayError, match="withhold one named detector"):
        ReplayRequest(case, "host_time", WITHHOLD_DETECTOR)
    assert repo.queries == []


def test_cli_saves_missing_snapshot_as_a_failed_run(demo, tmp_path):
    _, case, _, _ = demo
    config = tmp_path / "cases.json"
    config.write_text(json.dumps({"schema_version": 1, "cases": [asdict(case)]}))
    output = tmp_path / "runs"
    result = subprocess.run([
        sys.executable, "-m", "ai_soc", "replay", "--case", case.case_id, "--method", "host_time",
        "--condition", ALL_ARCHIVED, "--config", str(config), "--snapshot-dir", str(tmp_path / "missing"),
        "--run-dir", str(output),
    ], capture_output=True)
    assert result.returncode == 1
    manifest = json.loads(result.stdout)
    assert manifest["status"] == "failed"
    assert manifest["evidence_status"] is None
    assert manifest["reason"]["code"] == "snapshot_unavailable"
    assert json.loads((output / f"{manifest['run_id']}.json").read_text()) == manifest


def test_batch_rankers_share_masked_stream_and_preserve_each_order(demo):
    from ai_soc.ranking import SIGNATURE, SignatureScorer
    from ai_soc.research.predictions import stable_run

    repo, case, _, _ = demo
    engine = ReplayEngine(repo)
    requests = tuple(ReplayRequest(case, method, WITHHOLD_DETECTOR, "aminer")
                     for method in ("host_time", "time_only", SIGNATURE))
    scorer = SignatureScorer("3" * 64, case.snapshot_id, 0.2, {("suricata", "repeat"): 0.9})
    batch = engine.run_methods(requests, {SIGNATURE: scorer})
    assert len(repo.queries) == 1
    assert batch[-1]["ranked"][0]["observation"]["signature"] == "repeat"
    for request, result in zip(requests, batch, strict=True):
        assert stable_run(result) == stable_run(engine.run(request, scorer if request.method == SIGNATURE else None))


def test_offline_reference_ranks_and_null_denominators():
    from ai_soc.research.assessment import rank_metrics

    ranked = [{"unit_id": key} for key in ("negative", "positive")]
    measured = rank_metrics(ranked, {"positive"}, 2, 5)
    assert measured["full_reference_recall"] == 0.5
    assert measured["survivor_recall"] == 1
    assert measured["documented_rr"] == 0.5
    assert measured["documented_yield"] == 0.2
    assert measured["returned"] == 2
    absent = rank_metrics(ranked, {}, 2, 5)
    assert absent["full_reference_recall"] == 0
    assert absent["survivor_recall"] is None
    assert absent["undefined_reasons"]["documented_ndcg"] == "empty_visible_reference"
    assert rank_metrics([], {}, 0, 5)["documented_rr"] is None
