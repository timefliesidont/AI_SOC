"""Mask-first replay over an immutable evidence snapshot."""

import hashlib
import json
import re
import sqlite3
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass
from heapq import nsmallest
from itertools import chain, groupby
from operator import itemgetter
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from ai_soc.contracts import GROUP_POLICY, RECORD_POLICY, SCHEMA_VERSION, canonical_json, fingerprint
from ai_soc.contracts import require_schema_version, review_unit_id
from ai_soc.evidence import DETECTORS, EvidenceRepository, ObservedAlert
from ai_soc.ranking import BASELINES, CONTEXT, FEATURE_SCHEMAS, baseline_key
from ai_soc.scorers import ContextScorer

REVIEW_POLICIES = (GROUP_POLICY, RECORD_POLICY)
ALL_ARCHIVED = "all_archived"
WITHHOLD_DETECTOR = "withhold_detector"


class ReplayError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class CasePreset:
    case_id: str
    snapshot_id: str
    scenario_id: str
    anchor_record_id: str
    window_start_s: int
    window_end_s: int
    budget_k: int
    review_unit_policy_id: str

    def __post_init__(self) -> None:
        for name in (self.case_id, self.scenario_id):
            if not isinstance(name, str) or re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name) is None:
                raise ReplayError("invalid_case", "Invalid case or scenario ID")
        for digest in (self.snapshot_id, self.anchor_record_id):
            if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
                raise ReplayError("invalid_case", "Snapshot and anchor IDs must be SHA-256 digests")
        if any(type(bound) is not int for bound in (self.window_start_s, self.window_end_s)) or (
            not -(2**63) <= self.window_start_s < self.window_end_s < 2**63
        ):
            raise ReplayError("invalid_case", "Case window must be an ordered half-open integer interval")
        if type(self.budget_k) is not int or not 1 <= self.budget_k <= 50:
            raise ReplayError("invalid_case", "Case budget must be an integer from 1 through 50")
        if self.review_unit_policy_id not in REVIEW_POLICIES:
            raise ReplayError("invalid_case", "Unknown review unit policy")


def load_cases(path: Path) -> dict[str, CasePreset]:
    try:
        catalog = json.loads(path.read_bytes())
        require_schema_version(catalog["schema_version"])
        if not isinstance(catalog["cases"], list):
            raise ValueError("cases must be an array")
        cases = {}
        for fields in catalog["cases"]:
            case = CasePreset(**fields)
            if case.case_id in cases:
                raise ValueError(f"Duplicate case ID: {case.case_id!r}")
            cases[case.case_id] = case
        return cases
    except (KeyError, TypeError, ValueError) as error:
        raise ReplayError("invalid_catalog", f"Invalid case catalog: {error}") from error


@dataclass(frozen=True, slots=True)
class ReplayRequest:
    case: CasePreset
    method: str
    condition: str
    detector: str | None = None

    def __post_init__(self) -> None:
        if self.method not in (*BASELINES, *FEATURE_SCHEMAS):
            raise ReplayError("invalid_method", f"Unsupported ranking method: {self.method!r}")
        if self.condition == ALL_ARCHIVED and self.detector is None:
            return
        if self.condition == WITHHOLD_DETECTOR and self.detector in DETECTORS:
            return
        raise ReplayError("invalid_condition", "Use all archived sources or withhold one named detector")


@dataclass(frozen=True, slots=True)
class ReviewUnit:
    unit_id: str
    representative: ObservedAlert
    member_ids: tuple[str, ...]


def unit_id(record: ObservedAlert, policy: str) -> str:
    return review_unit_id(
        policy_id=policy, record_id=record.record_id, scenario_id=record.scenario_id,
        event_time_s=record.event_time_s, detector=record.detector, reporting_host=record.reporting_host,
        reporting_ip=record.reporting_ip, signature=record.signature,
    )


def build_units(records: Iterable[ObservedAlert], anchor: ObservedAlert, policy: str) -> Iterator[ReviewUnit]:
    """Yield permitted units in recorded-time and unit-ID order from a time-ordered stream."""
    if policy == RECORD_POLICY:
        for record in records:
            if record.record_id != anchor.record_id:
                yield ReviewUnit(record.record_id, record, (record.record_id,))
        return
    anchor_id = unit_id(anchor, policy)
    for _, observations in groupby(records, key=lambda record: record.event_time_s):
        groups = {}
        for record in observations:
            identity = unit_id(record, policy)
            if identity != anchor_id:
                groups.setdefault(identity, []).append(record)
        for identity, members in sorted(groups.items()):
            members.sort(key=lambda record: record.record_id)
            yield ReviewUnit(identity, members[0], tuple(record.record_id for record in members))


def case_units(repository: EvidenceRepository, case: CasePreset, detector: str | None = None):
    if repository.snapshot_id != case.snapshot_id:
        raise ReplayError("snapshot_mismatch", "The case belongs to another snapshot")
    try:
        anchor = repository.get_anchor(case.anchor_record_id)
    except LookupError as error:
        raise ReplayError("anchor_unavailable", str(error)) from error
    bounds = case.window_start_s, case.window_end_s
    if anchor.scenario_id != case.scenario_id or not bounds[0] <= anchor.event_time_s < bounds[1]:
        raise ReplayError("invalid_case", "The supplied anchor is outside the case scenario or window")
    observations = repository.iter_observations(case.scenario_id, bounds, DETECTORS - {detector})
    return anchor, build_units(observations, anchor, case.review_unit_policy_id)


def _run_header(request: ReplayRequest) -> dict:
    case = asdict(request.case)
    return {
        "schema_version": SCHEMA_VERSION, "run_id": uuid4().hex,
        "snapshot_id": request.case.snapshot_id, "case": case, "case_fingerprint": fingerprint(case),
        "method": request.method, "condition": request.condition, "withheld_detector": request.detector,
        "scorer_id": None, "feature_schema_id": None,
    }


def failed_run(request: ReplayRequest, code: str, message: str, elapsed_s: float) -> dict:
    return _run_header(request) | {
        "status": "failed", "reason": {"code": code, "message": message}, "elapsed_s": elapsed_s,
        "config_fingerprint": None, "candidate_membership_sha256": None,
        "candidate_count": None, "candidate_member_count": None, "selected_count": 0,
        "evidence_status": None, "anchor": None, "ranked": [], "timeline": [],
    }


class ReplayEngine:
    def __init__(self, repository: EvidenceRepository) -> None:
        self.repository = repository

    def run(self, request: ReplayRequest, scorer: ContextScorer | None = None) -> dict:
        started = perf_counter()
        case = request.case
        if request.method in FEATURE_SCHEMAS:
            if scorer is None:
                raise ReplayError("scorer_unavailable", "Import the scorer for this case's scenario before running learned ranking.")
            if (scorer.snapshot_id, scorer.policy, scorer.model) != (case.snapshot_id, case.review_unit_policy_id, request.method):
                raise ReplayError("scorer_incompatible", "The scorer must match the case snapshot, review policy and method.")
        anchor, units = case_units(self.repository, case, request.detector)
        membership = hashlib.sha256()
        candidate_count = 0
        candidate_member_count = 0

        def scored_units():
            nonlocal candidate_count, candidate_member_count
            for unit in units:
                membership.update(canonical_json([unit.unit_id, unit.member_ids]) + b"\n")
                candidate_count += 1
                candidate_member_count += len(unit.member_ids)
                if request.method in BASELINES:
                    key = baseline_key(request.method, anchor, unit.representative, unit.unit_id)
                else:
                    key = scorer.rank_key(anchor, unit.representative, unit.unit_id)
                yield key, unit

        selected = nsmallest(case.budget_k, scored_units(), key=itemgetter(0))
        selected_ids = chain((anchor.record_id,), *(unit.member_ids for _, unit in selected))
        try:
            locators = self.repository.read_locators(selected_ids)
        except LookupError as error:
            raise ReplayError("source_unavailable", str(error)) from error
        ranked = []
        for rank, (rank_key, unit) in enumerate(selected, 1):
            observation = unit.representative
            ranked.append({
                "unit_id": unit.unit_id, "rank": rank, "observation": asdict(observation),
                "locator": asdict(locators[observation.record_id]), "member_count": len(unit.member_ids),
                "members": [{"record_id": member, "locator": asdict(locators[member])}
                            for member in unit.member_ids],
                "rank_key": list(rank_key),
            })
        chronological = sorted(ranked, key=lambda entry: (
            entry["observation"]["event_time_s"], entry["rank"], entry["unit_id"],
        ))
        header = _run_header(request)
        if request.method in FEATURE_SCHEMAS:
            header.update(scorer_id=scorer.artifact_id, feature_schema_id=scorer.feature_schema_id)
        membership_sha256 = membership.hexdigest()
        signature = {key: value for key, value in header.items() if key != "run_id"}
        signature["candidate_membership_sha256"] = membership_sha256
        status = "empty" if not selected else "underfilled" if len(selected) < case.budget_k else "filled"
        return header | {
            "status": "success", "reason": None, "elapsed_s": perf_counter() - started,
            "config_fingerprint": fingerprint(signature), "candidate_membership_sha256": membership_sha256,
            "candidate_count": candidate_count, "candidate_member_count": candidate_member_count,
            "selected_count": len(selected), "evidence_status": status,
            "anchor": {"observation": asdict(anchor), "locator": asdict(locators[anchor.record_id]),
                       "from_withheld_detector": anchor.detector == request.detector},
            "ranked": ranked, "timeline": [entry["rank"] for entry in chronological],
        }


def replay_result(repository, request: ReplayRequest, scorer=None, input_error: ReplayError | None = None) -> dict:
    started = perf_counter()
    try:
        if input_error is not None:
            raise input_error
        return ReplayEngine(repository).run(request, scorer)
    except ReplayError as error:
        return failed_run(request, error.code, str(error), perf_counter() - started)
    except (OSError, ValueError, sqlite3.Error) as error:
        return failed_run(request, "evidence_unavailable", str(error), perf_counter() - started)


def run_comparison(repository, case: CasePreset, detector: str, scorer=None, *,
                   snapshot_error: ReplayError | None = None, scorer_error: ReplayError | None = None) -> dict:
    if detector not in DETECTORS:
        raise ReplayError("invalid_condition", "Choose a detector to withhold for the comparison.")
    runs = []
    for condition, withheld in ((ALL_ARCHIVED, None), (WITHHOLD_DETECTOR, detector)):
        for method in ("host_time", CONTEXT):
            request = ReplayRequest(case, method, condition, withheld)
            inputs = snapshot_error or (scorer_error if method == CONTEXT else None)
            runs.append(replay_result(repository, request, scorer, inputs))
    for a, b in ((runs[0], runs[1]), (runs[2], runs[3])):
        if a["status"] == b["status"] == "success" and a["candidate_membership_sha256"] != b["candidate_membership_sha256"]:
            raise ReplayError("candidate_mismatch", "The two methods did not receive the same eligible evidence.")
    shared = {
        "schema_version": SCHEMA_VERSION, "case": asdict(case), "withheld_detector": detector,
        "scorer_id": scorer.artifact_id if scorer is not None else None,
        "status": "success" if all(run["status"] == "success" for run in runs) else "incomplete",
    }
    bindings = [{"method": run["method"], "condition": run["condition"],
                 "config_fingerprint": run["config_fingerprint"],
                 "failure_code": run["reason"]["code"] if run["reason"] else None} for run in runs]
    return shared | {"comparison_id": uuid4().hex, "config_fingerprint": fingerprint(shared | {"runs": bindings}),
                     "runs": runs}
