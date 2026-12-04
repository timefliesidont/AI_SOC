"""Verify the pinned M1/M3 inputs by digest without querying judgments."""

import hashlib
import json
from pathlib import Path

from ai_soc.contracts import file_sha256, fingerprint
from ai_soc.research.folds import nested_folds

ROOT = Path(__file__).resolve().parents[2]
EXPERIMENTS = ROOT / "experiments"
RESEARCH = ROOT / "artifacts/research"


def read(path):
    return json.loads(path.read_bytes())


def checked(name, expected, actual):
    if expected != actual:
        raise ValueError(f"Frozen M5 input mismatch for {name}")
    return actual


def main():
    frozen = read(EXPERIMENTS / "2026-12-04-m3-pre-fit/completion-summary.json")
    readiness = RESEARCH / "m3-final-readiness"
    draft = RESEARCH / "m3-pre-fit"
    duplicate = RESEARCH / "m3-duplicates"
    snapshot_path = ROOT / "data/snapshots/ait-ads-v1"
    snapshot = read(snapshot_path / "manifest.json")
    checked("M1 manifest", read(EXPERIMENTS / "2026-12-04-m1-ait-snapshot/snapshot-manifest.json"), snapshot)

    report = read(readiness / "readiness.json")
    protocol = read(ROOT / "configs/evaluation_v1.json")
    checks = {
        "ready_report_file_sha256": file_sha256(readiness / "readiness.json"),
        "fit_examples_sha256": hashlib.sha256(
            (readiness / "fit-examples.private.json").read_bytes().removesuffix(b"\n")
        ).hexdigest(),
        "case_catalog_sha256": fingerprint(read(draft / "cases.json")),
        "strict_reference_database_sha256": file_sha256(draft / "provisional.sqlite"),
        "protocol_sha256": fingerprint(protocol),
        "snapshot_id": snapshot["snapshot_id"],
    }
    for field, actual in checks.items():
        checked(field, frozen[field], actual)
        if field in report:
            checked(field, report[field], actual)
    if (report["status"] != "ready" or report["blockers"] or report["all_passed"] is not True
        or not all(row["passed"] is True for row in report["checks"]) or len(report["checks"]) != 128
        or report["folds"] != nested_folds(protocol["scenarios"])):
        raise ValueError("The pinned fit-readiness gate did not pass")
    files = {}
    for name, expected in snapshot["files"].items():
        path = snapshot_path / name
        checked(name + " file size", expected["size_bytes"], path.stat().st_size)
        files[name] = checked(name, expected["sha256"], file_sha256(path))
    review_digests = {}
    review_directories = {"initial_review_sha256": "m3-initial", "initial_repeat_sha256": "m3-repeat-import",
                          "reserve_review_sha256": "m3-reserve-import", "reserve_repeat_sha256": "m3-reserve-repeat-import"}
    for field, directory in review_directories.items():
        review_digests[field] = checked(field, frozen["review_file_sha256"][field],
                                        file_sha256(RESEARCH / directory / "judgments.json"))
        checked(field, report[field], review_digests[field])
    checked("duplicate audit manifest", report["quarantine"], read(duplicate / "manifest.json"))
    index = checked("duplicate audit database", report["quarantine"]["index_sha256"],
                    file_sha256(duplicate / "duplicates.sqlite"))
    print(json.dumps(checks | {"ready_checks": 128, "review_file_sha256": review_digests,
                              "duplicate_index_sha256": index, "snapshot_file_sha256": files},
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
