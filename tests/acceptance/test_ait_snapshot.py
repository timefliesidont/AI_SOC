import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime
from itertools import islice
from pathlib import Path
from zipfile import ZipFile

import pytest

from ai_soc.ait_import import CorpusSpec
from ai_soc.contracts import file_sha256
from ai_soc.evidence import EvidenceRepository

pytestmark = pytest.mark.ait
ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def inputs():
    try:
        input_dir = Path(os.environ["AI_SOC_AIT_INPUT_DIR"]).resolve()
        snapshot = Path(os.environ["AI_SOC_AIT_SNAPSHOT_DIR"]).resolve()
    except KeyError:
        pytest.skip("Set AI_SOC_AIT_INPUT_DIR and AI_SOC_AIT_SNAPSHOT_DIR to run real AIT checks")
    repo = EvidenceRepository(snapshot)
    manifest = json.loads((snapshot / "manifest.json").read_bytes())
    return input_dir, snapshot, repo, manifest


def _upstream_audit():
    return json.loads((ROOT / "experiments/2026-12-04-implementation-preflight/summary.json").read_bytes())


def test_real_snapshot_counts_and_reference_isolation(inputs):
    input_dir, snapshot, _, manifest = inputs
    spec = CorpusSpec.from_path(ROOT / "configs/ait_ads_v1.json")
    assert manifest["input_sha256"] == spec.identity["input_sha256"]
    for name, digest in manifest["input_sha256"].items():
        assert file_sha256(input_dir / name) == digest
    assert manifest["rows_by_scenario_detector"] == {
        name: expected["rows_by_detector"] for name, expected in spec.scenarios.items()
    }
    assert manifest["phase_windows_by_scenario"] == {
        name: expected["phase_windows"] for name, expected in spec.scenarios.items()
    }
    evidence_path = (snapshot / "evidence.sqlite").as_uri()
    references_path = snapshot / "references.sqlite"
    assert file_sha256(references_path) == manifest["files"]["references.sqlite"]["sha256"]
    with (
        closing(sqlite3.connect(evidence_path + "?mode=ro", uri=True)) as evidence,
        closing(sqlite3.connect(references_path.as_uri() + "?mode=ro", uri=True)) as references,
    ):
        assert {name for name, in evidence.execute("SELECT name FROM sqlite_schema WHERE type='table'")} == {
            "observations", "raw_records",
        }
        columns = {row[1] for row in evidence.execute("PRAGMA table_info(observations)")}
        assert columns.isdisjoint({"event_label", "time_label", "phase_name"})
        detector_rows = evidence.execute(
            "SELECT scenario_id, detector, count(*) FROM observations GROUP BY scenario_id, detector"
        ).fetchall()
        assert {(scenario, detector): count for scenario, detector, count in detector_rows} == {
            (scenario, detector): count for scenario, detectors in manifest["rows_by_scenario_detector"].items()
            for detector, count in detectors.items()
        }
        member_rows = dict(evidence.execute("SELECT member, count(*) FROM raw_records GROUP BY member"))
        assert member_rows == manifest["raw_rows_by_member"]
        total = sum(member_rows.values())
        assert total == 2_655_821
        assert references.execute("SELECT count(*) FROM source_labels").fetchone() == (total,)
        assert dict(references.execute("SELECT scenario_id, count(*) FROM phase_windows GROUP BY scenario_id")) == (
            manifest["phase_windows_by_scenario"]
        )
        endpoints = dict(evidence.execute("""
            SELECT scenario_id, count(*) FROM observations
            WHERE detector = 'suricata' AND src_ip IS NOT NULL AND dest_ip IS NOT NULL
            GROUP BY scenario_id
        """))
        assert endpoints == {scenario: counts["suricata"] for scenario, counts in (
            manifest["rows_by_scenario_detector"].items()
        )}
        assert evidence.execute("""
            SELECT count(*) FROM observations
            WHERE detector != 'suricata' AND (src_ip IS NOT NULL OR dest_ip IS NOT NULL)
        """).fetchone() == (0,)
    print(f"Verified {total:,} observations, raw records and label rows, plus 79 phase windows")
    print(f"Both endpoint fields present in {sum(endpoints.values()):,} Suricata observations")


def test_all_preflight_anchors_resolve_to_original_bytes_and_time(inputs):
    input_dir, _, repository, manifest = inputs
    cases = _upstream_audit()["cases"]
    assert len(cases) == 16
    with ZipFile(input_dir / "ait_ads.zip") as archive:
        for case_id, case in sorted(cases.items()):
            anchor = case["anchor"]
            observation = repository.get_anchor(anchor["record_id"])
            result = repository.read_raw(observation.record_id)
            assert observation.scenario_id == case_id.rsplit("-", 1)[0]
            assert observation.detector == anchor["detector"]
            assert result.locator.archive_sha256 == manifest["input_sha256"]["ait_ads.zip"]
            assert (result.locator.member, result.locator.line) == (anchor["member"], anchor["line"])
            assert result.locator.raw_line_sha256 == anchor["raw_line_sha256"]
            with archive.open(anchor["member"]) as member:
                assert result.payload == next(islice(member, anchor["line"] - 1, None)), case_id
            raw = json.loads(result.payload)
            if observation.detector == "suricata":
                raw_time = int(datetime.fromisoformat(raw["data"]["timestamp"]).timestamp())
                assert observation.description == raw["rule"]["description"]
            else:
                assert observation.detector == "aminer"
                raw_time = int(raw["LogData"]["DetectionTimestamp"][-1])
                assert observation.description == raw["AnalysisComponent"]["AnalysisComponentName"]
            start, end, _ = anchor["phase"]
            assert start <= observation.event_time_s == raw_time < end, case_id
    print(f"{len(cases)} anchors matched original archive bytes, locator metadata and raw seconds")
