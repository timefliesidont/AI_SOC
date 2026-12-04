"""Observation-only ranking for the archived incident replay."""

from dataclasses import dataclass
from math import log1p

from ai_soc.contracts import GROUP_POLICY, RECORD_POLICY
from ai_soc.evidence import ObservedAlert

BASELINES = ("host_time", "time_only")
CONTEXT = "logistic_context"
ABLATION = "logistic_context_ablation"
SIGNATURE = "signature_only"
FEATURE_NAMES = (
    "log_abs_dt", "after_anchor", "reporting_match", "reporting_available",
    "endpoint_overlap", "endpoint_available", "same_detector", "same_detector_signature",
)
FEATURE_SCHEMAS = {CONTEXT: "context-pair-v1", ABLATION: "context-pair-ablation-v1"}
LEARNED_VARIANTS = ((GROUP_POLICY, CONTEXT), (GROUP_POLICY, ABLATION), (RECORD_POLICY, CONTEXT))


@dataclass(frozen=True)
class SignatureScorer:
    artifact_id: str
    snapshot_id: str
    prior: float
    scores: dict[tuple[str, str], float]

    def rank_key(self, anchor, observation: ObservedAlert, identity: str) -> tuple:
        return -self.scores.get((observation.detector, observation.signature), self.prior), identity


def feature_names(method: str) -> tuple[str, ...]:
    if method not in FEATURE_SCHEMAS:
        raise ValueError("Unsupported contextual feature schema")
    return FEATURE_NAMES if method == CONTEXT else FEATURE_NAMES[:6]


def features(anchor: ObservedAlert, record: ObservedAlert) -> tuple[float, ...]:
    dt = record.event_time_s - anchor.event_time_s
    reporting_match, reporting_available = reporting_identity(anchor, record)
    anchor_endpoints = {anchor.src_ip, anchor.dest_ip} - {None}
    record_endpoints = {record.src_ip, record.dest_ip} - {None}
    same_detector = anchor.detector == record.detector
    return (
        log1p(abs(dt)), float(dt > 0), float(reporting_match), float(reporting_available),
        float(bool(anchor_endpoints & record_endpoints)), float(bool(anchor_endpoints and record_endpoints)),
        float(same_detector), float(same_detector and bool(anchor.signature) and anchor.signature == record.signature),
    )


def reporting_identity(anchor: ObservedAlert, record: ObservedAlert) -> tuple[bool, bool]:
    """Return whether reporting identity matches and whether it can be compared."""
    if anchor.reporting_ip and record.reporting_ip:
        return anchor.reporting_ip == record.reporting_ip, True
    if anchor.reporting_host and record.reporting_host:
        return anchor.reporting_host == record.reporting_host, True
    return False, False


def baseline_key(
    method: str, anchor: ObservedAlert, observation: ObservedAlert, unit_id: str,
) -> tuple:
    distance = abs(observation.event_time_s - anchor.event_time_s)
    if method == "time_only":
        return distance, unit_id
    if method == "host_time":
        matches, _ = reporting_identity(anchor, observation)
        return (0 if matches else 1), distance, unit_id
    raise ValueError(f"Unsupported baseline method: {method!r}")
