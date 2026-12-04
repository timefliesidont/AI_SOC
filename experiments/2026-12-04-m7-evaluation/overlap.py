"""Count repeated observation keys across AIT-ADS scenarios without labels."""

import argparse
import json
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path

from ai_soc.evidence import EVIDENCE_DB, EvidenceRepository
from ai_soc.contracts import GROUP_POLICY
from ai_soc.ranking import CONTEXT
from ai_soc.replay import CasePreset
from ai_soc.research.predictions import FrozenPredictions
from linkage import fast_key, nearby_eve_index


def overlap(snapshot):
    repository = EvidenceRepository(snapshot)
    with closing(sqlite3.connect((snapshot.resolve() / EVIDENCE_DB).as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA temp_store=MEMORY")
        result = {"snapshot_id": repository.snapshot_id}
        for fields in ("detector, signature", "detector, signature, reporting_host, reporting_ip"):
            counts = db.execute(f"""
                WITH keys AS (
                  SELECT count(*) AS rows, min(scenario_id) != max(scenario_id) AS shared
                  FROM observations GROUP BY {fields}
                )
                SELECT count(*), sum(shared), sum(rows), sum(CASE WHEN shared THEN rows ELSE 0 END) FROM keys
            """).fetchone()
            result[fields] = dict(zip(("distinct_keys", "shared_keys", "records", "records_with_shared_keys"),
                                      counts, strict=True))
    return result


def _event_key(repository, record_id):
    data = json.loads(repository.read_raw(record_id).payload).get("data")
    if not isinstance(data, dict) or not isinstance(data.get("alert"), dict):
        return None
    key = tuple(data.get(field) for field in ("flow_id", "timestamp", "src_ip", "dest_ip"))
    key += (data["alert"].get("signature_id"),)
    return tuple(str(value) for value in key) if all(isinstance(value, (str, int)) for value in key) else None


def echo_audit(snapshot, root):
    predictions = FrozenPredictions(root)
    predictions.verified()
    repository = EvidenceRepository(snapshot)
    if repository.snapshot_id != predictions.plan["snapshot_id"]:
        raise ValueError("Echo audit snapshot differs from the verified predictions")
    counts = Counter({"sampled_representatives": 0, "representatives_with_event_key": 0,
                      "exact_key_links": 0, "fast_log_representatives": 0, "unique_fast_to_eve_links": 0})
    for batch in predictions.plan["batches"]:
        case = CasePreset(**batch["case"])
        if case.review_unit_policy_id != GROUP_POLICY:
            continue
        sample = {row["observation"]["record_id"] for method in ("host_time", CONTEXT)
                  for row in predictions.load(case, "suricata", method)["ranked"][:predictions.plan["primary_budget"]]
                  if row["observation"]["detector"] == "wazuh"}
        keys = [key for identity in sorted(sample) if (key := _event_key(repository, identity)) is not None]
        counts["sampled_representatives"] += len(sample)
        counts["representatives_with_event_key"] += len(keys)
        fast = [(repository.get_anchor(identity).event_time_s, key) for identity in sorted(sample)
                if (key := fast_key(json.loads(repository.read_raw(identity).payload))) is not None]
        counts["fast_log_representatives"] += len(fast)
        matched = nearby_eve_index(repository, case.scenario_id, [second for second, _ in fast],
                                   [key for _, key in fast])
        counts["unique_fast_to_eve_links"] += sum(len(matched.get(key, [])) == 1 for _, key in fast)
        if keys:
            withheld = {_event_key(repository, obs.record_id) for obs in repository.iter_observations(
                case.scenario_id, (case.window_start_s, case.window_end_s), {"suricata"}
            )}
            counts["exact_key_links"] += sum(key in withheld for key in keys)
    return {"sample": "case-distinct Wazuh representatives in either grouped primary top-20 Suricata-withheld replay",
            "structured_key": ["flow_id", "timestamp", "src_ip", "dest_ip", "alert.signature_id"],
            "fast_key": ["microsecond_clock", "rule_tuple", "transport", "source_endpoint", "destination_endpoint"],
            **counts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot-dir", type=Path, default=Path("data/snapshots/ait-ads-v1"))
    parser.add_argument("--predictions", type=Path, help="Also audit explicit event-key links in the frozen sample")
    args = parser.parse_args()
    result = overlap(args.snapshot_dir)
    if args.predictions:
        result["echo_audit"] = echo_audit(args.snapshot_dir, args.predictions)
    print(json.dumps(result, indent=2, sort_keys=True))
