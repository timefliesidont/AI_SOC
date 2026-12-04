"""Record the conservative Codex E6 first pass from blinded packet evidence."""

import argparse
import json
import re
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
from pathlib import Path

from ai_soc.artifacts import write_json
from ai_soc.contracts import fingerprint
from ai_soc.evidence import EvidenceRepository
from linkage import fast_key, nearby_eve_index


def _connection(path):
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)


def _separate_dns(repository, published, record_id, scenario):
    if scenario != "harrison":
        return False
    label = published.execute("SELECT event_label FROM source_labels WHERE record_id = ?", (record_id,)).fetchone()
    if label != ("dnsteal",):
        return False
    data = json.loads(repository.read_raw(record_id).payload).get("data", {})
    queries = data.get("dns", {}).get("query", [])
    if isinstance(queries, dict):
        queries = [queries]
    return data.get("app_proto") == "dns" and any(
        isinstance(query, dict) and isinstance(query.get("rrname"), str)
        and query["rrname"].rstrip(".").lower().endswith(".biz") for query in queries
    )


def decide(repository, published, references, packet, record, fast, matches):
    identity = record["record_id"]
    case = packet["case_id"]
    scenario = case.rsplit("-", 1)[0]
    raw = json.loads(record["raw_text"])
    if fast is not None:
        counterparts = matches[scenario].get(fast, [])
        if len(counterparts) == 1:
            source = counterparts[0]
            if references.execute("SELECT 1 FROM strict_records WHERE record_id = ? AND case_id = ?",
                                  (source, case)).fetchone():
                return ("relevant", "exact_alert_link: The fast log and documented EVE alert for this case agree on "
                        "microsecond clock, rule tuple, transport and both endpoints.", [identity, source])
            if _separate_dns(repository, published, source, scenario):
                return ("unrelated", "separate_dns_incident: The exact fast-log/EVE match links this alert to the "
                        "separately attributed Harrison DNS incident.", [identity, source])
            return ("unknown", "unresolved_link_attribution: The fast log has an exact EVE counterpart, but the "
                    "counterpart cannot be attributed to this case under the conservative reference.", [identity, source])
        return ("unknown", "unique_link_unavailable: The fast log does not have a unique qualifying EVE counterpart "
                "in the checked source window.", [identity])
    if record["detector"] == "suricata":
        if _separate_dns(repository, published, identity, scenario):
            return ("unrelated", "separate_dns_incident: The decoded DNS query and its published event match identify "
                    "the separately attributed Harrison DNS incident.", [identity])
        return ("unknown", "protocol_error_attribution: The decoded protocol alert does not identify the documented "
                "actor or event in this case.", [identity])
    if record["detector"] == "aminer":
        lines = raw.get("LogData", {}).get("RawLogData", [])
        if isinstance(lines, list) and any(re.search(r"TLS error|no host name found", line) for line in lines):
            return ("unknown", "mail_transport_attribution: The mail transport record exposes a connection failure "
                    "without an independent link to the documented case.", [identity])
        return ("unknown", "host_log_attribution: The originating host log does not establish that this access or "
                "host event belongs to the documented case.", [identity])
    decoder = raw.get("decoder", {}).get("name")
    if decoder == "dovecot":
        return ("unknown", "mail_session_attribution: A successful authenticated mail session alone leaves its "
                "relationship to the investigated incident unresolved.", [identity])
    if decoder in {"web-accesslog", "apache-errorlog", "sshd"}:
        return ("unknown", "service_event_attribution: The service log describes a request, error or connection "
                "without independent evidence identifying this case's activity.", [identity])
    raise ValueError("Previously unreviewed evidence class")


def first_pass(snapshot, draft, packets_path, template_path, output):
    repository = EvidenceRepository(snapshot)
    packets = json.loads(packets_path.read_bytes())
    template = json.loads(template_path.read_bytes())
    if template["packet_set_sha256"] != fingerprint(packets):
        raise ValueError("Blinded packet set and review template differ")
    fast_rows, indexes, by_record = defaultdict(list), {}, {}
    for packet in packets["packets"]:
        for record in packet["records"]:
            case = packet["case_id"]
            scenario = case.rsplit("-", 1)[0]
            identity = record["record_id"]
            raw = repository.read_raw(identity)
            if raw.payload.decode() != record["raw_text"]:
                raise ValueError("Packet does not match the archived evidence")
            by_record[packet["packet_id"], identity] = record
            if key := fast_key(json.loads(record["raw_text"])):
                fast_rows[scenario].append((repository.get_anchor(identity).event_time_s, key))
    for scenario, rows in fast_rows.items():
        indexes[scenario] = nearby_eve_index(repository, scenario, [second for second, _ in rows],
                                             [key for _, key in rows])

    packets_by_id = {packet["packet_id"]: packet for packet in packets["packets"]}
    counts = Counter()
    with closing(_connection(snapshot / "references.sqlite")) as published, closing(
        _connection(draft / "provisional.sqlite")
    ) as references:
        for row in template["decisions"]:
            packet = packets_by_id[row["packet_id"]]
            for decision in row["records"]:
                record = by_record[row["packet_id"], decision["record_id"]]
                key = fast_key(json.loads(record["raw_text"]))
                label, reason, support = decide(repository, published, references, packet, record, key, indexes)
                counts[label] += 1
                decision.update(judgment=label, reason=reason, supporting_record_ids=support)
    template.update(reviewer="Codex AI (E6 initial adjudication)", reviewed_at=datetime.now().astimezone().isoformat())
    if output.exists():
        raise FileExistsError(f"Review submission already exists: {output}")
    write_json(output, template)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-dir", type=Path, default=Path("data/snapshots/ait-ads-v1"))
    parser.add_argument("--draft-dir", type=Path, default=Path("artifacts/research/m3-pre-fit"))
    parser.add_argument("--packet-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    decisions = first_pass(args.snapshot_dir, args.draft_dir, args.packet_dir / "packets.json",
                           args.packet_dir / "review-template.json", args.output)
    print(json.dumps(dict(decisions), sort_keys=True))
