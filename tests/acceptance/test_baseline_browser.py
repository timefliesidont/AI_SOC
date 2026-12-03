import os
from pathlib import Path

import pytest

from ai_soc.evidence import EvidenceRepository
from ai_soc.replay import WITHHOLD_DETECTOR, ReplayEngine, ReplayRequest, load_cases
from ai_soc.web.app import create_app

pytestmark = pytest.mark.ait
ROOT = Path(__file__).resolve().parents[2]


def test_real_browser_replay_matches_shared_cli_engine(tmp_path):
    if "AI_SOC_AIT_SNAPSHOT_DIR" not in os.environ:
        pytest.skip("Set AI_SOC_AIT_SNAPSHOT_DIR to exercise the real browser case")
    snapshot = Path(os.environ["AI_SOC_AIT_SNAPSHOT_DIR"])
    catalog = ROOT / "configs/baseline_smoke_v1.json"
    case = load_cases(catalog)["fox-later"]
    engine = ReplayEngine(EvidenceRepository(snapshot))
    expected = engine.run(ReplayRequest(case, "host_time", WITHHOLD_DETECTOR, "aminer"))
    client = create_app(snapshot, catalog, tmp_path).test_client()
    result = client.post("/api/v1/replays", json={"case_id": case.case_id, "method": "host_time",
                                                 "condition": WITHHOLD_DETECTOR, "detector": "aminer"},
                         headers={"Origin": "http://localhost"})
    assert result.status_code == 201
    observed = result.get_json()
    for key in ("ranked", "timeline", "candidate_membership_sha256", "config_fingerprint", "anchor"):
        assert observed[key] == expected[key]
    entry = next(item for item in observed["ranked"] if item["member_count"] > 1)
    member = entry["members"][1]
    response = client.get(f"/api/v1/runs/{observed['run_id']}/records/{member['record_id']}")
    assert response.status_code == 200
    assert response.get_json()["locator"] == member["locator"]
    print("Real browser and CLI engine matched ranks, chronology and source provenance")
