"""Read-only AIT-ADS case and adjudication-packet feasibility check."""

import csv
import hashlib
import io
import ipaddress
import json
import re
import sys
from collections import Counter, defaultdict
from contextlib import contextmanager
from datetime import datetime
from itertools import combinations
from pathlib import Path
from zipfile import ZipFile


CROSSWALK = {
    "dns_scan": "network_scans", "service_scan": "service_scans",
    "wpscan": "wpscan", "dirb": "dirb", "webshell_cmd": "webshell",
    "crack_passwords": "cracking", "online_cracking": "cracking",
    "escalated_sudo_command": "privilege_escalation",
}
STRATA = {
    "early": {"network_scans", "service_scans", "wpscan", "dirb"},
    "later": {"webshell", "cracking", "reverse_shell", "privilege_escalation"},
}
DETECTOR = {"A": "aminer", "S": "suricata", "W": "wazuh"}
MAIN_PHASES = set().union(*STRATA.values())


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()


def digest(value):
    return hashlib.sha256(value).hexdigest()


def canonical_ip(value):
    return str(ipaddress.ip_address(value)) if value else ""


def member_for(scenario, number, wazuh_member_size):
    if number <= wazuh_member_size:
        return f"{scenario}_wazuh.json", number
    return f"{scenario}_aminer.json", number - wazuh_member_size


def locator(archive_hash, member, line):
    return digest(f"{archive_hash}\n{member}\n{line}".encode())


@contextmanager
def normalized(archive, scenario):
    with archive.open(f"alerts_csv/{scenario}_alerts.txt") as rows:
        with io.TextIOWrapper(rows, encoding="utf-8", newline="") as stream:
            yield csv.DictReader(stream)


def key_for(row):
    return (int(row["time"]), DETECTOR[row["short"][0]], row["short"],
            row["host"].strip().lower(), canonical_ip(row["ip"]))


def strict_phase(row, windows, second):
    phase = CROSSWALK.get(row["event_label"])
    if not phase or phase != row["time_label"]:
        return None
    active = [(start, end, name) for start, end, name in windows
              if start <= second < end and name in MAIN_PHASES]
    return active[0] if len(active) == 1 and active[0][2] == phase else None


def proposed_anchors(norm, scenario, windows, wazuh_size, archive_hash):
    occupied = defaultdict(dict)
    with normalized(norm, scenario) as rows:
        for number, row in enumerate(rows, 1):
            second = int(row["time"])
            occurrence = strict_phase(row, windows, second)
            if occurrence is None:
                continue
            key = key_for(row)
            current = occupied[occurrence].get(second)
            if current and key > current["key"]:
                continue
            member, line = member_for(scenario, number, wazuh_size)
            record_id = locator(archive_hash, member, line)
            if current is None or (key, record_id) < (current["key"], current["record_id"]):
                occupied[occurrence][second] = {
                    "key": key, "record_id": record_id, "member": member, "line": line,
                    "event_label": row["event_label"], "phase": occurrence,
                }
    cases = {}
    for stratum, names in STRATA.items():
        selected = next((phase for phase in sorted(occupied) if phase[2] in names), None)
        if selected is not None:
            seconds = sorted(occupied[selected])
            seconds_position = (len(seconds) - 1) // 2
            cases[f"{scenario}-{stratum}"] = occupied[selected][seconds[seconds_position]]
    return cases


def group_id(scenario, key, record_id):
    if any(not field for field in key[1:]):
        return record_id
    second, detector, signature, host, address = key
    return digest(encode(["second-signature-v1", scenario, second, detector, host, address, signature]))


def raw_projection(record, member):
    if member.endswith("_aminer.json"):
        return ("aminer", record["AnalysisComponent"]["AnalysisComponentName"],
                canonical_ip(record["AMiner"]["ID"]), int(record["LogData"]["DetectionTimestamp"][-1]))
    name = record["rule"]["description"]
    if name.startswith("Suricata: "):
        time = int(datetime.fromisoformat(record["data"]["timestamp"]).timestamp())
        return "suricata", name, canonical_ip(record["agent"]["ip"]), time
    return "wazuh", f"Wazuh: {name}", canonical_ip(record["agent"]["ip"]), None


def duplicate_lookup_key(member, record):
    if member.endswith("_aminer.json"):
        return ("aminer", record["LogData"]["DetectionTimestamp"][-1])
    detector = "suricata" if record["rule"]["description"].startswith("Suricata: ") else "wazuh"
    return (detector, record.get("@timestamp"), record.get("id"))


def collect(norm, raw, scenario, cases, windows, archive_hash):
    groups = defaultdict(dict)
    remaining_anchors = {case["record_id"]: case for case in cases.values()}
    first_observation = float("inf")
    last_observation = float("-inf")
    first_second = min(case["key"][0] for case in cases.values()) - 3600
    last_second = max(case["key"][0] for case in cases.values()) + 3600
    with normalized(norm, scenario) as rows:
        for member in (f"{scenario}_wazuh.json", f"{scenario}_aminer.json"):
            with raw.open(member) as stream:
                for line_number, payload in enumerate(stream, 1):
                    row = next(rows)
                    second = int(row["time"])
                    first_observation = min(first_observation, second)
                    last_observation = max(last_observation, second)
                    if not first_second <= second < last_second:
                        continue
                    key = key_for(row)
                    record_id = locator(archive_hash, member, line_number)
                    unit_id = group_id(scenario, key, record_id)
                    group = groups[key].setdefault(unit_id, {
                        "positive": False, "positive_count": 0, "positive_phase": None, "payloads": {},
                    })
                    occurrence = strict_phase(row, windows, second)
                    if occurrence is not None:
                        group["positive"] = True
                        group["positive_count"] += 1
                        group["positive_phase"] = occurrence[2]
                    if record_id in remaining_anchors:
                        case = remaining_anchors.pop(record_id)
                        record = json.loads(payload)
                        case["raw_projection_match"] = raw_projection(record, member) == (
                            key[1], row["name"], key[-1], second)
                        case["endpoints_or_embedded_log"] = (
                            all(record["data"].get(field) for field in ("src_ip", "dest_ip"))
                            if key[1] == "suricata"
                            else bool(record["LogData"]["RawLogData"][0])
                        )
                        case["raw_line_sha256"] = digest(payload)
                        case["raw"] = record
                    if group["positive"]:
                        group["payloads"].clear()
                        continue
                    if len(group["payloads"]) > 2:
                        continue
                    raw_hash = digest(payload)
                    representative = group["payloads"].get(raw_hash)
                    if representative is None:
                        group["payloads"][raw_hash] = {
                            "rows": [(member, line_number, record_id, row["event_label"])],
                            "raw": payload,
                        }
                    else:
                        representative["rows"].append((member, line_number, record_id, row["event_label"]))
        assert next(rows, None) is None
    assert not remaining_anchors, remaining_anchors.keys()
    return groups, first_observation, last_observation


def reference_counts(scenario, anchor, groups, first_observation, last_observation):
    start = anchor["key"][0] - 3600
    end = anchor["key"][0] + 3600
    anchor_unit = group_id(scenario, anchor["key"], anchor["record_id"])
    by_detector = Counter()
    phases = set()
    record_count = 0
    for key, units in groups.items():
        second, detector = key[:2]
        if not start <= second < end:
            continue
        for unit_id, group in units.items():
            if group["positive"]:
                record_count += group["positive_count"]
                if unit_id != anchor_unit:
                    by_detector[detector] += 1
                    phases.add(group["positive_phase"])
    return {
        "window_within_observed_time_range": first_observation <= start and end - 1 <= last_observation,
        "record_reference_count": record_count - 1,
        "group_reference_count": sum(by_detector.values()),
        "group_reference_by_detector": dict(by_detector),
        "group_reference_phases": sorted(phases),
    }


def choose_packets(scenario, case_id, anchor, groups):
    second, _, _, host, address = anchor["key"]
    anchor_unit = group_id(scenario, anchor["key"], anchor["record_id"])
    strata = defaultdict(list)
    for key, units in groups.items():
        group_second, detector, signature, candidate_host, candidate_ip = key
        if not second - 3600 <= group_second < second + 3600:
            continue
        same_identity = candidate_ip == address if address and candidate_ip else (
            host != "" and host == candidate_host)
        stratum = (detector, "same" if same_identity else "other_or_unknown",
                   "near" if abs(group_second - second) <= 300 else "far")
        for unit_id, group in units.items():
            if unit_id == anchor_unit or group["positive"] or len(group["payloads"]) > 2:
                continue
            order = digest(encode(["step6-v1", 20261203, "distractor-fit", scenario, case_id, unit_id]))
            strata[stratum].append((order, unit_id, signature, group))
    selected = []
    for stratum in strata:
        strata[stratum].sort(reverse=True)
    ordered_strata = sorted(strata)
    while len(selected) < 16 and any(strata.values()):
        for stratum in ordered_strata:
            if not strata[stratum]:
                continue
            _, unit_id, signature, group = strata[stratum].pop()
            selected.append({
                "unit_id": unit_id, "signature": signature, "stratum": stratum,
                "members": [{"raw": json.loads(item["raw"]), "locators": item["rows"]}
                            for item in group["payloads"].values()],
            })
            if len(selected) == 16:
                break
    return selected


def evidence_hint(scenario, signature, members):
    reasons = set()
    for member in members:
        labels = {row[3] for row in member["locators"]}
        record = member["raw"]
        if signature == "W-Sys-Cav":
            log = record.get("full_log", "")
            if (labels == {"-"} and record["rule"]["description"] == "ClamAV database update"
                    and re.search(r"\bfreshclam\[\d+\]:", log)
                    and "ClamAV update process started" in log):
                reasons.add("clamav_update")
                continue
        elif signature == "S-Flw-Apt":
            http = record.get("data", {}).get("http", {})
            if (labels == {"-"} and http.get("hostname") == "security.ubuntu.com"
                    and "apt" in http.get("http_user_agent", "").lower()
                    and http.get("http_method") == "GET" and http.get("url", "").startswith("/ubuntu/")):
                reasons.add("ubuntu_package_request")
                continue
        elif scenario == "harrison" and signature == "S-Dns-Qry3":
            queries = record.get("data", {}).get("dns", {}).get("query", [])
            rule = record.get("rule", {}).get("description", "")
            if (labels == {"dnsteal"} and len(queries) == 1
                    and queries[0].get("rrname", "").endswith(".biz")
                    and rule == "Suricata: Alert - ET INFO Observed DNS Query to .biz TLD"):
                reasons.add("documented_other_case")
                continue
        return None
    return next(iter(reasons)) if len(reasons) == 1 else None


def choose_reserve(scenario, cases, groups, packets_by_case):
    used = {packet["unit_id"] for packets in packets_by_case.values() for packet in packets}
    strata = defaultdict(list)
    for key, units in groups.items():
        second, _, signature, _, _ = key
        if signature not in {"W-Sys-Cav", "S-Flw-Apt", "S-Dns-Qry3"}:
            continue
        case_ids = sorted(case_id for case_id, anchor in cases.items()
                          if anchor["key"][0] - 3600 <= second < anchor["key"][0] + 3600)
        if not case_ids:
            continue
        for unit_id, group in units.items():
            if unit_id in used or group["positive"] or len(group["payloads"]) > 2:
                continue
            members = [{"raw": json.loads(item["raw"]), "locators": item["rows"]}
                       for item in group["payloads"].values()]
            reason = evidence_hint(scenario, signature, members)
            if reason is None:
                continue
            owner = case_ids[0]
            order = digest(encode(["step6-v1", 20261203, "distractor-reserve", scenario, owner, unit_id]))
            strata[reason].append((order, owner, unit_id, signature, members))
    for values in strata.values():
        values.sort(reverse=True)
    selected = defaultdict(list)
    remaining = 8
    while remaining and any(strata.values()):
        for reason in sorted(strata):
            if not strata[reason]:
                continue
            _, owner, unit_id, signature, members = strata[reason].pop()
            selected[owner].append({"unit_id": unit_id, "signature": signature, "members": members,
                                    "evidence_hint": reason})
            remaining -= 1
            if not remaining:
                break
    return selected


def cross_scenario_copies(raw, private):
    queries = defaultdict(set)
    for name, value in private.items():
        member = value["anchor"]["member"]
        record = value["anchor"]["raw"]
        queries[duplicate_lookup_key(member, record)].add(digest(encode(record)))
        for packet in value["packets"] + value["reserve"]:
            for item in packet["members"]:
                member = item["locators"][0][0]
                record = item["raw"]
                queries[duplicate_lookup_key(member, record)].add(digest(encode(record)))
    matches = defaultdict(set)
    endpoint_coverage = defaultdict(Counter)
    for member in sorted(raw.namelist()):
        scenario = member.split("_")[0]
        with raw.open(member) as stream:
            for payload in stream:
                record = json.loads(payload)
                token = duplicate_lookup_key(member, record)
                if token[0] == "suricata":
                    data = record["data"]
                    fields = [data.get(name) for name in ("src_ip", "dest_ip")]
                    endpoint_coverage[scenario]["suricata_rows"] += 1
                    try:
                        if all(fields) and all(canonical_ip(value) for value in fields):
                            endpoint_coverage[scenario]["valid_endpoint_pairs"] += 1
                    except ValueError:
                        endpoint_coverage[scenario]["invalid_endpoint_pairs"] += 1
                if token in queries:
                    signature = digest(encode(record))
                    if signature in queries[token]:
                        matches[signature].add(scenario)
    duplicated = {signature for signature, scenarios in matches.items() if len(scenarios) > 1}
    for value in private.values():
        anchor = value["anchor"]
        anchor["cross_scenario_duplicate"] = digest(encode(anchor["raw"])) in duplicated
        for packet in value["packets"] + value["reserve"]:
            packet["cross_scenario_duplicate"] = any(
                digest(encode(item["raw"])) in duplicated for item in packet["members"]
            )
    return len(queries), len(duplicated), dict(endpoint_coverage)


def negative_fold_support(private, use_reserve):
    scenarios = sorted({case_id.split("-")[0] for case_id in private})
    units_by_scenario = {name: set() for name in scenarios}
    records_by_scenario = {name: set() for name in scenarios}
    packet_sources = {name: Counter() for name in scenarios}
    for case_id, result in private.items():
        scenario = case_id.split("-")[0]
        packets = result["packets"] + (result["reserve"] if use_reserve else [])
        for packet in packets:
            hint = packet["evidence_hint"]
            if hint and not packet["cross_scenario_duplicate"]:
                if packet["unit_id"] not in units_by_scenario[scenario]:
                    units_by_scenario[scenario].add(packet["unit_id"])
                    packet_sources[scenario][hint] += 1
                for member in packet["members"]:
                    records_by_scenario[scenario].update(locator[2] for locator in member["locators"])
    per_scenario = {s: {"groups": len(units_by_scenario[s]), "records": len(records_by_scenario[s]),
                        "evidence_types": dict(packet_sources[s])}
                    for s in scenarios}
    partitions = []
    for excluded in combinations(scenarios, 2):
        included = [s for s in scenarios if s not in excluded]
        partitions.append({
            "excluded_scenarios": excluded,
            "negative_groups": sum(per_scenario[s]["groups"] for s in included),
            "negative_records": sum(per_scenario[s]["records"] for s in included),
            "scenarios_with_negatives": sum(per_scenario[s]["groups"] > 0 for s in included),
        })
    return {
        "per_scenario": per_scenario,
        "six_scenario_fit_partitions": partitions,
        "minimum_negative_groups": min(row["negative_groups"] for row in partitions),
        "minimum_negative_records": min(row["negative_records"] for row in partitions),
        "minimum_scenarios_with_negatives": min(row["scenarios_with_negatives"] for row in partitions),
        "partitions_below_group_floor": sum(
            row["negative_groups"] < 16 or row["scenarios_with_negatives"] < 4 for row in partitions
        ),
    }


def main():
    base = Path(sys.argv[1])
    old = json.loads(Path(sys.argv[2]).read_text())
    for filename, expected in old["input_sha256"].items():
        with (base / filename).open("rb") as handle:
            assert hashlib.file_digest(handle, "sha256").hexdigest() == expected, filename
    archive_hash = old["input_sha256"]["ait_ads.zip"]
    windows = defaultdict(list)
    with (base / "labels.csv").open(newline="", encoding="utf-8") as phases:
        for row in csv.DictReader(phases):
            windows[row["scenario"]].append((float(row["start"]), float(row["end"]), row["attack"]))
    private = {}
    with ZipFile(base / "alerts_csv.zip") as norm, ZipFile(base / "ait_ads.zip") as raw:
        for scenario, phases in sorted(windows.items()):
            counts = old["raw_order_audit"][scenario]["raw_fields_by_detector"]
            wazuh_size = counts["Wazuh"]["rows"] + counts["Suricata"]["rows"]
            cases = proposed_anchors(norm, scenario, phases, wazuh_size, archive_hash)
            groups, first, last = collect(norm, raw, scenario, cases, phases, archive_hash)
            packets = {case_id: choose_packets(scenario, case_id, anchor, groups)
                       for case_id, anchor in cases.items()}
            reserve = choose_reserve(scenario, cases, groups, packets)
            for case_id, anchor in cases.items():
                for packet in packets[case_id]:
                    packet["evidence_hint"] = evidence_hint(scenario, packet["signature"], packet["members"])
                private[case_id] = {
                    "anchor": anchor, "packets": packets[case_id], "reserve": reserve[case_id],
                    "references": reference_counts(scenario, anchor, groups, first, last),
                }
        queries, duplicates, endpoints = cross_scenario_copies(raw, private)
    # This file contains raw records and belongs in a private scratch directory.
    Path(sys.argv[3]).write_text(json.dumps(private, ensure_ascii=False))

    summary_cases = {}
    for case_id, result in private.items():
        anchor = {k: v for k, v in result["anchor"].items() if k not in ("raw", "key")}
        anchor["detector"] = result["anchor"]["key"][1]
        summary_cases[case_id] = {
            "anchor": anchor,
            "references": result["references"],
            "base_packet_count": len(result["packets"]),
            "reserve_packet_count": len(result["reserve"]),
        }
    summary = {
        "input_sha256": old["input_sha256"],
        "cases": summary_cases,
        "suricata_endpoint_coverage": endpoints,
        "payload_prefilter_keys": queries,
        "cross_scenario_payload_duplicates": duplicates,
        "base_negative_support": negative_fold_support(private, False),
        "with_reserve_negative_support": negative_fold_support(private, True),
    }
    print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
