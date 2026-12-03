# AIT-ADS read-only implementation preflight

2026-12-04 · This feasibility check used the pinned AIT-ADS v1 raw archive, normalized author export and published phase CSV from the earlier audit. It did not build a product database, fit a model, run a ranker or read a benchmark result. [Input provenance and download commands](../2026-12-03-dataset-feasibility/README.md#inputs-and-reproduction)

## Observations

- All 16 proposed anchors resolved to exact raw archive lines. Their raw detector, description, reporting IP and integer event second agree with the normalized rows. The seven Suricata anchors have endpoint and event evidence. The nine AMiner anchors have embedded log evidence (one DNS and eight intranet access records). The selected source-matched event labels agree with the relevant published phase occurrence. This checks the supplied-alert rule and source mapping. Incident attribution still inherits the authors' partial event labels.
- All 16 proposed windows lie within their scenario's observed time range. Strict references after anchor exclusion range from 103 to 4,722 groups and from 6,039 to 434,699 individual records. Each grouped reference spans at least two detectors and four phase names. No two published phase intervals overlap within a scenario. The listed raw and normalized counts are fixture expectations for the eventual importer.
- All 306,635 Suricata rows carry parseable addresses in both approved endpoint fields. Wazuh and AMiner endpoint features remain unavailable by design. No exact canonical payload copy across scenarios was found for any selected anchor or the base/reserve packets when checked against all raw members. The full fit-positive duplicate audit and formal class check are still required before training.
- The base draw selected 256 packets (16 per case). The conservative inspection identifies 24 distinct groups across six scenarios with explicit evidence consistent with unrelated activity. The same evidence supports 25 distinct records. After leaving out any two scenarios, the minimums are 10 groups and 11 records. Seven of 28 unique six-scenario fit partitions fall below the proposed grouped minimum of 16 from these candidates alone.
- A deterministic exploratory reserve identified up to eight extra groups per scenario. It yielded 64 additional distinct groups, for 88 groups across all eight scenarios and 99 records including the base candidates. The corresponding minimums are 58 groups and 66 records across any six scenarios. These are evidence-supported candidate counts, pending formal case-specific adjudication and reviewer agreement. Exploratory coverage supplies no estimate of the incidence of unrelated alerts.

| Scenario | Base evidence-backed groups | Base + reserve groups | Base + reserve raw records |
|---|---:|---:|---:|
| fox | 2 | 10 | 11 |
| harrison | 10 | 18 | 19 |
| russellmitchell | 3 | 11 | 13 |
| santos | 2 | 10 | 11 |
| shaw | 0 | 8 | 9 |
| wardbeck | 3 | 11 | 13 |
| wheeler | 0 | 8 | 9 |
| wilson | 4 | 12 | 14 |

See [summary.json](summary.json) for anchor locators and line digests, normalized cases and reference counts, endpoint counts and all fit partition summaries. Raw review packets stay in local scratch space.

## Reproduction and interpretation

Run from the repository root with the same three inputs already downloaded and verified.

```sh
umask 077
mkdir -p /tmp/ai-soc-preflight-review
python3 experiments/2026-12-04-implementation-preflight/audit_preflight.py \
  /tmp/ai-soc-ait-audit \
  experiments/2026-12-03-dataset-feasibility/ait-summary.json \
  /tmp/ai-soc-preflight-review/private-packets.json \
  > /tmp/ai-soc-preflight-review/summary.json
cmp /tmp/ai-soc-preflight-review/summary.json experiments/2026-12-04-implementation-preflight/summary.json
```

The audit uses the previously verified physical row counts per member and raw positional join, lower-median occupied seconds and the canonical locator hash for anchor tie-breaking. It independently checks the raw anchor timestamp using the Suricata nested timestamp or the final AMiner detection timestamp, as used by the source export. Historical scope and source terms are in the data audit and source register. [Author export logic](https://github.com/ait-aecid/alert-data-set/blob/main/analyze.py) · [AIT-ADS paper, §§3.1 and 3.4](https://doi.org/10.1145/3675741.3675748)

Packet keys are stable for case IDs `<scenario>-early` and `<scenario>-later`, and a group ID derived from the review-policy version and fixed group tuple. The base sampler cycles through the approved detector, reporting-identity and temporal strata with the Step 6 seed and excludes documented groups, the anchor unit and groups needing more than two byte-distinct payload checks. A record appearing in both anchor windows counts once when measuring six-scenario training support.

The audit screened all packet members for specific affirmative evidence, with focused inspection of the supporting archive fields. Rules looked for an explicit ClamAV update-process log, a package-manager request to the Ubuntu security repository, or harrison DNS evidence that matched the separate incident's author event label and the published method's raw query condition. Missing labels, a signature alone, generic DNS and mail activity, or a nearby timestamp did not qualify. Rows flagged by the audit are **review suggestions**. Formal review can reject them. The reserve draw excludes any group already present in the scenario's base packets, assigns an eligible group to the first matching case ID, and takes hash-ordered groups round-robin by affirmative evidence type up to the scenario cap. Report the resulting selection bias, especially the concentration in routine antivirus updates. [Approved reserve decision](../../docs/DECISIONS.md#d020--bounded-pre-fit-negative-reserve--accepted-2026-12-04)

Tested with local CPython 3.12.4 on macOS ARM64. No fit, benchmark, browser or storage performance is represented by these counts.
