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


def test_comparison_preserves_masks_sources_and_stable_export(web_case, monkeypatch):
    from ai_soc.ranking import CONTEXT, FEATURE_SCHEMAS
    from ai_soc.replay import unit_id
    from ai_soc.research.metrics import recovery_counts
    from ai_soc.scorers import ContextScorer

    root, catalog, repository, anchor, allowed, hidden, extra = web_case
    alias = repository.add(allowed.event_time_s, allowed.detector, allowed.signature)
    model = ContextScorer("a" * 64, repository.snapshot_id, GROUP_POLICY, CONTEXT, FEATURE_SCHEMAS[CONTEXT],
                          0, 1, (-1, 0, 0, 0, 0, 0, 0, 0), 0)
    monkeypatch.setattr(browser, "registered_scorer", lambda *_: model)
    client = browser.create_app(root, catalog, root / "runs", root / "models").test_client()
    payload = {"case_id": "fixture", "detector": "aminer", "scorer_id": model.artifact_id}
    first = client.post("/api/v1/comparisons", json=payload, headers=ORIGIN)
    assert first.status_code == 201
    comparison = first.get_json()
    assert [(cell["method"], cell["condition"]) for cell in comparison["runs"]] == [
        ("host_time", "all_archived"), (CONTEXT, "all_archived"),
        ("host_time", "withhold_detector"), (CONTEXT, "withhold_detector"),
    ]
    assert [cell["scorer_id"] for cell in comparison["runs"]] == [None, model.artifact_id] * 2
    for a, b in (comparison["runs"][:2], comparison["runs"][2:]):
        assert a["candidate_membership_sha256"] == b["candidate_membership_sha256"]
        assert a["ranked"][0]["unit_id"] == b["ranked"][0]["unit_id"] == unit_id(allowed, GROUP_POLICY)
    for cell in comparison["runs"]:
        for record in (anchor, allowed, alias):
            url = f"/api/v1/runs/{cell['run_id']}/records/{record.record_id}"
            assert client.get(url).status_code == 200
        assert cell["anchor"]["from_withheld_detector"] == (cell["condition"] == "withhold_detector")
        assert extra.record_id not in {member["record_id"] for row in cell["ranked"] for member in row["members"]}
    export = client.get(f"/api/v1/comparisons/{comparison['comparison_id']}/export")
    assert export.get_json() == comparison
    repeat = client.post("/api/v1/comparisons", json=payload, headers=ORIGIN).get_json()
    assert repeat["config_fingerprint"] == comparison["config_fingerprint"]
    for a, b in zip(comparison["runs"], repeat["runs"]):
        assert (a["ranked"], a["timeline"]) == (b["ranked"], b["timeline"])
    page = client.get("/", query_string={"comparison": comparison["comparison_id"],
                                        "run": comparison["runs"][-1]["run_id"], "record": alias.record_id})
    assert page.status_code == 200 and b"Method comparison" in page.data
    assert b"Learned context" in page.data and b"2 group members" in page.data

    # This explicit synthetic reference is available only in the test assessor.
    full = {unit_id(allowed, GROUP_POLICY), unit_id(hidden, GROUP_POLICY)}
    visible = {unit_id(allowed, GROUP_POLICY)}
    ranked = {row["unit_id"] for row in comparison["runs"][-1]["ranked"]}
    counts = recovery_counts(len(full), len(visible), len(visible & ranked))
    assert (counts["full_reference_recall"], counts["visibility"], counts["survivor_recall"]) == (0.5, 0.5, 1)
    assert recovery_counts(2, 0, 0)["undefined_reasons"]["survivor_recall"] == "empty_visible_reference"


def test_sparse_comparison_and_missing_scorer_have_distinct_results(web_case):
    root, catalog, *_ = web_case
    client = browser.create_app(root, catalog, root / "runs", root / "models").test_client()
    payload = {"case_id": "empty", "detector": "aminer"}
    assert client.post("/api/v1/comparisons", json=payload).status_code == 403
    response = client.post("/api/v1/comparisons", json=payload, headers=ORIGIN)
    assert response.status_code == 422
    comparison = response.get_json()
    assert comparison["status"] == "incomplete"
    for baseline, learned in (comparison["runs"][:2], comparison["runs"][2:]):
        assert baseline["status"] == "success" and baseline["evidence_status"] == "empty"
        assert baseline["anchor"] and baseline["candidate_count"] == 0
        assert learned["status"] == "failed" and learned["reason"]["code"] == "scorer_unavailable"
        assert learned["candidate_count"] is None and learned["evidence_status"] is None
