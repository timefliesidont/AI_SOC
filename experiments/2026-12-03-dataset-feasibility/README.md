# Dataset feasibility for incident reconstruction

Audit date 2026-12-03. This is a read-only data audit for D008. No detector, model, or reference implementation was run. The evaluator inspected archived alert rows, published labels, and release metadata.

## Inputs and reproduction

- AIT's normalized `alerts_csv.zip` (3,429,496 bytes) supplies the `event_label` and `time_label` fields. The repository lists GPL-3.0. The audit reads its published export and contains no copied upstream code or redistributed alert records. Confirm the terms for redistributing any derived records before doing so. [AIT-ADS author artifact](https://github.com/ait-aecid/alert-data-set/tree/main/alerts_csv)
- AIT-ADS v1 provides `labels.csv` (3,703 bytes) and the raw `ait_ads.zip` (96,202,946 bytes) under CC BY 4.0. Local MD5 checks match Zenodo's listed `60ff33796c77fd2136c4d1a4bc841bd9` and `43db6b1f0996e0024befd617706c50e9`, respectively. Byte-exact SHA-256 hashes are in `ait-summary.json`. [Zenodo version 1](https://zenodo.org/records/8263181)
- ATLAS `M1.zip` (61,929,024 bytes, SHA-256 `dc23ac3fecca7e505f68ad7132ae5c9e75cd7d28328be3479ea885a4c04acd79`) was inspected as a fallback. The ATLAS repository lists Apache-2.0. [ATLAS M1 archive](https://github.com/purseclab/ATLAS/blob/main/paper_experiments/M1.zip)

With Python 3.12.4 and the archives in a scratch directory, run from the repository root. The script uses the standard library. The CSV and JSON records are streamed from ZIP files.

```sh
mkdir -p /tmp/ai-soc-ait-audit
curl -fL -o /tmp/ai-soc-ait-audit/alerts_csv.zip https://raw.githubusercontent.com/ait-aecid/alert-data-set/main/alerts_csv/alerts_csv.zip
curl -fL -o /tmp/ai-soc-ait-audit/labels.csv 'https://zenodo.org/records/8263181/files/labels.csv?download=1'
curl -fL -o /tmp/ai-soc-ait-audit/ait_ads.zip 'https://zenodo.org/records/8263181/files/ait_ads.zip?download=1'
python3 experiments/2026-12-03-dataset-feasibility/audit_ait.py \
  /tmp/ai-soc-ait-audit/alerts_csv.zip /tmp/ai-soc-ait-audit/labels.csv \
  --raw-zip /tmp/ai-soc-ait-audit/ait_ads.zip > /tmp/ai-soc-ait-audit/ait-summary.json
cmp /tmp/ai-soc-ait-audit/ait-summary.json experiments/2026-12-03-dataset-feasibility/ait-summary.json
```

The normalized archive path targets the author's current branch. Check the downloaded hash against the recorded value. The initial raw archive transfer timed out partway through. A resumed transfer completed and passed the published checksum. The first `shasum` invocation failed under the host's `C.UTF-8` locale. Python's hashing and `shasum` with `LC_ALL=C` verified the inputs.

## Measurements and counting rules

- All eight normalized exports were read. The audit reconciled phase fields with the published half-open intervals using the epoch second stored in each row. It found no disagreements for `time_label`, including the outside-window marker.
- An event-labeled row has a non-`-` author event label. A row in a time window may lack this label, and an event-labeled row can be outside every window. In the main sequence, source coverage requires both an event label and a published main-sequence time label. This is a coverage proxy. It does not independently verify event membership, causal relationships, or that the two labels identify the same phase.
- The main sequence excludes the two time labels for the separate case. A metadata grouping key uses `(timestamp second, reporting host, reporting IP, detector signature)` within each scenario. It collapses rows indistinguishable on those fields and can group distinct source events. Counts using this key are sensitivity checks for repetition. Raw and normalized order is compared by `(name, reporting IP, detector)` within each scenario. An exact order match on those fields cannot distinguish records that share all three values.

| Measure | Observed |
|---|---:|
| Alert rows and scenario groups | 2,655,821 across 8 |
| Rows with an author event label | 1,817,250 |
| Share of those rows from the most common alert signature | 86.4% |
| Distinct metadata keys among those rows | 89,033 |
| Main-sequence distinct metadata keys among in-window event-labeled rows | 16,918 |
| Rows inside a time-labeled phase with no event label | 19,543 |
| Main-phase in-window rows with no event label | 10,910 |
| Event-labeled rows marked outside the published windows | 72,212 |
| Main-sequence phase windows with any in-window event-labeled evidence | 49 of 63 |
| Covered main phase windows with at least two detectors represented | 35 of 49 |
| Covered main phase windows represented only by AMiner / Suricata / Wazuh | 12 / 2 / 0 |

Each scenario has event-labeled main-sequence records from at least AMiner and Wazuh. Suricata contributes these records in seven scenarios. These are detector-removal test conditions with an externally supplied anchor held fixed. They measure retrieval after removing alert output and do not simulate a live outage.

The full raw export matched all 2,655,821 normalized rows in scenario-local order on the three checked fields. Wazuh retained alert IDs and embedded records on all its rows. The Suricata records, carried in the Wazuh export, retained alert IDs and separate source and destination addresses. The AMiner rows retained embedded log data and can be referenced by archive member and line. The normalized host and IP refer to the reporting sensor in the author export. Entity-aware experiments should inspect raw fields before equating that sensor with an affected system. [Author CSV construction](https://github.com/ait-aecid/alert-data-set/blob/main/analyze.py)

Among unmatched rows in the main phases, 64 shared the routine update signature `W-Sys-Cav` across seven scenarios. The first such row in each of those seven had a raw rule description for a ClamAV database update and a `freshclam` message. This is a spot-check for the presence of plausible distractors within incident windows. No equivalent candidate of this signature was present in `wheeler`. A signature-specific sample is insufficient to estimate label quality across the unmatched rows.

## ATLAS fallback spot-check

Listing the local archive found 247 members under two host folders, including five preprocessed test-log files and four nonempty `malicious_labels.txt` test reference files. The sample also includes training artifacts from other case folders. The author repository lists ten experiment archives. This confirms availability of audit-log material for a separately scoped evidence-recovery study. Comparable three-detector alerts and equivalent labels remain unverified. [ATLAS experiment archives](https://github.com/purseclab/ATLAS/tree/main/paper_experiments)

The local check used the ZIP directory and opened all files ending in `/malicious_labels.txt` to check for nonempty content. Of the 24 label files, 4 were under `testing_logs` and 20 under `training_logs`. Preprocessed test-log files were counted by the `/output/testing_preprocessed_logs_` path prefix. No archived scripts or models were executed.
