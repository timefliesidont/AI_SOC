import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from zipfile import ZipFile

import pytest

from ai_soc import ait_import
from ai_soc.ait_import import CorpusSpec, build_snapshot, verify_inputs
from ai_soc.contracts import file_sha256
from ai_soc.evidence import DETECTORS, EvidenceRepository

RAW_PAYLOADS = (
    b'{"rule":{"description":"Repeat"},"agent":{"ip":"192.0.2.1"},"message":"first"}\r\n',
    b'{"rule":{"description":"Repeat"},"agent":{"ip":"192.0.2.1"},"message":"second"}\n',
    b'{"rule":{"description":"Suricata: Fixture"},"agent":{"ip":"192.0.2.1"},'
    b'"data":{"timestamp":"1970-01-01T00:02:00.123+0000",'
    b'"src_ip":"2001:0db8::1","dest_ip":"invalid"}}\n',
    b'{"AnalysisComponent":{"AnalysisComponentName":"Fixture"},"AMiner":{"ID":"192.0.2.2"},'
    b'"LogData":{"DetectionTimestamp":[110.1,130.9]}}',
)
NORMALIZED_HEADER = "time,name,ip,host,short,time_label,event_label\n"
NORMALIZED_ROWS = (
    "110,Wazuh: Repeat,192.0.2.1,Probe,W-Repeat,phase,fixture_event\n",
    "110,Wazuh: Repeat,192.0.2.1,PROBE,W-Repeat,phase,-\n",
    "120,Suricata: Fixture,192.0.2.1, probe ,S-Fixture,phase,-\n",
    "130,Fixture,192.0.2.2,,A-Fixture,phase,-\n",
)


@pytest.fixture
def corpus(tmp_path):
    with ZipFile(tmp_path / "ait_ads.zip", "w") as archive:
        archive.writestr("fixture_wazuh.json", b"".join(RAW_PAYLOADS[:3]))
        archive.writestr("fixture_aminer.json", RAW_PAYLOADS[3])
    (tmp_path / "labels.csv").write_text("scenario,attack,start,end\nfixture,phase,100.25,140.5\n")
    _write_normalized(tmp_path, NORMALIZED_ROWS)
    return tmp_path, _write_manifest(tmp_path)


def _write_normalized(root, rows):
    with ZipFile(root / "alerts_csv.zip", "w") as archive:
        archive.writestr("alerts_csv/fixture_alerts.txt", NORMALIZED_HEADER + "".join(rows))


def _write_manifest(root):
    manifest = {
        "schema_version": 1,
        "dataset_release_id": "synthetic-fixture-v1",
        "input_sha256": {
            name: file_sha256(root / name) for name in ("ait_ads.zip", "alerts_csv.zip", "labels.csv")
        },
        "scenarios": {"fixture": {"rows_by_detector": {"aminer": 1, "suricata": 1, "wazuh": 2},
                                  "phase_windows": 1}},
    }
    path = root / "inputs.json"
    path.write_text(json.dumps(manifest))
    return path


def test_cli_build_publishes_read_only_observations_and_exact_raw_lines(corpus):
    root, config = corpus
    snapshot = root / "snapshot with spaces #1"
    command = [sys.executable, "-m", "ai_soc", "data"]
    inputs = ["--input-dir", str(root), "--manifest", str(config)]
    checked = subprocess.run([*command, "verify", *inputs], check=True, capture_output=True)
    built = subprocess.run(
        [*command, "build", *inputs, "--snapshot-dir", str(snapshot)], check=True, capture_output=True,
    )
    manifest = json.loads(built.stdout)
    assert manifest == json.loads((snapshot / "manifest.json").read_bytes())
    assert manifest["snapshot_id"] == json.loads(checked.stdout)["snapshot_id"]
    assert manifest["raw_rows_by_member"] == {"fixture_wazuh.json": 3, "fixture_aminer.json": 1}
    for name, file in manifest["files"].items():
        assert file["sha256"] == file_sha256(snapshot / name)
    assert not list(root.glob(".snapshot*.staging-*"))

    repository = EvidenceRepository(snapshot)
    observations = list(repository.iter_observations("fixture", (110, 131), DETECTORS))
    assert [item.event_time_s for item in observations] == [110, 110, 120, 130]
    assert len({item.record_id for item in observations}) == 4
    assert {item.reporting_host for item in observations} == {"probe", None}
    raw = [repository.read_raw(item.record_id) for item in observations]
    assert {record.payload for record in raw} == set(RAW_PAYLOADS)
    assert repository.get_anchor(observations[0].record_id) == observations[0]
    assert [(item.src_ip, item.dest_ip) for item in observations] == [
        (None, None), (None, None), ("2001:db8::1", None), (None, None),
    ]
    masked = list(repository.iter_observations("fixture", (110, 130), {"wazuh", "aminer"}))
    assert masked == observations[:2]
    with pytest.raises(LookupError):
        repository.read_raw("0" * 64)

    with closing(repository._connect()) as database:
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            database.execute("DELETE FROM observations")
        with pytest.raises(sqlite3.OperationalError, match="no such table"):
            database.execute("SELECT * FROM source_labels")
    with closing(sqlite3.connect(snapshot / "references.sqlite")) as references:
        assert references.execute("SELECT count(*) FROM source_labels").fetchone() == (4,)
        labels = dict(references.execute("SELECT record_id, event_label FROM source_labels"))
        first_record = next(record for record in raw if record.payload == RAW_PAYLOADS[0])
        assert labels[first_record.record_id] == "fixture_event"
        assert references.execute("SELECT * FROM phase_windows").fetchall() == [
            ("fixture", "phase", 100.25, 140.5),
        ]


def test_hash_mismatch_stops_before_staging(corpus):
    root, config = corpus
    (root / "labels.csv").write_text("corrupt")
    with pytest.raises(ValueError, match="Input SHA-256 mismatch for labels.csv"):
        build_snapshot(root, CorpusSpec.from_path(config), root / "snapshot")
    assert not list(root.glob("*snapshot*"))


@pytest.mark.parametrize(("rows", "reason"), [
    ((NORMALIZED_ROWS[2], *NORMALIZED_ROWS[1:]), "order mismatch"),
    ((*NORMALIZED_ROWS[:2], NORMALIZED_ROWS[2].replace("120", "121"), NORMALIZED_ROWS[3]),
     "timestamp mismatch"),
    (NORMALIZED_ROWS[:-1], "Normalized rows ended"),
    ((*NORMALIZED_ROWS, NORMALIZED_ROWS[-1]), "surplus rows"),
])
def test_invalid_join_cannot_publish(corpus, rows, reason):
    root, _ = corpus
    _write_normalized(root, rows)
    config = _write_manifest(root)
    with pytest.raises(ValueError, match=reason):
        build_snapshot(root, CorpusSpec.from_path(config), root / "snapshot")
    assert not (root / "snapshot").exists()


def test_duplicate_zip_member_is_rejected(corpus):
    root, _ = corpus
    with ZipFile(root / "ait_ads.zip", "a") as duplicate:
        with pytest.warns(UserWarning, match="Duplicate name"):
            duplicate.writestr("fixture_wazuh.json", b"duplicate")
    config = _write_manifest(root)
    with pytest.raises(ValueError, match="Duplicate member"):
        verify_inputs(root, CorpusSpec.from_path(config))


def test_interrupt_keeps_staging_unpublished_and_retry_succeeds(corpus, monkeypatch):
    root, config = corpus
    snapshot = root / "snapshot"
    spec = CorpusSpec.from_path(config)
    original_join = ait_import._joined_rows

    def interrupt_after_one_row(*args):
        with closing(original_join(*args)) as rows:
            yield next(rows)
            raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(ait_import, "_joined_rows", interrupt_after_one_row)
        patch.setattr(ait_import, "BATCH_ROWS", 1)
        with pytest.raises(KeyboardInterrupt):
            build_snapshot(root, spec, snapshot)

    assert not snapshot.exists()
    staging, = root.glob(".snapshot.staging-*")
    diagnostic = json.loads((staging / "failure.json").read_text())
    assert diagnostic["error"] == "KeyboardInterrupt"
    manifest = build_snapshot(root, spec, snapshot)
    assert EvidenceRepository(snapshot).snapshot_id == manifest["snapshot_id"]
    with pytest.raises(FileExistsError):
        build_snapshot(root, spec, snapshot)


def test_repository_rejects_tampered_evidence_with_same_file_size(corpus):
    root, config = corpus
    snapshot = root / "snapshot"
    build_snapshot(root, CorpusSpec.from_path(config), snapshot)
    evidence = snapshot / "evidence.sqlite"
    evidence.chmod(0o600)
    with evidence.open("r+b") as store:
        store.write(b"!")
    with pytest.raises(ValueError, match="published size or digest"):
        EvidenceRepository(snapshot)
