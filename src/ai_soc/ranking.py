"""Observation-only ranking for the archived incident replay."""

from ai_soc.evidence import ObservedAlert

BASELINES = ("host_time", "time_only")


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
