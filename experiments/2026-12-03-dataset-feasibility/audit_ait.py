#!/usr/bin/env python3
"""Count released AIT-ADS labels and source coverage without training a model."""

import argparse
import csv
import hashlib
import io
import json
import zipfile
from collections import Counter, defaultdict
from itertools import islice, zip_longest
from pathlib import Path


ALERT_HEADER = ["time", "name", "ip", "host", "short", "time_label", "event_label"]
PHASE_HEADER = ["scenario", "attack", "start", "end"]
DETECTORS = {"A": "AMiner", "S": "Suricata", "W": "Wazuh"}
OUTSIDE = "false_positive"
UNMATCHED = "-"
OTHER_CASE_PHASES = {"dnsteal", "service_stop"}
UPDATE_SIGNATURE = "W-Sys-Cav"


def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def read_phases(path):
    phases = defaultdict(list)
    with path.open(newline="", encoding="utf-8") as source:
        rows = csv.DictReader(source)
        if rows.fieldnames != PHASE_HEADER:
            raise ValueError(f"Unexpected phase header: {rows.fieldnames}")
        for row in rows:
            start = float(row["start"])
            end = float(row["end"])
            if start > end:
                raise ValueError(f"Reversed interval in scenario {row['scenario']}")
            phases[row["scenario"]].append((row["attack"], start, end))
    return phases


def summarize_alerts(source, windows):
    rows = csv.reader(source)
    header = next(rows)
    if header != ALERT_HEADER:
        raise ValueError(f"Unexpected alert header: {header}")

    all_by_detector = Counter()
    matches_by_detector = Counter()
    unmatched_in_window_by_detector = Counter()
    matches_outside_by_detector = Counter()
    matches_by_event_label = Counter()
    matches_by_signature = Counter()
    matches_by_phase = defaultdict(Counter)
    observed_keys = set()
    main_episode_keys = set()
    source_by_main_episode_key = Counter()
    phase_window_mismatches = 0
    unmatched_main_phase_by_signature = Counter()

    for timestamp, _, ip, host, signature, time_label, event_label in rows:
        detector = DETECTORS[signature.split("-", 1)[0]]
        second = int(timestamp)
        all_by_detector[detector] += 1
        active = [phase for phase, start, end in windows if start <= second < end]
        if (time_label == OUTSIDE and active) or (
            time_label != OUTSIDE and time_label not in active
        ):
            phase_window_mismatches += 1

        if event_label == UNMATCHED:
            if time_label != OUTSIDE:
                unmatched_in_window_by_detector[detector] += 1
                if time_label not in OTHER_CASE_PHASES:
                    unmatched_main_phase_by_signature[signature] += 1
            continue

        key = (second, host, ip, signature)
        observed_keys.add(key)
        matches_by_detector[detector] += 1
        matches_by_event_label[event_label] += 1
        matches_by_signature[signature] += 1
        if time_label == OUTSIDE:
            matches_outside_by_detector[detector] += 1
            continue

        matches_by_phase[time_label][detector] += 1
        if time_label not in OTHER_CASE_PHASES and key not in main_episode_keys:
            main_episode_keys.add(key)
            source_by_main_episode_key[detector] += 1

    return {
        "phase_windows": len(windows),
        "rows_by_detector": all_by_detector,
        "event_labeled_rows_by_detector": matches_by_detector,
        "unmatched_rows_inside_a_time_labeled_phase_by_detector": unmatched_in_window_by_detector,
        "event_labeled_rows_marked_outside_by_detector": matches_outside_by_detector,
        "event_labeled_rows_by_event_label": matches_by_event_label,
        "event_labeled_rows_by_signature": matches_by_signature,
        "event_labeled_rows_by_time_phase_and_detector": matches_by_phase,
        "event_labeled_distinct_time_host_ip_signature_keys": len(observed_keys),
        "main_phase_distinct_time_host_ip_signature_keys_by_detector": source_by_main_episode_key,
        "unmatched_main_phase_rows_by_signature": unmatched_main_phase_by_signature,
        "csv_time_labels_disagreeing_with_half_open_phase_windows": phase_window_mismatches,
    }


def audit(alert_path, phase_path):
    phases = read_phases(phase_path)
    scenarios = {}
    with zipfile.ZipFile(alert_path) as archive:
        for name in sorted(archive.namelist()):
            if not name.endswith("_alerts.txt"):
                continue
            scenario = Path(name).name.removesuffix("_alerts.txt")
            with archive.open(name) as member, io.TextIOWrapper(
                member, encoding="utf-8", newline=""
            ) as source:
                scenarios[scenario] = summarize_alerts(source, phases[scenario])

    if scenarios.keys() != phases.keys():
        raise ValueError("Alert scenarios and phase scenarios differ")
    return {
        "input_sha256": {"alerts_csv.zip": sha256(alert_path), "labels.csv": sha256(phase_path)},
        "scenarios": scenarios,
    }


def raw_alert_keys(archive, scenario, counts):
    with archive.open(f"{scenario}_wazuh.json") as source:
        for line in source:
            record = json.loads(line)
            description = record["rule"]["description"]
            detector = "Suricata" if description.startswith("Suricata: ") else "Wazuh"
            name = description if detector == "Suricata" else f"Wazuh: {description}"
            counts[detector]["rows"] += 1
            counts[detector]["has_alert_id"] += bool(record.get("id"))
            counts[detector]["has_embedded_log"] += bool(record.get("full_log"))
            data = record.get("data", {})
            counts[detector]["has_src_and_dest_ip"] += bool(data.get("src_ip") and data.get("dest_ip"))
            yield name, record["agent"]["ip"], detector

    with archive.open(f"{scenario}_aminer.json") as source:
        for line in source:
            record = json.loads(line)
            counts["AMiner"]["rows"] += 1
            counts["AMiner"]["has_embedded_log"] += bool(record["LogData"].get("RawLogData"))
            yield record["AnalysisComponent"]["AnalysisComponentName"], record["AMiner"]["ID"], "AMiner"


def audit_raw_order(alert_path, raw_path, scenario_names):
    results = {}
    with zipfile.ZipFile(alert_path) as alerts, zipfile.ZipFile(raw_path) as raw:
        for scenario in sorted(scenario_names):
            counts = defaultdict(Counter)
            with alerts.open(f"alerts_csv/{scenario}_alerts.txt") as member, io.TextIOWrapper(
                member, encoding="utf-8", newline=""
            ) as source:
                keys = (
                    (row["name"], row["ip"], DETECTORS[row["short"].split("-", 1)[0]])
                    for row in csv.DictReader(source)
                )
                mismatches = sum(
                    csv_key != raw_key
                    for csv_key, raw_key in zip_longest(keys, raw_alert_keys(raw, scenario, counts))
                )
            results[scenario] = {"row_order_key_mismatches": mismatches, "raw_fields_by_detector": counts}
    return results


def check_first_update_candidate(alerts, raw, scenario):
    with alerts.open(f"alerts_csv/{scenario}_alerts.txt") as member, io.TextIOWrapper(
        member, encoding="utf-8", newline=""
    ) as source:
        index = next((
            i for i, row in enumerate(csv.DictReader(source))
            if row["short"] == UPDATE_SIGNATURE and row["event_label"] == UNMATCHED
            and row["time_label"] not in OTHER_CASE_PHASES | {OUTSIDE}
        ), None)
    if index is None:
        return None
    with raw.open(f"{scenario}_wazuh.json") as source:
        record = json.loads(next(islice(source, index, None)))
    return {
        "csv_line": index + 2,
        "raw_line": index + 1,
        "rule_describes_database_update": record["rule"]["description"] == "ClamAV database update",
        "embedded_record_mentions_freshclam": "freshclam" in record.get("full_log", "").lower(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("alert_zip", type=Path)
    parser.add_argument("phase_csv", type=Path)
    parser.add_argument("--raw-zip", type=Path)
    args = parser.parse_args()
    result = audit(args.alert_zip, args.phase_csv)
    if args.raw_zip:
        result["input_sha256"]["ait_ads.zip"] = sha256(args.raw_zip)
        result["raw_order_audit"] = audit_raw_order(args.alert_zip, args.raw_zip, result["scenarios"])
        with zipfile.ZipFile(args.alert_zip) as alerts, zipfile.ZipFile(args.raw_zip) as raw:
            result["background_update_spot_checks"] = {
                scenario: check_first_update_candidate(alerts, raw, scenario)
                for scenario in sorted(result["scenarios"])
            }
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
