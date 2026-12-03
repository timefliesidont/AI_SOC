import os
from dataclasses import asdict
from pathlib import Path

import pytest

from ai_soc.evidence import EvidenceRepository
from ai_soc.replay import ALL_ARCHIVED, WITHHOLD_DETECTOR, ReplayEngine, ReplayRequest, load_cases

pytestmark = pytest.mark.ait
ROOT = Path(__file__).resolve().parents[2]


def test_real_baseline_pair_keeps_anchor_and_resolves_selected_members():
    if "AI_SOC_AIT_SNAPSHOT_DIR" not in os.environ:
        pytest.skip("Set AI_SOC_AIT_SNAPSHOT_DIR to run the real baseline replay")
    repository = EvidenceRepository(Path(os.environ["AI_SOC_AIT_SNAPSHOT_DIR"]))
    case = load_cases(ROOT / "configs/baseline_smoke_v1.json")["fox-later"]
    replay = ReplayEngine(repository)
    all_sources = ReplayRequest(case, "host_time", ALL_ARCHIVED)
    full = replay.run(all_sources)
    masked = replay.run(ReplayRequest(case, "host_time", WITHHOLD_DETECTOR, "aminer"))
    repeated = replay.run(all_sources)
    assert full["run_id"] != repeated["run_id"]
    for key in ("config_fingerprint", "ranked", "timeline", "candidate_membership_sha256"):
        assert repeated[key] == full[key]
    assert masked["case"] == full["case"]
    assert masked["anchor"]["from_withheld_detector"]
    assert masked["anchor"]["observation"] == full["anchor"]["observation"]
    assert masked["candidate_count"] < full["candidate_count"]
    assert masked["candidate_membership_sha256"] != full["candidate_membership_sha256"]

    checked = 0
    for result in (full, masked):
        assert result["status"] == "success" and result["selected_count"] == case.budget_k
        ordered = [result["ranked"][rank - 1] for rank in result["timeline"]]
        timeline = [(item["observation"]["event_time_s"], item["rank"], item["unit_id"]) for item in ordered]
        assert timeline == sorted(timeline)
        assert len(set(item["unit_id"] for item in result["ranked"])) == case.budget_k
        for entry in result["ranked"]:
            observation = entry["observation"]
            assert case.window_start_s <= observation["event_time_s"] < case.window_end_s
            assert observation["detector"] != result["withheld_detector"]
            assert case.anchor_record_id not in {member["record_id"] for member in entry["members"]}
            for member in entry["members"]:
                raw = repository.read_raw(member["record_id"])
                assert asdict(raw.locator) == member["locator"]
                checked += 1
    print(f"Verified both real baseline conditions, deterministic replay and {checked:,} selected citations")
