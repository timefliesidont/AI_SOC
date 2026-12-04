"""Offline metrics for verified predictions and the frozen documented reference."""

import hashlib
from collections import defaultdict
from math import fsum, isclose, log2
from statistics import median

from ai_soc.artifacts import write_json
from ai_soc.contracts import GROUP_POLICY, SCHEMA_VERSION, canonical_json, file_sha256, fingerprint
from ai_soc.ranking import CONTEXT
from ai_soc.replay import ALL_ARCHIVED, CasePreset, case_units
from ai_soc.research.metrics import recovery_counts
from ai_soc.research.predictions import FrozenPredictions, condition_key, read_json, seal
from ai_soc.research.references import offline_snapshot


def rank_metrics(ranked, visible, full_count, budget):
    hit_ranks = [rank for rank, entry in enumerate(ranked[:budget], 1)
                 if entry["unit_id"] in visible]
    total, available = full_count, len(visible)
    metrics = recovery_counts(total, available, len(hit_ranks))
    ideal = fsum(1 / log2(i + 1) for i in range(1, min(budget, available) + 1))
    metrics["undefined_reasons"]["documented_ndcg"] = None if ideal else (
        "empty_visible_reference" if total else "empty_reference"
    )
    metrics["undefined_reasons"]["documented_rr"] = None if total else "empty_reference"
    if total and available and not isclose(
        metrics["visibility"] * metrics["survivor_recall"], metrics["full_reference_recall"], abs_tol=1e-12
    ):
        raise ValueError("Reference metric product identity failed")
    return metrics | {
        "budget": budget, "returned": len(ranked[:budget]), "reference_units_lost": total - available,
        "documented_yield": len(hit_ranks) / budget if total else None,
        "full_reference_ceiling": min(budget, available) / total if total else None,
        "documented_ndcg": fsum(1 / log2(i + 1) for i in hit_ranks) / ideal if ideal else None,
        "documented_rr": ((1 / hit_ranks[0]) if hit_ranks else 0) if total else None,
    }


def _reference(source, case, catalog):
    rows = source.execute("""
        SELECT s.record_id, s.group_id, s.detector, s.phase_start, s.phase_end, s.phase_name,
               s.in_group_reference, o.event_time_s, o.scenario_id, o.detector
        FROM frozen.strict_records s LEFT JOIN evidence.observations o USING(record_id)
        WHERE s.case_id = ?
    """, (case.case_id,))
    units = {}
    anchor_phase = catalog["anchor_phase"]
    excluded_phases = {(anchor_phase["start"], anchor_phase["end"], anchor_phase["name"])}
    grouped = case.review_unit_policy_id == GROUP_POLICY
    for record, group, detector, start, end, phase, in_group, second, scenario, observed_detector in rows:
        if (record == case.anchor_record_id or scenario != case.scenario_id or detector != observed_detector
            or not case.window_start_s <= second < case.window_end_s or not start <= second < end):
            raise ValueError("Frozen reference record lies outside the case or its documented phase")
        phase_key = (start, end, phase)
        if grouped and not in_group:
            excluded_phases.add(phase_key)
            continue
        identity = group if grouped else record
        owner, events = units.setdefault(identity, (detector, {}))
        if owner != detector:
            raise ValueError("Frozen grouped references mix detectors")
        events[phase_key] = min(events.get(phase_key, second), second)
    expected = catalog["group_reference_count" if grouped else "record_reference_count"]
    if len(units) != expected:
        raise ValueError("Reference cardinality differs from the frozen case manifest")
    return units, excluded_phases


def _phase_times(entries):
    times = {}
    for by_phase in entries:
        for phase, second in by_phase.items():
            times[phase] = min(times.get(phase, second), second)
    return times


def _phases(case, windows, excluded, full, visible, retrieved):
    rows = []
    for start, end, name in windows:
        phase = (start, end, name)
        gap = None
        if end <= case.window_start_s or start >= case.window_end_s:
            status = "outside_window"
        elif phase not in full:
            status = "anchor_only_support" if phase in excluded else "no_documented_in_window_support"
        elif phase not in visible:
            status = "unavailable"
        elif phase not in retrieved:
            status = "visible_but_missed"
        else:
            status = "retrieved"
            gap = retrieved[phase] - visible[phase]
        rows.append({"phase": name, "start_s": start, "end_s": end, "status": status, "first_hit_gap_s": gap})
    gaps = [row["first_hit_gap_s"] for row in rows if row["first_hit_gap_s"] is not None]
    return recovery_counts(len(full), len(visible), len(retrieved)) | {
        "occurrences": rows, "median_first_hit_gap_s": median(gaps) if gaps else None,
        "gap_support": len(gaps),
    }


def _check_membership(repo, case, detector, visible, runs):
    digest = hashlib.sha256()
    _, units = case_units(repo, case, detector)
    missing = set(visible)
    selected = {}
    for run in runs:
        for entry in run["ranked"]:
            members = tuple(row["record_id"] for row in entry["members"])
            if selected.setdefault(entry["unit_id"], members) != members:
                raise ValueError("Rankers disagree on selected member provenance")
    count = members = 0
    for unit in units:
        missing.discard(unit.unit_id)
        expected = selected.pop(unit.unit_id, None)
        if expected is not None and expected != unit.member_ids:
            raise ValueError("Selected group is missing candidate members")
        digest.update(canonical_json([unit.unit_id, unit.member_ids]) + b"\n")
        count += 1
        members += len(unit.member_ids)
    if missing or selected:
        raise ValueError(f"Replay candidates are missing {len(missing)} documented and {len(selected)} selected units")
    run = runs[0]
    if (digest.hexdigest(), count, members) != (
        run["candidate_membership_sha256"], run["candidate_count"], run["candidate_member_count"]
    ):
        raise ValueError("Candidate membership differs from the frozen replay")


def _mean(values):
    return fsum(values) / len(values) if values else None


def _scenario_summary(values):
    """Average matched case values within scenario, with explicit undefined counts."""
    groups = defaultdict(list)
    observed = 0
    for scenario, value in values:
        observed += 1
        if value is not None:
            groups[scenario].append(value)
    by_scenario = {scenario: _mean(scores) for scenario, scores in sorted(groups.items())}
    realized = list(by_scenario.values())
    return {
        "macro_mean": _mean(realized), "scenario_means": by_scenario,
        "median": median(realized) if realized else None,
        "range": [min(realized), max(realized)] if realized else None,
        "cases": sum(map(len, groups.values())), "scenarios": len(realized),
        "undefined_cases": observed - sum(map(len, groups.values())),
        "positive": sum(x > 1e-12 for x in realized), "ties": sum(abs(x) <= 1e-12 for x in realized),
        "negative": sum(x < -1e-12 for x in realized),
        "leave_one_scenario_out": {omitted: _mean([x for name, x in by_scenario.items() if name != omitted])
                                   for omitted in by_scenario},
    }


def _diff(a, b):
    return a - b if a is not None and b is not None else None


def _paired_statistics(rows, conditions):
    by_case = defaultdict(dict)
    for cell in rows:
        key = (cell["case_id"], cell["scenario_id"], cell["policy"])
        by_case[key][cell["condition"], cell["method"]] = cell
    pairs = []
    for (case, scenario, policy), cells in by_case.items():
        methods = sorted({method for _, method in cells.keys()} - {"host_time"})
        for measurement in cells[ALL_ARCHIVED, "host_time"]["metrics"]:
            for method in methods:
                all_base = cells[ALL_ARCHIVED, "host_time"]["metrics"][measurement]
                all_other = cells[ALL_ARCHIVED, method]["metrics"][measurement]
                all_lift = _diff(all_other["full_reference_recall"], all_base["full_reference_recall"])
                for condition in conditions:
                    base_cell = cells[condition, "host_time"]
                    base = base_cell["metrics"][measurement]
                    other = cells[condition, method]["metrics"][measurement]
                    lift = _diff(other["full_reference_recall"], base["full_reference_recall"])
                    pairs.append({
                        "case_id": case, "scenario_id": scenario, "policy": policy, "condition": condition,
                        "method": method, "budget": int(measurement),
                        "visibility": base["visibility"], "baseline_recall": base["full_reference_recall"],
                        "method_recall": other["full_reference_recall"], "lift": lift,
                        "change_in_lift": _diff(lift, all_lift),
                        "baseline_change": _diff(base["full_reference_recall"], all_base["full_reference_recall"]),
                        "method_change": _diff(other["full_reference_recall"], all_other["full_reference_recall"]),
                        "baseline_survivor_recall": base["survivor_recall"],
                        "method_survivor_recall": other["survivor_recall"],
                        "survivor_lift": _diff(other["survivor_recall"], base["survivor_recall"]),
                        "hits_difference": _diff(other["hits"], base["hits"]),
                        "no_candidate_change": base_cell["no_candidate_change"],
                        "withheld_anchor": base_cell["withheld_anchor"],
                    })
    measures = ("visibility", "baseline_recall", "method_recall", "lift", "change_in_lift", "baseline_change",
                "method_change", "baseline_survivor_recall", "method_survivor_recall", "survivor_lift", "hits_difference")
    groups = defaultdict(list)
    for row in pairs:
        group = (row["policy"], row["method"], row["budget"])
        groups[group + (row["condition"],)].append(row)
        if row["condition"] != ALL_ARCHIVED:
            groups[group + ("withheld_equal_weight",)].append(row)
    summaries = []
    for (policy, method, budget, condition), group in sorted(groups.items()):
        summary = {"policy": policy, "method": method, "budget": budget, "condition": condition}
        for measure in measures:
            if condition == "withheld_equal_weight":
                scenarios = defaultdict(lambda: defaultdict(list))
                for row in group:
                    bucket = scenarios[row["scenario_id"]][row["condition"]]
                    if row[measure] is not None:
                        bucket.append(row[measure])
                summary[measure] = _scenario_summary(
                    (scenario, _mean([_mean(mask) for mask in masks.values()]) if all(masks.values()) else None)
                    for scenario, masks in sorted(scenarios.items())
                )
                summary[measure]["cases"] = len({row["case_id"] for row in group if row[measure] is not None})
                summary[measure]["case_condition_pairs"] = sum(row[measure] is not None for row in group)
            else:
                summary[measure] = _scenario_summary((row["scenario_id"], row[measure]) for row in group)
        summaries.append(summary)
    return pairs, summaries


def _secondary_summaries(cells):
    buckets = defaultdict(list)
    for cell in cells:
        for budget, values in cell["metrics"].items():
            buckets[cell["policy"], cell["method"], cell["condition"], int(budget)].append((cell["scenario_id"], values))
    return [
        {"policy": policy, "method": method, "condition": condition, "budget": budget,
         **{field: _scenario_summary((scenario, values[field]) for scenario, values in rows)
            for field in ("documented_yield", "documented_ndcg", "documented_rr", "full_reference_ceiling")}}
        for (policy, method, condition, budget), rows in sorted(buckets.items())
    ]


def _control_summaries(cells):
    contextual = {(cell["case_id"], cell["condition"]): cell for cell in cells
                  if cell["policy"] == GROUP_POLICY and cell["method"] == CONTEXT}
    paired = defaultdict(list)
    for cell in cells:
        if cell["policy"] != GROUP_POLICY or cell["method"] in {CONTEXT, "host_time"}:
            continue
        main = contextual[cell["case_id"], cell["condition"]]
        for budget, metrics in cell["metrics"].items():
            lift = _diff(main["metrics"][budget]["full_reference_recall"], metrics["full_reference_recall"])
            paired[cell["method"], cell["condition"], int(budget)].append((cell["scenario_id"], lift))
    return [{"comparator": method, "condition": condition, "budget": budget,
             "context_minus_comparator_recall": _scenario_summary(rows)}
            for (method, condition, budget), rows in sorted(paired.items())]


def score_predictions(root, snapshot, draft, protocol, output, *, check_membership=True):
    predictions = FrozenPredictions(root)
    verification = predictions.verified()
    if fingerprint(protocol) != predictions.plan["protocol_sha256"]:
        raise ValueError("Assessor protocol differs from the prediction plan")
    if file_sha256(draft / "manifest.json") != predictions.plan["case_manifest_sha256"]:
        raise ValueError("Assessor case manifest differs from the prediction plan")
    ref = draft.resolve() / "provisional.sqlite"
    if file_sha256(ref) != predictions.plan["reference_sha256"]:
        raise ValueError("Assessor reference bytes differ from the prediction plan")
    verify_reference_phase_names = set().union(*protocol["anchor_strata"].values())
    catalog = read_json(draft / "manifest.json")["cases"]
    cells = []
    with offline_snapshot(snapshot) as (repo, source):
        if repo.snapshot_id != predictions.plan["snapshot_id"]:
            raise ValueError("Assessor snapshot differs from the prediction plan")
        source.execute("ATTACH DATABASE ? AS frozen", (ref.as_uri() + "?mode=ro&immutable=1",))
        for batch in predictions.plan["batches"]:
            case = CasePreset(**batch["case"])
            units, excluded = _reference(source, case, catalog[case.case_id])
            full_phases = _phase_times(events for _, events in units.values())
            windows = [row for row in source.execute("""
                SELECT start_s, end_s, phase_name FROM phase_windows WHERE scenario_id = ?
                ORDER BY start_s, end_s, phase_name
            """, (case.scenario_id,)) if row[2] in verify_reference_phase_names]
            full_membership = None
            for detector in predictions.plan["conditions"]:
                visible = {identity: events for identity, (owner, events) in units.items() if owner != detector}
                visible_phases = _phase_times(visible.values())
                runs = [predictions.load(case, detector, method) for method in batch["methods"]]
                if check_membership:
                    _check_membership(repo, case, detector, visible, runs)
                for run in runs:
                    method = run["method"]
                    if detector is None:
                        full_membership = run["candidate_membership_sha256"]
                    metrics = {str(k): rank_metrics(run["ranked"], visible, len(units), k)
                               for k in predictions.plan["budgets"]}
                    focus = run["ranked"][:predictions.plan["primary_budget"]]
                    hits = _phase_times(visible[entry["unit_id"]] for entry in focus if entry["unit_id"] in visible)
                    cells.append({
                        "case_id": case.case_id, "scenario_id": case.scenario_id, "policy": case.review_unit_policy_id,
                        "condition": condition_key(detector), "method": method, "scorer_id": run["scorer_id"],
                        "withheld_anchor": run["anchor"]["from_withheld_detector"],
                        "no_candidate_change": detector is not None and full_membership == run["candidate_membership_sha256"],
                        "candidate_count": run["candidate_count"], "candidate_member_count": run["candidate_member_count"],
                        "selected_member_count_at_20": sum(entry["member_count"] for entry in focus),
                        "metrics": metrics, "phases_at_20": _phases(case, windows, excluded, full_phases, visible_phases, hits),
                    })
    case_pairs, summary = _paired_statistics(cells, [condition_key(detector) for detector in predictions.plan["conditions"]])
    report = seal({
        "schema_version": SCHEMA_VERSION, "prediction_stable_sha256": predictions.manifest["stable_sha256"],
        "reference_sha256": predictions.plan["reference_sha256"], "verification_cells": verification["cells"],
        "cells": cells, "case_pairs": case_pairs, "paired_summary": summary,
        "secondary_summary": _secondary_summaries(cells),
        "control_summary": _control_summaries(cells),
        "primary_at_20": [row for row in summary
                          if (row["policy"], row["method"], row["budget"]) == (GROUP_POLICY, CONTEXT, 20)],
    }, "assessment_sha256")
    write_json(output, report)
    return report
