import json
import sqlite3
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from ai_soc.artifacts import write_json
from ai_soc.contracts import GROUP_POLICY, RECORD_POLICY, file_sha256, fingerprint
from ai_soc.research import review
from ai_soc.research.folds import audit_duplicates, check_partitions, nested_folds
from ai_soc.research.references import Phase, choose_anchor, load_protocol
from ai_soc.research.support import _negative_units

ROOT = Path(__file__).resolve().parents[2]


def test_anchor_lower_median_and_rejection_order():
    with closing(sqlite3.connect(":memory:")) as source:
        source.executescript("""
            ATTACH DATABASE ':memory:' AS evidence;
            CREATE TABLE evidence.observations (record_id, scenario_id, event_time_s, detector, signature,
                description, reporting_host, reporting_ip, src_ip, dest_ip);
            CREATE TABLE source_labels (record_id, time_label, event_label);
            """)
        records = [('a', 10, 'p'), ('b', 12, None), ('c', 12, 'p'), ('d', 14, 'p'), ('e', 16, 'p')]
        source.executemany("INSERT INTO evidence.observations VALUES (?, 'lab', ?, 'aminer', 'A', 'test', ?, NULL, NULL, NULL)", records)
        source.executemany("INSERT INTO source_labels VALUES (?, 'network_scans', 'dns_scan')", ((key,) for key, _, _ in records))
        phase = Phase(9, 20, "network_scans")
        arguments = source, "lab", [phase], [phase.name], {"dns_scan": phase.name}
        assert choose_anchor(*arguments, set())[0].record_id == "c"
        assert choose_anchor(*arguments, {"c"})[0].record_id == "b"
        assert choose_anchor(*arguments, {"b", "c"})[0].record_id == "a"
        overlap = Phase(11, 13, "wpscan")
        assert choose_anchor(source, "lab", [phase, overlap], [phase.name], {"dns_scan": phase.name}, set())[0].record_id == "d"


def test_label_blind_quarantine_matches_reordered_json_across_scenarios(tmp_path):
    raw = tmp_path / "ait_ads.zip"
    with ZipFile(raw, "w") as archive:
        archive.writestr("left_wazuh.json", b'{"rule":{"description":"fixture"},"value":1}\n')
        archive.writestr("right_wazuh.json", b'{"value":1,"rule":{"description":"fixture"}}\n')
        archive.writestr("left_aminer.json", b'{}\n')
        archive.writestr("right_aminer.json", b'{"different":true}\n')
    write_json(tmp_path / "manifest.json", {"snapshot_id": "synthetic", "input_sha256": {"ait_ads.zip": file_sha256(raw)},
                                           "rows_by_scenario_detector": {name: {"wazuh": 1, "aminer": 1}
                                                                         for name in ("left", "right")}})
    out = tmp_path / "audit"
    manifest = audit_duplicates(tmp_path, tmp_path, {"scenarios": ["left", "right"]}, out)
    assert manifest["duplicate_payload_count"] == 1
    assert manifest["quarantined_record_counts"] == {"left": 1, "right": 1}


def test_folds_keep_all_cases_in_scenario_and_holdout_labels_out():
    protocol = load_protocol(ROOT / "configs/evaluation_v1.json")
    scenarios = protocol["scenarios"]
    inventory = {f"{scenario}-early": {"record_reference_count": 1, "group_reference_count": 1}
                 for scenario in scenarios}
    for fold in nested_folds(scenarios):
        assert fold["test"] not in fold["refit"]
        for split in fold["inner"]:
            assert split["validation"] not in split["fit"]
            assert fold["test"] not in split["fit"]
    examples = {policy: {case: [("same-alert", 1), ("lookalike", 0)] for case in inventory}
                for policy in (GROUP_POLICY, RECORD_POLICY)}
    before = check_partitions(protocol, inventory, examples)
    for rows in examples.values():
        rows["fox-early"].clear()
    after = check_partitions(protocol, inventory, examples)
    fox = lambda report: [row for row in report["checks"] if row["fold_id"] == "holdout-fox"]
    assert len(before["checks"]) == 128
    assert not before["all_passed"]
    assert fox(before) == fox(after)


def test_negative_requires_every_payload_and_reuses_only_compatible_aliases():
    packet = {"kind": "distractor-fit", "case_id": "lab-early", "unit_id": "group", "members": [
        {"records": [{"record_id": "r1", "event_label": "-", "time_label": "false_positive"},
                     {"record_id": "r2", "event_label": "other", "time_label": "service_stop"}]},
        {"records": [{"record_id": "r3", "event_label": "-", "time_label": "false_positive"}]},
    ]}
    accepted = _negative_units([(packet, {"r1": "unrelated", "r3": "unknown"})],
                               {GROUP_POLICY: set(), RECORD_POLICY: set()})
    assert accepted[RECORD_POLICY]["lab-early"] == [("r1", 0)]
    assert accepted[GROUP_POLICY]["lab-early"] == []


def test_review_repeat_is_blinded_and_enforces_interval(tmp_path, monkeypatch):
    protocol = load_protocol(ROOT / "configs/evaluation_v1.json")
    public = {"schema_version": 1, "rubric_version": "step6-v1", "case_anchors": {"lab-early": {}},
              "packets": [{"packet_id": "original", "case_id": "lab-early", "kind": "group", "records": [{"record_id": "r1"}]}]}
    private = {"schema_version": 1, "stage": "pre-fit", "snapshot_id": "synthetic", "draft_case_sha256": "draft",
               "protocol_sha256": fingerprint(protocol), "packet_set_sha256": fingerprint(public), "index": {
                   "original": {"case_id": "lab-early", "kind": "distractor-fit", "unit_id": "unit", "members": []}}}
    initial_dir, repeated = tmp_path / "initial", tmp_path / "repeat"
    write_json(initial_dir / "packets.json", public)
    write_json(initial_dir / "index.private.json", private)
    review.prepare_repeat_review(initial_dir, protocol, repeated)
    submission = json.loads((repeated / "review-template.json").read_bytes())
    assert len(submission["decisions"]) == 1 and submission["decisions"][0]["packet_id"] != "original"
    submission |= {"reviewer": "one", "reviewed_at": "2026-12-01T12:00:00+00:00"}
    submission["decisions"][0]["records"][0] |= {"judgment": "unknown", "reason": "insufficient evidence"}
    initial = tmp_path / "initial-review.json"
    write_json(initial, private | {"reviewer": "one", "reviewed_at": "2026-12-01T00:00:00+00:00", "judgments": {
        "original": {"r1": {"judgment": "unknown"}},
    }})
    form = tmp_path / "form.json"
    write_json(form, submission)
    monkeypatch.setattr(review, "EvidenceRepository", lambda path: SimpleNamespace(snapshot_id="synthetic"))
    with pytest.raises(ValueError, match="48-hour"):
        review.import_review(tmp_path, repeated, form, protocol, tmp_path / "judgments.json", initial)
    result = review.import_review(tmp_path, repeated, form, protocol, tmp_path / "waived.json", initial,
                                  interval_waiver="D022")
    assert result["agreement"]["mode"] == "intra_review"
    assert result["agreement"]["interval_waiver"] == {"decision": "D022", "required_hours": 48,
                                                       "elapsed_seconds": 43200}
    submission["reviewer"] = "two"
    write_json(form, submission)
    with pytest.raises(ValueError, match="only to an early repeat by the same reviewer"):
        review.import_review(tmp_path, repeated, form, protocol, tmp_path / "judgments.json", initial,
                             interval_waiver="D022")
    result = review.import_review(tmp_path, repeated, form, protocol, tmp_path / "judgments.json", initial)
    assert result["agreement"]["mode"] == "independent"
    assert result["agreement"]["raw_agreement"] == 1.0
