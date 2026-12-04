"""Match a Suricata fast-log observation to its archived EVE emission."""

import json
import re
from datetime import datetime

FAST_CLOCK = "%m/%d/%Y-%H:%M:%S.%f"
FAST = re.compile(
    r"^(\S+)\s+\[\*\*\]\s+\[(\d+):(\d+):(\d+)\]"
    r".*\{([A-Za-z0-9]+)\}\s+(\S+)\s+->\s+(\S+)$"
)


def fast_key(record):
    if record.get("location") != "/var/log/suricata/fast.log":
        return None
    match = FAST.fullmatch(record.get("full_log", "").strip())
    if not match:
        return None
    clock, generator, signature, revision, protocol, source, target = match.groups()
    return clock, generator, signature, revision, protocol.upper(), source, target


def eve_key(record):
    data = record.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("alert"), dict):
        return None
    alert = data["alert"]
    needed = ("timestamp", "proto", "src_ip", "src_port", "dest_ip", "dest_port")
    if any(data.get(field) is None for field in needed) or any(
        alert.get(field) is None for field in ("gid", "signature_id", "rev")
    ):
        return None
    return (datetime.fromisoformat(data["timestamp"]).strftime(FAST_CLOCK),
            str(alert["gid"]), str(alert["signature_id"]), str(alert["rev"]), data["proto"].upper(),
            f'{data["src_ip"]}:{data["src_port"]}', f'{data["dest_ip"]}:{data["dest_port"]}')


def nearby_eve_index(repository, scenario, seconds, wanted, radius=30):
    """Read only windows near an observed fast alert, and retain exact full keys."""
    wanted = set(wanted)
    windows = []
    for second in sorted(set(seconds)):
        low, high = second - radius, second + radius + 1
        if windows and low < windows[-1][1]:
            windows[-1] = windows[-1][0], high
        else:
            windows.append((low, high))
    matches = {}
    for bounds in windows:
        for row in repository.iter_observations(scenario, bounds, {"suricata"}):
            candidate = eve_key(json.loads(repository.read_raw(row.record_id).payload))
            if candidate in wanted:
                matches.setdefault(candidate, []).append(row.record_id)
    return matches
