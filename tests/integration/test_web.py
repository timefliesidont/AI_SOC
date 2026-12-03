from dataclasses import asdict, replace

import pytest

from ai_soc.artifacts import write_json
from ai_soc.contracts import GROUP_POLICY
from ai_soc.evidence import RawRecord
from ai_soc.replay import CasePreset
from ai_soc.web import app as browser
from test_replay import FixtureRepository

ORIGIN = {"Origin": "http://localhost"}


@pytest.fixture
def web_case(tmp_path, monkeypatch):
    repository = FixtureRepository()
    anchor = repository.add(100, "aminer", "Anchor")
    allowed = repository.add(101, "wazuh", "<script>example</script>")
    hidden = repository.add(102, "aminer", "Withheld")
    extra = repository.add(103, "suricata", "Outside budget")
    repository.read_raw = lambda identity: RawRecord(
        identity, repository.locators[identity], b'{"data":"<script>example</script>"}\n',
    )
    case = CasePreset("fixture", repository.snapshot_id, "fixture", anchor.record_id, 100, 110, 1, GROUP_POLICY)
    empty = replace(case, case_id="empty", window_end_s=101)
    catalog = tmp_path / "cases.json"
    write_json(catalog, {"schema_version": 1, "cases": [asdict(case), asdict(empty)]})
    monkeypatch.setattr(browser, "EvidenceRepository", lambda path: repository)
    return tmp_path, catalog, repository, anchor, allowed, hidden, extra


def test_source_inspection_is_in_run_and_inert(web_case):
    root, catalog, repository, anchor, allowed, hidden, extra = web_case
    client = browser.create_app(root, catalog, root / "runs").test_client()
    payload = dict(case_id="fixture", method="host_time", condition="withhold_detector", detector="aminer")
    response = client.post("/api/v1/replays", json=payload, headers=ORIGIN)
    assert response.status_code == 201
    run = response.get_json()
    path = f"/api/v1/runs/{run['run_id']}"
    assert client.get(f"{path}/records/{anchor.record_id}").status_code == 200
    assert client.get(f"{path}/records/{allowed.record_id}").status_code == 200
    assert client.get(f"{path}/records/{hidden.record_id}").status_code == 404
    assert client.get(f"{path}/records/{extra.record_id}").status_code == 404
    assert client.get(f"{path}/export").get_json() == run
    html = client.get("/", query_string={"run": run["run_id"], "record": allowed.record_id})
    assert html.status_code == 200
    assert b"&lt;script&gt;example&lt;/script&gt;" in html.data
    assert b"<script>example</script>" not in html.data
    assert b"The supplied anchor remains available" in html.data
    assert "frame-ancestors 'none'" in html.headers["Content-Security-Policy"]
    assert client.get("/", query_string={"run": run["run_id"], "record": extra.record_id}).status_code == 404


def test_only_loopback_and_same_origin_requests_enter_the_app(web_case):
    root, catalog, *_ = web_case
    client = browser.create_app(root, catalog, root / "runs").test_client()
    payload = dict(case_id="fixture", method="host_time", condition="all_archived")
    assert client.get("/", environ_overrides={"REMOTE_ADDR": "198.51.100.12"}).status_code == 403
    assert client.get("/", base_url="http://elsewhere.invalid").status_code == 403
    assert client.post("/api/v1/replays", json=payload).status_code == 403
    assert client.post("/api/v1/replays", json=payload, headers={"Origin": "http://elsewhere.invalid"}).status_code == 403
    assert client.post("/api/v1/replays", json=payload | {"snapshot_dir": "/outside"}, headers=ORIGIN).status_code == 400


def test_empty_result_and_missing_snapshot_have_distinct_browser_states(web_case, monkeypatch):
    root, catalog, *_ = web_case
    client = browser.create_app(root, catalog, root / "runs").test_client()
    form = {"case_id": "empty", "method": "host_time", "withhold": "aminer"}
    empty = client.post("/", data=form, headers=ORIGIN, follow_redirects=True)
    assert empty.status_code == 200
    assert b"0 of 1 slots" in empty.data
    assert b"No eligible evidence in this window" in empty.data

    def missing(_):
        raise FileNotFoundError("Missing snapshot input")

    monkeypatch.setattr(browser, "EvidenceRepository", missing)
    client = browser.create_app(root, catalog, root / "runs").test_client()
    failed = client.post("/", data=form, headers=ORIGIN, follow_redirects=True)
    assert b"Replay failed. Missing snapshot input" in failed.data
    assert b"No eligible evidence in this window" not in failed.data
