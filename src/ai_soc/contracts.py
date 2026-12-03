"""Version 1 identities shared by ingestion, replay and offline assessment."""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

SCHEMA_VERSION = 1
RECORD_POLICY = "record-v1"
GROUP_POLICY = "second-signature-v1"
_SHA256 = re.compile(r"[0-9a-f]{64}")


def canonical_json(value: object) -> bytes:
    """Encode a JSON value as the project's v1 UTF-8 fingerprint input."""
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def fingerprint(value: object) -> str:
    return hashlib.sha256(canonical_json(value)).hexdigest()


def file_sha256(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def _check_sha256(value: str, field: str) -> None:
    if not isinstance(value, str) or _SHA256.fullmatch(value) is None:
        raise ValueError(f"{field} must be a lowercase SHA-256 digest")


def _check_positive_integer(value: int, field: str) -> None:
    if type(value) is not int or value < 1:
        raise ValueError(f"{field} must be a positive integer")


def require_schema_version(value: object) -> None:
    if type(value) is not int or value != SCHEMA_VERSION:
        raise ValueError(f"Unsupported schema version: {value!r}")


@dataclass(frozen=True, slots=True)
class SourceLocator:
    archive_sha256: str
    member: str
    line: int
    raw_line_sha256: str

    def __post_init__(self) -> None:
        _check_sha256(self.archive_sha256, "archive_sha256")
        _check_sha256(self.raw_line_sha256, "raw_line_sha256")
        if not isinstance(self.member, str) or not self.member:
            raise ValueError("member must be a nonempty archive member name")
        if any(character in self.member for character in "\r\n\0"):
            raise ValueError("member contains a line break or NUL")
        _check_positive_integer(self.line, "line")

    @property
    def record_id(self) -> str:
        locator = f"{self.archive_sha256}\n{self.member}\n{self.line}"
        return hashlib.sha256(locator.encode("utf-8")).hexdigest()

    def verify_payload(self, payload: bytes) -> None:
        if hashlib.sha256(payload).hexdigest() != self.raw_line_sha256:
            raise ValueError("Raw source bytes do not match raw_line_sha256")


def snapshot_id(
    *,
    schema_version: int,
    dataset_release_id: str,
    input_sha256: dict[str, str],
    importer_version: int,
    observation_schema_version: int,
) -> str:
    """Identify source inputs and versioned import semantics before a build."""
    require_schema_version(schema_version)
    _check_positive_integer(importer_version, "importer_version")
    _check_positive_integer(observation_schema_version, "observation_schema_version")
    if not isinstance(dataset_release_id, str) or not dataset_release_id:
        raise ValueError("dataset_release_id must be a nonempty string")
    if not isinstance(input_sha256, dict) or not input_sha256:
        raise ValueError("input_sha256 must name at least one input")
    for name, digest in input_sha256.items():
        if not isinstance(name, str) or not name:
            raise ValueError("input names must be nonempty strings")
        _check_sha256(digest, name)

    return fingerprint({
        "schema_version": schema_version,
        "dataset_release_id": dataset_release_id,
        "input_sha256": input_sha256,
        "importer_version": importer_version,
        "observation_schema_version": observation_schema_version,
    })


def review_unit_id(
    *,
    policy_id: str,
    record_id: str,
    scenario_id: str,
    event_time_s: int,
    detector: str,
    reporting_host: str | None,
    reporting_ip: str | None,
    signature: str | None,
) -> str:
    """Identify a review unit from fields of a normalized observation."""
    _check_sha256(record_id, "record_id")
    if policy_id == RECORD_POLICY:
        return record_id
    if policy_id != GROUP_POLICY:
        raise ValueError(f"Unsupported review unit policy: {policy_id!r}")
    if not reporting_host or not reporting_ip or not signature:
        return record_id
    return fingerprint([
        policy_id, scenario_id, event_time_s, detector, reporting_host, reporting_ip, signature
    ])
