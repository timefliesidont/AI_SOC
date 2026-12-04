"""Loopback-only investigation view and source inspection endpoints."""

import ipaddress
import json
import re
import sqlite3
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for

from ai_soc.artifacts import save_comparison, write_json
from ai_soc.evidence import DETECTORS, EvidenceRepository
from ai_soc.model_registry import registered_scorer
from ai_soc.ranking import CONTEXT
from ai_soc.replay import ALL_ARCHIVED, WITHHOLD_DETECTOR, ReplayError, ReplayRequest, load_cases, replay_result, run_comparison

DETECTOR_NAMES = {"aminer": "AMiner", "suricata": "Suricata", "wazuh": "Wazuh"}
METHOD_NAMES = {"host_time": "Host and time", "time_only": "Time only", CONTEXT: "Learned context"}
MEMBER_PAGE_SIZE = 24


def _loopback(address: str | None) -> bool:
    if not address:
        return False
    try:
        return ipaddress.ip_address(address).is_loopback
    except ValueError:
        return False


def _utc(second: int, pattern: str = "%d %b %Y · %H:%M:%S UTC") -> str:
    return datetime.fromtimestamp(second, timezone.utc).strftime(pattern)


def _locator_in_run(run: dict, record_id: str):
    anchor = run.get("anchor")
    if anchor and anchor["observation"]["record_id"] == record_id:
        return anchor["locator"], None
    for entry in run["ranked"]:
        for member in entry["members"]:
            if member["record_id"] == record_id:
                return member["locator"], entry
    abort(404)


def create_app(snapshot_dir: Path, catalog_path: Path, run_dir: Path, models_dir: Path | None = None) -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    app.jinja_env.filters["utc"] = _utc
    app.jinja_env.globals.update(detector_names=DETECTOR_NAMES, method_names=METHOD_NAMES)
    cases = load_cases(catalog_path)
    repository = None
    startup_error = None
    try:
        repository = EvidenceRepository(snapshot_dir)
    except (OSError, ValueError, sqlite3.Error) as error:
        startup_error = str(error)

    @app.before_request
    def check_local_request():
        try:
            host = urlsplit(request.host_url).hostname
        except ValueError:
            abort(403)
        if not _loopback(request.remote_addr) or (host != "localhost" and not _loopback(host)):
            abort(403)
        if request.method == "POST":
            origin = request.headers.get("Origin")
            if origin != request.host_url.rstrip("/"):
                abort(403)

    @app.after_request
    def restrict_content(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        )
        return response

    def saved_comparison(comparison_id):
        if re.fullmatch(r"[0-9a-f]{32}", comparison_id) is None:
            abort(404)
        try:
            comparison = json.loads((run_dir / "comparisons" / f"{comparison_id}.json").read_bytes())
            case = cases[comparison["case"]["case_id"]]
            if (comparison["comparison_id"] != comparison_id or comparison["schema_version"] != 1
                or comparison["case"] != asdict(case) or len(comparison["runs"]) != 4):
                abort(404)
        except (OSError, ValueError, KeyError, TypeError):
            abort(404)
        return comparison

    def saved_run(run_id: str) -> dict:
        if re.fullmatch(r"[0-9a-f]{32}", run_id) is None:
            abort(404)
        try:
            result = json.loads((run_dir / f"{run_id}.json").read_bytes())
            case = cases[result["case"]["case_id"]]
            if result["run_id"] != run_id or result["schema_version"] != 1 or result["case"] != asdict(case):
                abort(404)
        except (OSError, ValueError, KeyError, TypeError):
            abort(404)
        return result

    def inspected_record(run: dict, record_id: str):
        if repository is None or run["status"] != "success" or repository.snapshot_id != run["snapshot_id"]:
            abort(404)
        expected, entry = _locator_in_run(run, record_id)
        try:
            raw = repository.read_raw(record_id)
            if expected != asdict(raw.locator):
                abort(409)
            return {"observation": asdict(repository.get_anchor(record_id)), "locator": expected,
                    "raw_text": raw.payload.decode("utf-8")}, entry
        except (LookupError, OSError, ValueError, sqlite3.Error):
            abort(409)

    def get_case(payload: dict):
        case_id = payload.get("case_id")
        if not isinstance(case_id, str) or case_id not in cases:
            raise ReplayError("unknown_case", "Choose a registered case")
        return cases[case_id]

    def resolve_inputs(case, method, scorer_id):
        snapshot_error = ReplayError("snapshot_unavailable", startup_error) if repository is None else None
        scorer, model_error = None, None
        if snapshot_error is None and method == CONTEXT:
            try:
                scorer = registered_scorer(models_dir, case, method, scorer_id)
            except ReplayError as error:
                model_error = error
        return scorer, snapshot_error, model_error

    def requested_scorer(payload):
        scorer_id = payload.get("scorer_id")
        if scorer_id is not None and (not isinstance(scorer_id, str) or re.fullmatch(r"[0-9a-f]{64}", scorer_id) is None):
            raise ReplayError("invalid_scorer", "Use a registered scorer's SHA-256 ID.")
        return scorer_id

    def run_request(payload: dict) -> dict:
        case = get_case(payload)
        method = payload.get("method")
        if not isinstance(method, str) or method not in METHOD_NAMES:
            raise ReplayError("invalid_method", "Choose a ranking method shown in the investigation.")
        detector = payload.get("detector")
        if detector is not None and not isinstance(detector, str):
            raise ReplayError("invalid_condition", "Choose one detector to withhold")
        replay = ReplayRequest(case, method, payload.get("condition"), detector)
        scorer, evidence_error, model_error = resolve_inputs(case, replay.method, requested_scorer(payload))
        result = replay_result(repository, replay, scorer, evidence_error or model_error)
        write_json(run_dir / f"{result['run_id']}.json", result)
        return result

    def compare_request(payload: dict) -> dict:
        case = get_case(payload)
        detector = payload.get("detector")
        if not isinstance(detector, str) or detector not in DETECTORS:
            raise ReplayError("invalid_condition", "Choose a detector to withhold for the comparison.")
        scorer, evidence_error, model_error = resolve_inputs(case, CONTEXT, requested_scorer(payload))
        comparison = run_comparison(repository, case, detector, scorer,
                                    snapshot_error=evidence_error, scorer_error=model_error)
        save_comparison(run_dir, comparison)
        return comparison

    def investigation(result=None, message=None, recovering=False, comparison=None):
        default_case = next(iter(cases), None)
        case_id = result["case"]["case_id"] if result else (
            default_case if recovering else request.args.get("case", default_case)
        )
        if case_id is not None and case_id not in cases:
            abort(404)
        case = cases.get(case_id)
        anchor = None
        if result and result["anchor"]:
            anchor = result["anchor"]["observation"]
        elif case and repository and case.snapshot_id == repository.snapshot_id:
            try:
                anchor = asdict(repository.get_anchor(case.anchor_record_id))
            except (OSError, LookupError, ValueError, sqlite3.Error) as error:
                message = str(error)
        record_id = request.args.get("record")
        inspection = None
        entry = None
        members = []
        member_page = 1
        member_pages = 1
        if result and record_id:
            inspection, entry = inspected_record(result, record_id)
            if entry:
                member_pages = (len(entry["members"]) + MEMBER_PAGE_SIZE - 1) // MEMBER_PAGE_SIZE
                default_page = next(index for index, member in enumerate(entry["members"])
                                    if member["record_id"] == record_id) // MEMBER_PAGE_SIZE + 1
                member_page = request.args.get("page", default_page, type=int)
                if not 1 <= member_page <= member_pages:
                    abort(404)
                start = (member_page - 1) * MEMBER_PAGE_SIZE
                members = entry["members"][start:start + MEMBER_PAGE_SIZE]
        timeline = [result["ranked"][rank - 1] for rank in result["timeline"]] if result else []
        return render_template("index.html", cases=cases, case=case, anchor=anchor, result=result,
                               comparison=comparison, learned_enabled=models_dir is not None,
                               timeline=timeline, inspection=inspection, entry=entry, members=members,
                               member_page=member_page, member_pages=member_pages,
                               inspection_rank=entry["rank"] if entry else None,
                               member_details_open="page" in request.args, message=message or startup_error)

    @app.route("/", methods=["GET", "POST"])
    def index():
        if request.method == "POST":
            withheld = request.form.get("withhold") or None
            try:
                result = run_request({"case_id": request.form.get("case_id"), "method": request.form.get("method"),
                                      "condition": WITHHOLD_DETECTOR if withheld else ALL_ARCHIVED, "detector": withheld})
            except ReplayError as error:
                return investigation(message=str(error)), 400
            return redirect(url_for("index", run=result["run_id"]), code=303)
        run_id = request.args.get("run")
        comparison_id = request.args.get("comparison")
        if comparison_id:
            comparison = saved_comparison(comparison_id)
            run_id = run_id or comparison["runs"][0]["run_id"]
            if run_id not in {cell["run_id"] for cell in comparison["runs"]}:
                abort(404)
            return investigation(saved_run(run_id), comparison=comparison)
        return investigation(saved_run(run_id) if run_id else None)

    @app.post("/comparisons")
    def compare_form():
        try:
            comparison = compare_request({"case_id": request.form.get("case_id"), "detector": request.form.get("withhold")})
        except ReplayError as error:
            return investigation(message=str(error)), 400
        return redirect(url_for("index", comparison=comparison["comparison_id"]), code=303)

    @app.post("/api/v1/replays")
    def api_replay():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict) or payload.keys() - {"case_id", "method", "condition", "detector", "scorer_id"}:
            return jsonify(error={"code": "invalid_request", "message": "Expected a replay request object"}), 400
        try:
            result = run_request(payload)
        except ReplayError as error:
            return jsonify(error={"code": error.code, "message": str(error)}), 400
        return jsonify(result), 201 if result["status"] == "success" else 422

    @app.post("/api/v1/comparisons")
    def api_comparison():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict) or payload.keys() - {"case_id", "detector", "scorer_id"}:
            return jsonify(error={"code": "invalid_request", "message": "Expected a comparison request object"}), 400
        try:
            comparison = compare_request(payload)
        except ReplayError as error:
            return jsonify(error={"code": error.code, "message": str(error)}), 400
        return jsonify(comparison), 201 if comparison["status"] == "success" else 422

    @app.get("/api/v1/runs/<run_id>/records/<record_id>")
    def api_record(run_id, record_id):
        record, _ = inspected_record(saved_run(run_id), record_id)
        return jsonify(record)

    @app.get("/api/v1/runs/<run_id>/export")
    def export(run_id):
        result = saved_run(run_id)
        response = jsonify(result)
        response.headers["Content-Disposition"] = f'attachment; filename="replay-{run_id}.json"'
        return response

    @app.get("/api/v1/comparisons/<comparison_id>/export")
    def export_comparison(comparison_id):
        response = jsonify(saved_comparison(comparison_id))
        response.headers["Content-Disposition"] = f'attachment; filename="comparison-{comparison_id}.json"'
        return response

    @app.errorhandler(404)
    @app.errorhandler(409)
    def unavailable(error):
        message = "This source is unavailable in the selected run." if error.code == 404 else (
            "The source failed its integrity check. Verify the snapshot and rerun the case."
        )
        if request.path.startswith("/api/"):
            return jsonify(error={"code": "source_unavailable", "message": message}), error.code
        return investigation(message=message, recovering=True), error.code

    return app


def serve(snapshot_dir: Path, catalog_path: Path, run_dir: Path, bind: str, port: int, models_dir: Path | None = None) -> None:
    if not _loopback(bind):
        raise ValueError("The investigation server must bind to a loopback address")
    create_app(snapshot_dir, catalog_path, run_dir, models_dir).run(host=bind, port=port, debug=False, use_reloader=False)
