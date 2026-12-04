"""Verify one paired real-case replay without loading evaluation references."""

import argparse
import json
import subprocess
import sys
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from zipfile import ZipFile

from ai_soc.contracts import file_sha256
from ai_soc.evidence import EvidenceRepository
from ai_soc.replay import load_cases, unit_id
from ai_soc.web.app import create_app

CATALOG = Path("configs/baseline_smoke_v1.json")
CASE_ID = "fox-later"
MASK = "aminer"
ORIGIN = {"Origin": "http://localhost"}
STABLE_KEYS = ("method", "condition", "withheld_detector", "status", "case", "scorer_id", "feature_schema_id",
               "config_fingerprint", "candidate_membership_sha256", "candidate_count", "candidate_member_count",
               "selected_count", "evidence_status", "anchor", "ranked", "timeline")


def verify(snapshot, archive_path, models, output):
    output.mkdir(parents=True, exist_ok=False)
    case = load_cases(CATALOG)[CASE_ID]
    client = create_app(snapshot, CATALOG, output / "browser", models).test_client()
    payload = {"case_id": case.case_id, "detector": MASK}
    response = client.post("/api/v1/comparisons", json=payload, headers=ORIGIN)
    assert response.status_code == 201, response.status_code
    browser = response.get_json()
    download = client.get(f"/api/v1/comparisons/{browser['comparison_id']}/export")
    assert download.status_code == 200 and download.get_json() == browser
    assert "attachment" in download.headers["Content-Disposition"]

    args = [sys.executable, "-m", "ai_soc", "compare", "--case", case.case_id, "--withhold", MASK,
            "--scorer", browser["scorer_id"], "--models-dir", str(models), "--snapshot-dir", str(snapshot)]
    for directory in ("cli", "repeat"):
        with (output / f"{directory}.local.json").open("w", encoding="utf-8") as stdout:
            subprocess.run(args + ["--run-dir", str(output / directory)], check=True, stdout=stdout)
        other = json.loads((output / f"{directory}.local.json").read_bytes())
        assert browser["config_fingerprint"] == other["config_fingerprint"]
        for expected, observed in zip(browser["runs"], other["runs"], strict=True):
            assert all(expected[k] == observed[k] for k in STABLE_KEYS)

    repo = EvidenceRepository(snapshot)
    anchor = repo.get_anchor(case.anchor_record_id)
    anchor_unit = unit_id(anchor, case.review_unit_policy_id)
    expected_by_member = defaultdict(dict)
    coverage = []
    for result in browser["runs"]:
        available = {unit["unit_id"] for unit in result["ranked"]}
        assert len(available) == result["selected_count"] == case.budget_k and anchor_unit not in available
        assert result["anchor"]["observation"] == asdict(anchor)
        assert result["anchor"]["from_withheld_detector"] == bool(result["withheld_detector"])
        seconds = [result["ranked"][rank - 1]["observation"]["event_time_s"] for rank in result["timeline"]]
        assert seconds == sorted(seconds)
        citations = [{"record_id": case.anchor_record_id, "locator": result["anchor"]["locator"]}]
        for unit in result["ranked"]:
            observation = unit["observation"]
            for member in unit["members"]:
                actual = repo.get_anchor(member["record_id"])
                assert actual.scenario_id == case.scenario_id
                assert case.window_start_s <= actual.event_time_s < case.window_end_s
                assert actual.detector != result["withheld_detector"] and actual.detector == observation["detector"]
                assert unit_id(actual, case.review_unit_policy_id) == unit["unit_id"]
                citations.append(member)
        for citation in citations:
            locator = citation["locator"]
            expected_by_member[locator["member"]][locator["line"]] = citation
        sample_group = next(unit for unit in result["ranked"] if unit["member_count"] > 1)
        for citation in (citations[0], sample_group["members"][0], sample_group["members"][-1]):
            url = f"/api/v1/runs/{result['run_id']}/records/{citation['record_id']}"
            observed = client.get(url)
            assert observed.status_code == 200 and observed.get_json()["locator"] == citation["locator"]
        coverage.append({"method": result["method"], "condition": result["condition"],
                         "candidate_count": result["candidate_count"], "selected_count": result["selected_count"],
                         "citation_occurrences": len(citations), "elapsed_s": result["elapsed_s"]})

    assert browser["runs"][0]["candidate_membership_sha256"] == browser["runs"][1]["candidate_membership_sha256"]
    assert browser["runs"][2]["candidate_membership_sha256"] == browser["runs"][3]["candidate_membership_sha256"]
    archive_sha256 = file_sha256(archive_path)
    assert all(citation["locator"]["archive_sha256"] == archive_sha256
               for lines in expected_by_member.values() for citation in lines.values())
    resolved = 0
    with ZipFile(archive_path) as archive:
        for member, expected in sorted(expected_by_member.items()):
            with archive.open(member) as source:
                for line, original in enumerate(source, 1):
                    if line not in expected:
                        continue
                    citation = expected.pop(line)
                    record = repo.read_raw(citation["record_id"])
                    assert asdict(record.locator) == citation["locator"] and record.payload == original
                    resolved += 1
                    if not expected:
                        break
            assert not expected, member

    missing = create_app(snapshot, CATALOG, output / "missing", output / "no-models").test_client()
    failure = missing.post("/api/v1/comparisons", json=payload, headers=ORIGIN)
    assert failure.status_code == 422
    assert [cell["status"] for cell in failure.get_json()["runs"]] == ["success", "failed"] * 2
    assert [cell["reason"]["code"] for cell in failure.get_json()["runs"] if cell["reason"]] == ["scorer_unavailable"] * 2
    return {"case_id": CASE_ID, "withheld_detector": MASK, "scorer_id": browser["scorer_id"],
            "config_fingerprint": browser["config_fingerprint"], "cells": coverage,
            "unique_citations_resolved_from_original_archive": resolved,
            "archival_source_route_samples": 12, "reproductions": 2, "missing_diagnostic": "scorer_unavailable"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-dir", type=Path, default=Path("data/snapshots/ait-ads-v1"))
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--models-dir", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    options = parser.parse_args()
    print(json.dumps(verify(options.snapshot_dir, options.archive, options.models_dir, options.run_dir),
                     indent=2, sort_keys=True))
