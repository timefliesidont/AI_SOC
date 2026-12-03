import json
from dataclasses import replace
from pathlib import Path

import pytest

from ai_soc.contracts import (
    GROUP_POLICY,
    RECORD_POLICY,
    SourceLocator,
    canonical_json,
    review_unit_id,
    snapshot_id,
)

GOLDEN = json.loads(
    (Path(__file__).parents[1] / "fixtures" / "identity-v1.json").read_text(encoding="utf-8")
)


def test_canonical_json_is_sorted_compact_utf8():
    assert canonical_json({"z": 2, "a": ["café", None]}) == '{"a":["café",null],"z":2}'.encode()


@pytest.mark.parametrize("number", [float("nan"), float("inf"), float("-inf")])
def test_canonical_json_rejects_nonfinite_numbers(number):
    with pytest.raises(ValueError):
        canonical_json({"nested": [number]})


def test_locator_identifies_position_and_verifies_exact_bytes():
    locator = SourceLocator(**GOLDEN["source_locator"])
    payload = GOLDEN["raw_line"].encode("utf-8")

    assert locator.record_id == GOLDEN["record_id"]
    locator.verify_payload(payload)
    assert replace(locator, line=locator.line + 1).record_id != locator.record_id
    with pytest.raises(ValueError, match="Raw source bytes"):
        locator.verify_payload(payload.replace(b"\r\n", b"\n"))


@pytest.mark.parametrize(("field", "value"), [
    ("archive_sha256", "bad"),
    ("raw_line_sha256", "A" * 64),
    ("member", ""),
    ("member", "same\nname"),
    ("member", "same\rname"),
    ("member", "same\0name"),
    ("line", 0),
    ("line", True),
])
def test_locator_rejects_invalid_fields(field, value):
    fields = GOLDEN["source_locator"] | {field: value}
    with pytest.raises(ValueError, match=field):
        SourceLocator(**fields)


def test_snapshot_identity_is_canonical_and_changes_with_build_inputs():
    fields = GOLDEN["snapshot_identity"]
    identity = snapshot_id(**fields)
    assert identity == GOLDEN["snapshot_id"]
    reversed_inputs = dict(reversed(tuple(fields["input_sha256"].items())))
    assert snapshot_id(**(fields | {"input_sha256": reversed_inputs})) == identity

    for change in (
        {"importer_version": 2},
        {"observation_schema_version": 2},
        {"input_sha256": fields["input_sha256"] | {"raw.zip": "3" * 64}},
    ):
        assert snapshot_id(**(fields | change)) != identity


@pytest.mark.parametrize("version", [0, 2, True, 1.0, "1", None])
def test_snapshot_rejects_unsupported_schema_versions(version):
    fields = GOLDEN["snapshot_identity"] | {"schema_version": version}
    with pytest.raises(ValueError, match="Unsupported schema version"):
        snapshot_id(**fields)


def test_snapshot_rejects_corrupt_input_digest():
    fields = GOLDEN["snapshot_identity"] | {"input_sha256": {"raw.zip": "bad"}}
    with pytest.raises(ValueError, match="raw.zip"):
        snapshot_id(**fields)


def test_group_identity_uses_observations_while_record_policy_uses_locator():
    observation = GOLDEN["group_observation"]
    record = GOLDEN["record_id"]
    assert review_unit_id(policy_id=GROUP_POLICY, record_id=record, **observation) == GOLDEN["group_id"]
    assert review_unit_id(policy_id=GROUP_POLICY, record_id="2" * 64, **observation) == GOLDEN["group_id"]
    assert review_unit_id(policy_id=RECORD_POLICY, record_id=record, **observation) == record

    other_detector = observation | {"detector": "wazuh"}
    assert review_unit_id(policy_id=GROUP_POLICY, record_id=record, **other_detector) != GOLDEN["group_id"]


@pytest.mark.parametrize("missing", ["reporting_host", "reporting_ip", "signature"])
def test_group_falls_back_to_record_id_when_key_is_incomplete(missing):
    observation = GOLDEN["group_observation"] | {missing: None}
    record = GOLDEN["record_id"]
    assert review_unit_id(policy_id=GROUP_POLICY, record_id=record, **observation) == record


def test_review_unit_rejects_unsupported_policy():
    with pytest.raises(ValueError, match="Unsupported review unit policy"):
        review_unit_id(
            policy_id="other-v1", record_id=GOLDEN["record_id"], **GOLDEN["group_observation"]
        )
