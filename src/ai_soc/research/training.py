"""Local nested-fold preparation, inner assessment and numeric scorer registration."""

import csv
import hashlib
import json
import sqlite3
from bisect import insort
from collections import Counter, defaultdict
from contextlib import closing
from dataclasses import dataclass, replace
from heapq import nsmallest
from math import fsum
from pathlib import Path
from time import perf_counter

from ai_soc.artifacts import stage_directory, write_json
from ai_soc.contracts import GROUP_POLICY, RECORD_POLICY, SCHEMA_VERSION, file_sha256, fingerprint, require_schema_version
from ai_soc.evidence import EvidenceRepository
from ai_soc.ranking import CONTEXT, FEATURE_SCHEMAS, LEARNED_VARIANTS, feature_names, features
from ai_soc.replay import case_units, load_cases
from ai_soc.research.fit import CSV_METADATA, DATA_FILE, MANIFEST_FILE, fit_bundle, peak_rss_bytes, read_bundle_manifest
from ai_soc.research.folds import nested_folds
from ai_soc.scorers import C_GRID, FIT_SPEC, load_scorer

REFIT = "refit"
CASE_FILE = "cases.json"
FIT_INVENTORY_FILE = "fit-examples.private.json"


def _read(path: Path) -> dict:
    return json.loads(path.read_bytes())


@dataclass(frozen=True)
class FitRow:
    case_id: str
    unit_id: str
    label: int
    values: tuple[float, ...]
    detector: str
    signature: str


def _parts(protocol, fold_id, partition):
    for fold in nested_folds(protocol["scenarios"]):
        if fold["fold_id"] == fold_id:
            if partition == REFIT:
                return fold, fold["refit"]
            for inner in fold["inner"]:
                if inner["validation"] == partition:
                    return fold, inner["fit"]
            break
    raise ValueError("Unknown fold or ineligible inner validation partition")


def _csv_rows(fit_rows: dict[str, list[FitRow]], width: int, group_tokens: dict[str, str]):
    """Equal mass across scenarios, present classes, and represented cases within each class."""
    rows = sum(map(len, fit_rows.values()))
    for scenario, examples in sorted(fit_rows.items()):
        class_cases = defaultdict(set)
        case_counts = Counter((row.label, row.case_id) for row in examples)
        for label, case_id in case_counts:
            class_cases[label].add(case_id)
        group = group_tokens[scenario]
        for row in examples:
            weight = rows / (len(fit_rows) * len(class_cases) * len(class_cases[row.label])
                             * case_counts[row.label, row.case_id])
            token = fingerprint(["fit-row-v1", group, row.case_id, row.unit_id])
            yield (*row.values[:width], row.label, weight, token, group)


class TrainingWorkspace:
    def __init__(self, repository, protocol: dict, draft: Path, readiness: Path) -> None:
        self.repository = repository
        self.protocol = protocol
        self.draft = draft
        self.ready = _read(readiness / "readiness.json")
        self.case_manifest = _read(draft / "manifest.json")
        self.cases = load_cases(draft / CASE_FILE)
        inventory = (readiness / FIT_INVENTORY_FILE).read_bytes().removesuffix(b"\n")
        self.case_sha256 = fingerprint(_read(draft / CASE_FILE))
        self.protocol_sha256 = fingerprint(protocol)
        self.reference_path = draft.resolve() / "provisional.sqlite"
        self._ready_checks = {}
        self._validation_vectors = {}
        self._fit_features = {}
        self._verified_reference = False
        self._validate_gate(inventory)
        self._inventory = inventory.decode("utf-8")

    @classmethod
    def open(cls, snapshot: Path, protocol: dict, draft: Path, readiness: Path):
        return cls(EvidenceRepository(snapshot), protocol, draft, readiness)

    def _validate_gate(self, inventory):
        for document in (self.ready, self.case_manifest):
            require_schema_version(document["schema_version"])
            if document["case_catalog_sha256"] != self.case_sha256:
                raise ValueError("Training requires the verified M3 case catalog")
        for document in (self.ready, self.case_manifest):
            if (document["snapshot_id"] != self.repository.snapshot_id
                or document["protocol_sha256"] != self.protocol_sha256):
                raise ValueError("Training requires matching M3 protocol and snapshot")
        folds = nested_folds(self.protocol["scenarios"])
        if (self.ready["status"] != "ready" or self.ready["blockers"] or self.ready["all_passed"] is not True
            or self.ready["folds"] != folds
            or self.ready["fit_examples_sha256"] != hashlib.sha256(inventory).hexdigest()):
            raise ValueError("Training requires a ready and unmodified M3 fit inventory")
        with closing(sqlite3.connect(":memory:")) as database:
            version, case_digest = database.execute(
                "SELECT json_extract(?, '$.schema_version'), json_extract(?, '$.case_catalog_sha256')",
                (inventory.decode("utf-8"), inventory.decode("utf-8")),
            ).fetchone()
        require_schema_version(version)
        if case_digest != self.case_sha256:
            raise ValueError("Fit labels belong to a different case catalog")
        for check in self.ready["checks"]:
            key = check["fold_id"], check["validation"] or REFIT, check["policy"]
            if key in self._ready_checks or check["passed"] is not True or check["validation_defined"] is not True:
                raise ValueError("Invalid or unsuccessful M3 fit readiness check")
            self._ready_checks[key] = check
        expected = {(fold["fold_id"], part, policy) for fold in folds
                    for part in [REFIT, *(inner["validation"] for inner in fold["inner"])]
                    for policy in (GROUP_POLICY, RECORD_POLICY)}
        if self._ready_checks.keys() != expected:
            raise ValueError("M3 fit readiness checks are incomplete")
        if ({case.scenario_id for case in self.cases.values()} != set(self.protocol["scenarios"])
            or any(case.snapshot_id != self.repository.snapshot_id for case in self.cases.values())):
            raise ValueError("Case scenarios or snapshot differ from the verified fold plan")
        if self.protocol["regularization_c"] != list(C_GRID) or self.protocol["primary_budget"] != 20:
            raise ValueError("Unsupported inner validation grid or budget")

    def split_binding(self, fold_id: str, partition: str, policy: str, model: str) -> dict:
        if (policy, model) not in LEARNED_VARIANTS:
            raise ValueError("Unsupported review policy and model combination")
        _, scenarios = _parts(self.protocol, fold_id, partition)
        fold_token = fingerprint(["fold-v1", self.case_sha256, fold_id])
        split = fingerprint(["fit-split-v1", self.protocol_sha256, fold_token, partition, scenarios])
        return {"snapshot_id": self.repository.snapshot_id, "fold_token": fold_token, "split_sha256": split,
                "policy": policy, "model": model, "feature_schema_id": FEATURE_SCHEMAS[model],
                "features": list(feature_names(model)), "seed": self.protocol["seed"]}

    def _scenario_cases(self, scenario):
        return sorted((case for case in self.cases.values() if case.scenario_id == scenario),
                      key=lambda case: case.case_id)

    def _validation_data(self, case, policy):
        key = (case.case_id, policy)
        if key in self._validation_vectors:
            return self._validation_vectors[key]
        # Replays of equal vectors have equal scores. Keep the first 20 IDs per vector,
        # which is enough to reproduce the first 20 ranks for every C and both feature widths.
        vectors = defaultdict(list)
        anchor, units = case_units(self.repository, replace(case, review_unit_policy_id=policy))
        count = 0
        budget = self.protocol["primary_budget"]
        for unit in units:
            count += 1
            obs = unit.representative
            values = features(anchor, obs)
            identity = unit.unit_id
            order = vectors[values]
            if len(order) < budget:
                insort(order, identity)
            elif identity < order[-1]:
                order.pop()
                insort(order, identity)
        self._validation_vectors[key] = vectors, count
        return vectors, count

    def _sample_features(self, case, policy, admitted):
        key = (case.case_id, policy)
        if key in self._fit_features:
            return self._fit_features[key]
        requested = {identity for identity, _ in admitted}
        if len(requested) != len(admitted):
            raise ValueError(f"Duplicate admitted unit for {case.case_id}")
        anchor, units = case_units(self.repository, replace(case, review_unit_policy_id=policy))
        numeric = {}
        for unit in units:
            if unit.unit_id in requested:
                obs = unit.representative
                numeric[unit.unit_id] = features(anchor, obs), obs.detector, obs.signature
                if numeric.keys() == requested:
                    break
        if numeric.keys() != requested:
            raise ValueError(f"M3 fit units did not resolve in the replay universe for {case.case_id}")
        self._fit_features[key] = numeric
        return numeric

    def _fit_rows(self, scenarios, policy):
        fit_rows = {}
        per_scenario_groups = {}
        with closing(sqlite3.connect(":memory:")) as database:
            for scenario in scenarios:
                cases = self._scenario_cases(scenario)
                rows = []
                for case in cases:
                    # Authenticate the complete M3 file by digest, then decode only the
                    # approved cases of this fit. Validation never calls this lookup.
                    path = f'$.examples."{policy}"."{case.case_id}"'
                    payload, = database.execute("SELECT json_extract(?, ?)", (self._inventory, path)).fetchone()
                    if payload is None:
                        continue
                    admitted = json.loads(payload)
                    if not admitted:
                        continue
                    numeric = self._sample_features(case, policy, admitted)
                    for identity, label in admitted:
                        if type(label) is not int or label not in (0, 1):
                            raise ValueError("Malformed M3 fit label")
                        rows.append(FitRow(case.case_id, identity, label, *numeric[identity]))
                if rows:
                    fit_rows[scenario] = rows
                    # Bind the portable token to this scenario's opaque anchor locators.
                    per_scenario_groups[scenario] = fingerprint(
                        ["fit-group-v1", self.repository.snapshot_id, [case.anchor_record_id for case in cases]]
                    )
        return fit_rows, per_scenario_groups

    def prepare(self, fold_id: str, partition: str, policy: str, model: str, output: Path) -> dict:
        start = perf_counter()
        binding = self.split_binding(fold_id, partition, policy, model)
        _, scenarios = _parts(self.protocol, fold_id, partition)
        check = self._ready_checks[fold_id, partition, policy]
        if scenarios != check["fit_scenarios"]:
            raise ValueError("Requested fit scenarios differ from the frozen readiness check")
        rows, groups = self._fit_rows(scenarios, policy)
        flat = [(scenario, row) for scenario, examples in rows.items() for row in examples]
        distinct = {label: len({(scenario, row.unit_id) for scenario, row in flat if row.label == label})
                    for label in (0, 1)}
        both = sum({row.label for row in examples} == {0, 1} for examples in rows.values())
        if (both != check["scenarios_with_both_classes"] or distinct != {0: check["negative_units"], 1: check["positive_units"]}
            or both < self.protocol["min_fit_scenarios_with_both_classes"]
            or min(distinct.values()) < self.protocol["min_distinct_fit_units_per_class"]):
            raise ValueError("Resolved fit class support differs from the frozen gate")
        width = len(binding["features"])
        with stage_directory(output) as staging:
            bundle = staging / "bundle"
            bundle.mkdir()
            csv_path = bundle / DATA_FILE
            with csv_path.open("w", encoding="utf-8", newline="") as destination:
                writer = csv.writer(destination, lineterminator="\n")
                writer.writerow(binding["features"] + CSV_METADATA)
                writer.writerows(_csv_rows(rows, width, groups))
            manifest = binding | {
                "schema_version": SCHEMA_VERSION, "fit_spec": FIT_SPEC,
                "group_tokens": sorted(groups.values()), "csv_sha256": file_sha256(csv_path),
                "rows": len(flat), "columns": width, "classes": dict(Counter(str(row.label) for _, row in flat)),
            }
            manifest["bundle_id"] = fingerprint(manifest)
            write_json(bundle / MANIFEST_FILE, manifest)
            preparation = {"schema_version": SCHEMA_VERSION, "bundle_id": manifest["bundle_id"],
                           "fold_id": fold_id, "partition": partition, "fit_scenarios": scenarios,
                           "case_catalog_sha256": self.case_sha256, "protocol_sha256": self.protocol_sha256,
                           "quarantine": self.ready["quarantine"]["quarantined_record_counts"],
                           "realized_cases": len({row.case_id for _, row in flat}), "distinct_units": distinct,
                           "class_counts": manifest["classes"], "row_count": len(flat),
                           "per_source_count": dict(Counter(row.detector for _, row in flat)),
                           "preparation_wall_s": perf_counter() - start, "peak_process_rss_bytes": peak_rss_bytes()}
            # Fit metadata (scenario/case names) is outside the portable subdirectory.
            write_json(staging / "preparation.local.json", preparation)
            if partition == REFIT and (policy, model) == (GROUP_POLICY, CONTEXT):
                self._write_signature_table(staging, manifest, rows, width, groups)
        return manifest

    def _write_signature_table(self, directory, manifest, rows, width, groups):
        draws = [row for _, examples in sorted(rows.items()) for row in examples]
        weights = [values[width + 1] for values in _csv_rows(rows, width, groups)]
        prior = fsum(weight for row, weight in zip(draws, weights) if row.label == 1) / fsum(weights)
        positives = defaultdict(float)
        totals = defaultdict(float)
        for row, weight in zip(draws, weights):
            if row.signature:
                key = row.detector, row.signature
                totals[key] += weight
                positives[key] += row.label * weight
        table = {"schema_version": SCHEMA_VERSION, "bundle_id": manifest["bundle_id"], "prior": prior,
                 "scores": [[*key, (positives[key] + 10 * prior) / (total + 10)]
                            for key, total in sorted(totals.items())]}
        table["artifact_id"] = fingerprint(table)
        write_json(directory / "signature.local.json", table)

    def validate(self, fold_id: str, partition: str, bundle_path: Path, artifact_path: Path) -> dict:
        start = perf_counter()
        if partition == REFIT:
            raise ValueError("Recall validation is restricted to matching inner scenarios")
        if not self._verified_reference:
            if file_sha256(self.reference_path) != self.case_manifest["provisional_sha256"]:
                raise ValueError("Inner validation reference database does not match the M3 digest")
            self._verified_reference = True
        bundle = read_bundle_manifest(bundle_path)
        binding = self.split_binding(fold_id, partition, bundle["policy"], bundle["model"])
        if any(bundle[key] != value for key, value in binding.items()):
            raise ValueError("Inner validation artifact belongs to a different partition")
        scorer, parity = load_scorer(bundle, artifact_path)
        artifact = _read(artifact_path)
        result = {"schema_version": SCHEMA_VERSION, "fold_id": fold_id, "validation": partition,
                  "policy": scorer.policy, "model": scorer.model, "regularization_c": artifact["regularization_c"],
                  "scorer_id": scorer.artifact_id, "bundle_id": bundle["bundle_id"], "parity": parity}
        cases = []
        for case in self._scenario_cases(partition):
            label = "group" if scorer.policy == GROUP_POLICY else "record"
            reference_count = self.case_manifest["cases"][case.case_id][f"{label}_reference_count"]
            if reference_count == 0:
                continue
            vectors, count = self._validation_data(case, scorer.policy)
            width = len(scorer.coefficients)
            budget = self.protocol["primary_budget"]
            top = nsmallest(budget, ((-scorer.score_vector(vector[:width]), ids) for vector, ids in vectors.items()),
                            key=lambda row: (row[0], row[1][0]))
            # Each bucket is sorted by unit ID. Multiway ranking includes all tied buckets
            # that can contribute an ID to the top budget.
            selected = [unit for _, unit in nsmallest(budget, ((score, unit) for score, ids in top for unit in ids))]
            hits = self._reference_hits(case.case_id, scorer.policy, selected)
            if not 0 <= hits <= min(reference_count, len(selected)) or reference_count > count:
                raise ValueError("Inner validation reference count exceeds the replay universe")
            cases.append({"case_id": case.case_id, "reference_count": reference_count, "hits": hits,
                          "candidate_count": count, "selected_count": len(selected), "recall_at_20": hits / reference_count})
        if not cases:
            raise ValueError("Inner validation has no case with a defined full-source reference")
        return result | {"cases": cases, "scenario_recall_at_20": fsum(case["recall_at_20"] for case in cases) / len(cases),
                         "validation_wall_s": perf_counter() - start, "peak_process_rss_bytes": peak_rss_bytes()}

    def _reference_hits(self, case_id, policy, selected):
        if not selected:
            return 0
        uri = self.reference_path.as_uri()
        placeholders = ", ".join("?" for _ in selected)
        with closing(sqlite3.connect(uri + "?mode=ro&immutable=1", uri=True)) as database:
            if policy == GROUP_POLICY:
                sql = f"""SELECT count(DISTINCT group_id) FROM strict_records
                          WHERE case_id = ? AND in_group_reference = 1 AND group_id IN ({placeholders})"""
            else:
                sql = f"SELECT count(*) FROM strict_records WHERE case_id = ? AND record_id IN ({placeholders})"
            hits, = database.execute(sql, (case_id, *selected)).fetchone()
        return hits


def select_c(protocol, fold_id, policy, model, candidates: list[dict]) -> dict:
    fold, _ = _parts(protocol, fold_id, REFIT)
    expected = {inner["validation"] for inner in fold["inner"]}
    if (policy, model) not in LEARNED_VARIANTS:
        raise ValueError("Unsupported review policy and model combination")
    recalls = defaultdict(dict)
    bundle_ids = defaultdict(set)
    for result in candidates:
        if (result["fold_id"], result["policy"], result["model"]) != (fold_id, policy, model):
            raise ValueError("Inner result belongs to a different fold or variant")
        validation, c = result["validation"], result["regularization_c"]
        recall = result["scenario_recall_at_20"]
        if validation not in expected or c not in C_GRID or validation in recalls[c] or not 0 <= recall <= 1:
            raise ValueError("Unexpected, duplicate or undefined inner validation result")
        recalls[c][validation] = recall
        bundle_ids[validation].add(result["bundle_id"])
    if any(len(ids) > 1 for ids in bundle_ids.values()):
        raise ValueError("Candidates for the same inner scenario used different fit bundles")
    means = {c: fsum(recalls[c][scenario] for scenario in sorted(expected)) / len(expected)
             for c in C_GRID if recalls[c].keys() == expected}
    if not means:
        raise ValueError("No C has complete inner validation coverage")
    best = max(means.values())
    winner = min(c for c, mean in means.items() if best - mean <= 1e-12)
    return {"schema_version": SCHEMA_VERSION, "fold_id": fold_id, "policy": policy, "model": model,
            "selected_c": winner, "inner_scenario_macro_recall_at_20": {str(c): value for c, value in means.items()},
            "validation_scenarios": sorted(expected)}


def train_fold(workspace: TrainingWorkspace, fold_id, policy, model, output: Path) -> dict:
    fold, _ = _parts(workspace.protocol, fold_id, REFIT)
    validations = []
    prepared = []
    fits = []
    with stage_directory(output) as staging:
        for partition in [*(inner["validation"] for inner in fold["inner"]), REFIT]:
            task = staging / partition
            bundle = task / "bundle"
            if partition == REFIT:
                selection = select_c(workspace.protocol, fold_id, policy, model, validations)
                write_json(staging / "selection.json", selection)
            workspace.prepare(fold_id, partition, policy, model, task)
            prepared.append(_read(task / "preparation.local.json"))
            for c in ([selection["selected_c"]] if partition == REFIT else C_GRID):
                candidate = task / f"c-{c}"
                fits.append(fit_bundle(bundle, c, candidate))
                artifact_path = candidate / "scorer.json"
                if partition == REFIT:
                    registration = register_scorer(bundle, artifact_path, staging / "registered")
                else:
                    validation = workspace.validate(fold_id, partition, bundle, artifact_path)
                    write_json(candidate / "inner-validation.local.json", validation)
                    validations.append(validation)
        summary = selection | {
            "scorer_id": registration["scorer_id"], "refit_bundle_id": registration["bundle_id"],
            "numeric_parity_max_abs_error": max(fit["parity"]["max_abs_error"] for fit in fits),
            "max_solver_iterations": max(fit["iterations"] for fit in fits),
            "bundles": len(prepared), "converged_fits": len(fits), "inner_validations": len(validations),
            "preparation_wall_s": fsum(report["preparation_wall_s"] for report in prepared),
            "fit_wall_s": fsum(report["fit_wall_s"] for report in fits),
            "validation_wall_s": fsum(report["validation_wall_s"] for report in validations),
            "preparation_peak_process_rss_bytes": max(report["peak_process_rss_bytes"] for report in prepared),
            "fit_peak_process_rss_bytes": max(report["peak_process_rss_bytes"] for report in fits),
            "validation_peak_process_rss_bytes": max(report["peak_process_rss_bytes"] for report in validations),
        }
        write_json(staging / "summary.json", summary)
    return summary


def register_scorer(bundle_path: Path, artifact_path: Path, output: Path) -> dict:
    bundle = read_bundle_manifest(bundle_path)
    if file_sha256(bundle_path / DATA_FILE) != bundle["csv_sha256"]:
        raise ValueError("Scorer import requires the verified training CSV")
    scorer, parity = load_scorer(bundle, artifact_path)
    report = {"schema_version": SCHEMA_VERSION, "scorer_id": scorer.artifact_id, "bundle_id": bundle["bundle_id"],
              "snapshot_id": scorer.snapshot_id, "policy": scorer.policy, "model": scorer.model, "parity": parity}
    with stage_directory(output) as staging:
        write_json(staging / MANIFEST_FILE, bundle)
        write_json(staging / "scorer.json", _read(artifact_path))
        write_json(staging / "import.json", report)
    return report
