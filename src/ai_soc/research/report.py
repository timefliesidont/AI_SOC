"""Build report tables and publication figures from sealed evaluation artifacts."""

import csv
from collections import Counter
from pathlib import Path

from ai_soc.artifacts import stage_directory, write_json
from ai_soc.contracts import GROUP_POLICY, RECORD_POLICY, SCHEMA_VERSION, file_sha256
from ai_soc.ranking import CONTEXT
from ai_soc.replay import CasePreset
from ai_soc.research.predictions import FrozenPredictions, read_json, verify_seal

BASELINE = "host_time"
CONDITIONS = {
    "all_archived": "All archived",
    "aminer": "AMiner withheld",
    "suricata": "Suricata withheld",
    "wazuh": "Wazuh withheld",
}
MASKED_SUMMARY = "withheld_equal_weight"
PHASES = {
    "network_scans": "Network scans", "service_scans": "Service scans", "wpscan": "WPScan",
    "dirb": "Directory scan", "webshell": "Web shell", "cracking": "Credential cracking",
    "reverse_shell": "Reverse shell", "privilege_escalation": "Privilege escalation",
}
METHODS = {BASELINE: "Host and time", CONTEXT: "Learned context"}
COLORS = {BASELINE: "#315678", CONTEXT: "#9c4325"}


def _csv(path, rows):
    if not rows:
        raise ValueError(f"Report table {path.name} has no rows")
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _primary_rows(primary):
    for row in primary:
        yield {
            "condition": row["condition"], "cases": row["lift"]["cases"], "scenarios": row["lift"]["scenarios"],
            **{field: row[field]["macro_mean"] for field in (
                "visibility", "baseline_survivor_recall", "method_survivor_recall", "baseline_recall", "method_recall",
                "lift", "change_in_lift",
            )},
            **{f"scenarios_{sign}": row["lift"][sign] for sign in ("positive", "ties", "negative")},
        }


def _scenario_rows(rows, metrics):
    for row in rows:
        for metric in metrics:
            values = row[metric]
            labels = {key: value for key, value in row.items() if not isinstance(value, dict)}
            for scenario, value in values["scenario_means"].items():
                yield labels | {
                    "metric": metric, "scenario_id": scenario, "value": value,
                    "macro_mean_excluding_scenario": values["leave_one_scenario_out"][scenario],
                }


def _case_rows(cells):
    for cell in cells:
        label = {key: value for key, value in cell.items() if key not in {"metrics", "phases_at_20"}}
        for values in cell["metrics"].values():
            yield label | {key: value for key, value in values.items() if key != "undefined_reasons"} | {
                "undefined_metrics": "; ".join(
                    f"{key}={reason}" for key, reason in values["undefined_reasons"].items() if reason
                ),
            }


def _phase_rows(cells):
    for cell in cells:
        phase = cell["phases_at_20"]
        for occurrence in phase["occurrences"]:
            yield {key: cell[key] for key in ("case_id", "scenario_id", "policy", "condition", "method")} | occurrence


def _case_inventory(predictions, assessment):
    all_sources = {(cell["case_id"], cell["policy"]): cell for cell in assessment["cells"]
                   if cell["condition"] == "all_archived" and cell["method"] == BASELINE}
    for batch in predictions.plan["batches"]:
        case = CasePreset(**batch["case"])
        cell = all_sources[case.case_id, case.review_unit_policy_id]
        run = predictions.load(case, None, BASELINE)
        yield {
            "case_id": case.case_id, "scenario_id": case.scenario_id, "policy": case.review_unit_policy_id,
            "anchor_stratum": case.case_id.rsplit("-", 1)[-1], "anchor_detector": run["anchor"]["observation"]["detector"],
            "candidate_units": cell["candidate_count"], "candidate_members": cell["candidate_member_count"],
            "documented_units": cell["metrics"]["20"]["reference_count"],
            "documented_phase_occurrences": cell["phases_at_20"]["reference_count"],
        }


def _examples(cells):
    learned = [cell for cell in cells if cell["policy"] == GROUP_POLICY and cell["method"] == CONTEXT]
    illustrative = min(
        cell["case_id"] for cell in learned if cell["condition"] == "aminer"
        and cell["phases_at_20"]["visible_reference_count"] >= 2
    )
    all_recall = {cell["case_id"]: cell["metrics"]["20"]["full_reference_recall"] for cell in learned
                  if cell["condition"] == "all_archived"}
    declines = [
        (cell["metrics"]["20"]["full_reference_recall"] - all_recall[cell["case_id"]],
         cell["case_id"], cell["condition"])
        for cell in learned if cell["condition"] != "all_archived"
        and cell["metrics"]["20"]["full_reference_recall"] is not None and all_recall[cell["case_id"]] is not None
    ]
    change, case_id, detector = min(declines)
    if change >= 0:
        raise ValueError("No decline is available for the prespecified error illustration")
    return illustrative, {"case_id": case_id, "condition": detector, "recall_change": change}


def _timeline(predictions, case_id, detector):
    case = next(CasePreset(**batch["case"]) for batch in predictions.plan["batches"]
                if batch["case"]["case_id"] == case_id and batch["case"]["review_unit_policy_id"] == GROUP_POLICY)
    for method in METHODS:
        run = predictions.load(case, detector, method)
        top = {entry["rank"]: entry for entry in run["ranked"][:predictions.plan["primary_budget"]]}
        for rank in run["timeline"]:
            if rank not in top:
                continue
            entry = top[rank]
            obs = entry["observation"]
            yield {
                "case_id": case_id, "condition": detector, "method": method, "rank": rank,
                "seconds_from_anchor": obs["event_time_s"] - run["anchor"]["observation"]["event_time_s"],
                "detector": obs["detector"], "representative_record_id": obs["record_id"],
                "member_count": entry["member_count"], **entry["locator"],
                "prediction_file": predictions.manifest["cells"][
                    f"{case_id}--{GROUP_POLICY}--{detector}--{method}"
                ]["path"],
            }


def _configure_plots():
    try:
        import matplotlib
    except ModuleNotFoundError as error:
        if error.name != "matplotlib":
            raise
        raise ValueError("Install the locked report dependency group to build figures.") from error

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
        "axes.spines.right": False, "axes.labelcolor": "#202b36", "text.color": "#202b36",
        "axes.titleweight": "bold", "svg.hashsalt": "ait-ads-v1-report", "svg.fonttype": "none",
    })
    return plt


def _save(plt, figure, path):
    figure.savefig(path, metadata={"Date": None, "Creator": "AI_SOC evaluation report"})
    plt.close(figure)
    # Matplotlib leaves spaces at wrapped path lines. The SVG newline already separates commands.
    svg = path.read_text(encoding="utf-8")
    path.write_text("\n".join(line.rstrip() for line in svg.splitlines()) + "\n", encoding="utf-8")


def _paired_figure(plt, primary, folder):
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.1), layout="constrained", sharex=True, sharey=True)
    fig.suptitle("Scenario differences in documented recall at 20 grouped slots", fontsize=15, weight="bold")
    scenarios = sorted(primary["all_archived"]["lift"]["scenario_means"])
    for ax, (condition, name) in zip(axes.flat, CONDITIONS.items(), strict=True):
        scores = primary[condition]["lift"]
        x = [100 * scores["scenario_means"][scenario] for scenario in scenarios]
        ax.axvline(0, color="#697580", lw=0.8, ls="--")
        ax.scatter(x, range(len(x)), color=[COLORS[CONTEXT] if n >= 0 else COLORS[BASELINE] for n in x], zorder=3)
        ax.axvline(100 * scores["macro_mean"], color="#151d25", lw=1.4, alpha=0.55)
        ax.set_yticks(range(len(x)), scenarios)
        ax.set_title(name, loc="left")
        ax.grid(axis="y", color="#e2e7ec", lw=0.7)
    axes[0, 0].invert_yaxis()
    fig.supxlabel("Learned context minus host and time (percentage points) · Solid rule shows scenario macro mean")
    _save(plt, fig, folder / "paired-recall.svg")


def _budget_figure(plt, assessment, folder):
    fig, axes = plt.subplots(2, 4, figsize=(12.2, 5.9), layout="constrained", sharey="row")
    fig.suptitle("Documented full-reference recall by review budget", fontsize=15, weight="bold")
    for i, (policy, unit) in enumerate(((GROUP_POLICY, "Grouped slots"), (RECORD_POLICY, "Raw records"))):
        for j, (condition, name) in enumerate(CONDITIONS.items()):
            ax = axes[i, j]
            rows = sorted(
                (row for row in assessment["paired_summary"]
                 if (row["condition"], row["policy"], row["method"]) == (condition, policy, CONTEXT)),
                key=lambda row: row["budget"],
            )
            budgets = [row["budget"] for row in rows]
            for method, field in ((BASELINE, "baseline_recall"), (CONTEXT, "method_recall")):
                ax.plot(budgets, [100 * row[field]["macro_mean"] for row in rows], marker="o", ms=4,
                        color=COLORS[method], label=METHODS[method])
            ax.set_xticks(budgets)
            ax.set_title(name, loc="left")
            ax.grid(axis="y", color="#e2e7ec", lw=0.7)
        axes[i, 0].set_ylabel(f"{unit}\nScenario macro recall (%)")
    axes[0, 0].legend(frameon=False)
    fig.supxlabel("Review budget")
    _save(plt, fig, folder / "budget-recall.svg")


def _visibility_figure(plt, primary, folder):
    scenarios = sorted(primary["all_archived"]["visibility"]["scenario_means"])
    detectors = list(CONDITIONS)[1:]
    values = [[100 * primary[detector]["visibility"]["scenario_means"][key] for key in scenarios]
              for detector in detectors]
    fig, ax = plt.subplots(figsize=(10, 3.3), layout="constrained")
    im = ax.imshow(values, vmin=0, vmax=100, cmap="Blues", aspect="auto")
    ax.set_xticks(range(len(scenarios)), scenarios, rotation=18, ha="right")
    ax.set_yticks(range(len(detectors)), [CONDITIONS[key] for key in detectors])
    ax.set_title("Documented reference visibility after detector withholding", loc="left", fontsize=14)
    for y, row in enumerate(values):
        for x, value in enumerate(row):
            channels = [channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
                        for channel in im.cmap(im.norm(value))[:3]]
            luminance = sum(weight * channel for weight, channel in zip((0.2126, 0.7152, 0.0722), channels))
            ax.text(x, y, f"{value:.1f}", va="center", ha="center", color="white" if luminance < 0.179 else "black")
    fig.colorbar(im, ax=ax, label="Visible documented units (%)", fraction=0.036)
    _save(plt, fig, folder / "reference-visibility.svg")


def _phase_figure(plt, phases, folder):
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch

    statuses = {
        "outside_window": ("Outside window", "#edf1f4"),
        "no_documented_in_window_support": ("No documented support", "#c2cbd2"),
        "anchor_only_support": ("Anchor-only support", "#b6a6ce"),
        "unavailable": ("Unavailable under mask", "#ce845a"),
        "visible_but_missed": ("Visible but missed", "#e3c66e"),
        "retrieved": ("Retrieved", "#468c80"),
    }
    selected = {(row["case_id"], row["phase"]): row["status"] for row in phases
                if (row["policy"], row["condition"], row["method"]) == (GROUP_POLICY, "aminer", CONTEXT)}
    cases = sorted({key for key, _ in selected})
    index = {key: i for i, key in enumerate(statuses)}
    values = [[index[selected.get((case, phase), "no_documented_in_window_support")] for phase in PHASES]
              for case in cases]
    fig, ax = plt.subplots(figsize=(10, 7), layout="constrained")
    ax.imshow(values, cmap=ListedColormap([color for _, color in statuses.values()]),
              vmin=-0.5, vmax=len(statuses) - 0.5, aspect="auto")
    ax.set_xticks(range(len(PHASES)), PHASES.values(), rotation=25, ha="right")
    ax.set_yticks(range(len(cases)), cases)
    ax.set_title("Phase support at 20 learned slots with AMiner withheld", loc="left", fontsize=14)
    ax.legend(handles=[Patch(color=color, label=label) for label, color in statuses.values()],
              loc="upper center", bbox_to_anchor=(0.5, -0.18), ncols=3, frameon=False)
    _save(plt, fig, folder / "phase-support.svg")


def _timeline_figure(plt, timeline, illustrative, folder):
    detector_colors = {"aminer": "#548e6f", "suricata": "#356898", "wazuh": "#9c4325"}
    fig, axes = plt.subplots(2, 1, figsize=(10, 6.5), layout="constrained", sharex=True, sharey=True)
    fig.suptitle(f"Source-linked evidence timeline for {illustrative} with AMiner withheld", fontsize=14, weight="bold")
    for ax, (method, label) in zip(axes, METHODS.items(), strict=True):
        for detector, color in detector_colors.items():
            rows = [row for row in timeline if (row["method"], row["detector"]) == (method, detector)]
            if rows:
                ax.scatter([row["seconds_from_anchor"] / 60 for row in rows], [row["rank"] for row in rows],
                           color=color, s=26, label=detector.title())
        ax.axvline(0, color="#697580", lw=0.8, ls="--")
        ax.set_title(label, loc="left")
        ax.set_ylabel("Evidence rank")
        ax.set_yticks([1, 5, 10, 15, 20])
        ax.grid(axis="y", color="#e2e7ec", lw=0.7)
        ax.legend(frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    axes[0].invert_yaxis()
    fig.supxlabel("Minutes relative to supplied anchor · Source locators are indexed by rank in illustrative-timeline.csv")
    _save(plt, fig, folder / "illustrative-timeline.svg")


def build_report(prediction_dir: Path, assessment_path: Path, e6_path: Path, timing_path: Path, output: Path):
    predictions = FrozenPredictions(prediction_dir)
    verification = predictions.verified()
    assessment = read_json(assessment_path)
    e6 = read_json(e6_path)
    timing = read_json(timing_path)
    verify_seal(assessment, "assessment_sha256")
    verify_seal(e6, "output_assessment_sha256")
    if (assessment["prediction_stable_sha256"] != predictions.manifest["stable_sha256"]
        or assessment["reference_sha256"] != predictions.plan["reference_sha256"]
        or timing["prediction_stable_sha256"] != predictions.manifest["stable_sha256"]
        or e6["assessment_sha256"] != assessment["assessment_sha256"]
        or timing["source_assessment_sha256"] != assessment["assessment_sha256"]
        or assessment["verification_cells"] != verification["cells"]):
        raise ValueError("Report inputs do not agree on the verified evaluation")
    primary = {row["condition"]: row for row in assessment["primary_at_20"]}
    if set(primary) != {*CONDITIONS, MASKED_SUMMARY}:
        raise ValueError("Primary report conditions are incomplete")
    cases = assessment["cells"]
    phases = list(_phase_rows(cases))
    illustrative, decline = _examples(cases)
    timeline = list(_timeline(predictions, illustrative, "aminer"))
    error = list(_timeline(predictions, decline["case_id"], decline["condition"]))
    output_counts = Counter()
    for cell in e6["cells"]:
        for key in ("returned", "relevant", "unrelated", "unknown"):
            output_counts[key] += cell[key]

    plt = _configure_plots()
    with stage_directory(output) as folder:
        _csv(folder / "primary-at-20.csv", list(_primary_rows(primary.values())))
        _csv(folder / "primary-scenarios.csv", list(_scenario_rows(primary.values(), ("lift", "change_in_lift", "visibility"))))
        _csv(folder / "case-inventory.csv", list(_case_inventory(predictions, assessment)))
        _csv(folder / "case-metrics.csv", list(_case_rows(cases)))
        _csv(folder / "phase-occurrences.csv", phases)
        _csv(folder / "controls.csv", list(_scenario_rows(assessment["control_summary"], ("context_minus_comparator_recall",))))
        _csv(folder / "policy-sensitivity.csv", list(_scenario_rows(assessment["paired_summary"], ("lift", "change_in_lift"))))
        _csv(folder / "output-bounds.csv", e6["cells"])
        _csv(folder / "timing.csv", [{key: value for key, value in row.items() if key not in {
            "warm_replay_s", "warm_replay_range_s"
        }} | {"warm_replay_min_s": row["warm_replay_range_s"][0], "warm_replay_max_s": row["warm_replay_range_s"][1]}
                                    for row in timing["rows"]])
        _csv(folder / "illustrative-timeline.csv", timeline)
        _csv(folder / "error-example-timeline.csv", error)
        _paired_figure(plt, primary, folder)
        _budget_figure(plt, assessment, folder)
        _visibility_figure(plt, primary, folder)
        _phase_figure(plt, phases, folder)
        _timeline_figure(plt, timeline, illustrative, folder)
        result = {
            "schema_version": SCHEMA_VERSION, "assessment_sha256": assessment["assessment_sha256"],
            "output_assessment_sha256": e6["output_assessment_sha256"],
            "prediction_stable_sha256": assessment["prediction_stable_sha256"],
            "timing_sha256": file_sha256(timing_path), "verified_cells": verification["cells"],
            "illustrative_case": {"case_id": illustrative, "condition": "aminer"},
            "error_example": decline, "output_slots": dict(output_counts),
            "unrelated_comparison_allowed": e6["unrelated_comparison_allowed"], "agreement": e6["agreement"],
            "files": {path.name: file_sha256(path) for path in sorted(folder.iterdir())},
        }
        write_json(folder / "manifest.json", result)
    return result
