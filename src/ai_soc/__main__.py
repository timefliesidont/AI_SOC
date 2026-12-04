"""Command entry point for the local research prototype."""

import argparse
import csv
import json
import sqlite3
import sys
from importlib.metadata import version
from pathlib import Path
from zipfile import BadZipFile

from ai_soc.artifacts import save_comparison, write_json
from ai_soc.ait_import import CorpusSpec, build_snapshot, verify_inputs
from ai_soc.contracts import snapshot_id
from ai_soc.evidence import DETECTORS, EvidenceRepository
from ai_soc.model_registry import registered_scorer
from ai_soc.ranking import BASELINES, CONTEXT, FEATURE_SCHEMAS, LEARNED_VARIANTS
from ai_soc.replay import ALL_ARCHIVED, WITHHOLD_DETECTOR, ReplayError, ReplayRequest, load_cases, replay_result, run_comparison
from ai_soc.research.folds import audit_duplicates
from ai_soc.research.fit import fit_bundle
from ai_soc.research.assessment import score_predictions
from ai_soc.research.output_review import output_bounds, prepare_output_review
from ai_soc.research.predictions import plan_predictions, predict, verify_predictions
from ai_soc.research.references import load_protocol, prepare_cases
from ai_soc.research.review import (
    INTERVAL_WAIVER_STAGES, import_review, prepare_base_review, prepare_repeat_review, prepare_reserve_review,
)
from ai_soc.research.support import check_readiness
from ai_soc.research.training import TrainingWorkspace, register_scorer, select_c, train_fold
from ai_soc.scorers import C_GRID


def _research_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", type=Path, default=Path("configs/evaluation_v1.json"))
    parser.add_argument("--snapshot-dir", type=Path, default=Path("data/snapshots/ait-ads-v1"))


def _training_inputs(parser: argparse.ArgumentParser) -> None:
    _research_arguments(parser)
    parser.add_argument("--draft-dir", type=Path, default=Path("artifacts/research/m3-pre-fit"))
    parser.add_argument("--readiness-dir", type=Path, default=Path("artifacts/research/m3-final-readiness"))
    parser.add_argument("--fold", required=True)
    parser.add_argument("--run-dir", type=Path, required=True)


def _training_variant(parser: argparse.ArgumentParser, required: bool = True) -> None:
    parser.add_argument("--policy", choices=sorted({policy for policy, _ in LEARNED_VARIANTS}), required=required)
    parser.add_argument("--model", choices=tuple(FEATURE_SCHEMAS), required=required)


def _training_command(options: argparse.Namespace) -> dict:
    if options.command == "fit":
        c = next((approved for approved in C_GRID if approved == options.c), options.c)
        return fit_bundle(options.bundle, c, options.run_dir)
    if options.command == "model" and options.action == "import":
        return register_scorer(options.bundle, options.artifact, options.run_dir)
    protocol = load_protocol(options.config)
    if options.command == "model" and options.action == "select":
        results = [json.loads(path.read_bytes()) for path in options.inner_result]
        selection = select_c(protocol, options.fold, options.policy, options.model, results)
        write_json(options.run_dir / "selection.json", selection)
        return selection
    workspace = TrainingWorkspace.open(options.snapshot_dir, protocol, options.draft_dir, options.readiness_dir)
    if options.command == "folds":
        return workspace.prepare(options.fold, options.partition, options.policy, options.model, options.run_dir)
    if options.action == "validate":
        result = workspace.validate(options.fold, options.partition, options.bundle, options.artifact)
        write_json(options.run_dir / "inner-validation.local.json", result)
        return result
    if bool(options.policy) != bool(options.model):
        raise ValueError("Choose both a review policy and a model, or omit both to use all approved variants")
    variants = [(options.policy, options.model)] if options.policy else LEARNED_VARIANTS
    folds = [f"holdout-{scenario}" for scenario in protocol["scenarios"]] if options.fold == "all" else [options.fold]
    results = []
    for fold_id in folds:
        for policy, model in variants:
            results.append(train_fold(workspace, fold_id, policy, model, options.run_dir / fold_id / policy / model))
    result = {"schema_version": 1, "status": "success", "folds": results}
    write_json(options.run_dir / "summary.json", result)
    return result


def _offline_command(options: argparse.Namespace) -> tuple[dict, int]:
    protocol = load_protocol(options.config)
    if options.command == "cases":
        if options.action == "audit-duplicates":
            return audit_duplicates(options.input_dir, options.snapshot_dir, protocol, options.run_dir), 0
        rejected = json.loads(options.anchor_rejections.read_bytes()) if options.anchor_rejections else None
        return prepare_cases(options.snapshot_dir, protocol, options.run_dir, rejected), 0
    if options.command == "folds":
        result = check_readiness(options.snapshot_dir, options.draft_dir, protocol, options.run_dir / "readiness.json",
                                 options.duplicate_dir, options.initial, options.reserve)
        return result, 0 if result["status"] == "ready" else 1
    if options.action == "import":
        return import_review(options.snapshot_dir, options.packet_dir, options.submission, protocol,
                             options.run_dir / "judgments.json", options.initial_judgments,
                             interval_waiver=options.interval_waiver), 0
    if options.stage == "pre-fit" and options.draft_dir:
        return prepare_base_review(options.snapshot_dir, options.draft_dir, protocol, options.run_dir), 0
    if options.stage in {"pre-fit-repeat", "pre-fit-reserve-repeat", "output-only-repeat"} and options.packet_dir:
        return prepare_repeat_review(options.packet_dir, protocol, options.run_dir), 0
    if options.stage == "pre-fit-reserve" and options.draft_dir and options.packet_dir and options.base_check:
        return prepare_reserve_review(options.snapshot_dir, options.draft_dir, protocol, options.run_dir,
                                      options.packet_dir, options.base_check), 0
    if options.stage == "output-only" and options.draft_dir and options.predictions and options.assessment:
        return prepare_output_review(options.snapshot_dir, options.draft_dir, protocol, options.predictions,
                                     options.assessment, options.prior_review or [], options.run_dir), 0
    raise ValueError("Missing draft, first packet set or readiness report required by this review stage")


def _run_replay(options: argparse.Namespace) -> int:
    cases = load_cases(options.config)
    if options.case not in cases:
        raise ReplayError("unknown_case", f"Unknown case: {options.case!r}")
    case = cases[options.case]
    repository = None
    snapshot_error = None
    try:
        repository = EvidenceRepository(options.snapshot_dir)
    except (OSError, ValueError, sqlite3.Error) as error:
        snapshot_error = ReplayError("snapshot_unavailable", str(error))
    method = CONTEXT if options.command == "compare" else options.method
    scorer = None
    scorer_error = None
    if snapshot_error is None and method in FEATURE_SCHEMAS:
        try:
            scorer = registered_scorer(options.models_dir, case, method, options.scorer)
        except ReplayError as error:
            scorer_error = error
    if options.command == "compare":
        result = run_comparison(repository, case, options.withhold, scorer,
                                snapshot_error=snapshot_error, scorer_error=scorer_error)
        save_comparison(options.run_dir, result)
    else:
        request = ReplayRequest(case, method, options.condition, options.detector)
        result = replay_result(repository, request, scorer, snapshot_error or scorer_error)
        write_json(options.run_dir / f"{result['run_id']}.json", result)
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0 if result["status"] == "success" else 1


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m ai_soc",
        description="Local AIT-ADS evidence replay research prototype.",
    )
    parser.add_argument(
        "--version", action="version", version=f"ai-soc {version('ai-soc')}"
    )
    commands = parser.add_subparsers(dest="command")
    browser = commands.add_parser("serve", help="Open the loopback investigation browser")
    browser.add_argument("--bind", default="127.0.0.1")
    browser.add_argument("--port", type=int, default=5000)
    browser.add_argument("--config", type=Path, default=Path("configs/baseline_smoke_v1.json"))
    browser.add_argument("--snapshot-dir", type=Path, default=Path("data/snapshots/ait-ads-v1"))
    browser.add_argument("--run-dir", type=Path, default=Path("artifacts/replays"))
    browser.add_argument("--models-dir", type=Path)
    data = commands.add_parser("data", help="Verify and import pinned AIT inputs")
    data_commands = data.add_subparsers(dest="action", required=True)
    for action in ("verify", "build"):
        action_parser = data_commands.add_parser(action)
        action_parser.add_argument("--input-dir", type=Path, required=True)
        action_parser.add_argument("--manifest", type=Path, required=True)
        if action == "build":
            action_parser.add_argument("--snapshot-dir", type=Path, required=True)
    replay = commands.add_parser("replay", help="Replay a registered evidence case")
    compare = commands.add_parser("compare", help="Run both ranking methods with and without one detector")
    compare.add_argument("--withhold", choices=sorted(DETECTORS), required=True)
    replay.add_argument("--method", choices=(*BASELINES, *FEATURE_SCHEMAS), required=True)
    replay.add_argument("--condition", choices=(ALL_ARCHIVED, WITHHOLD_DETECTOR), required=True)
    replay.add_argument("--detector", choices=sorted(DETECTORS))
    for command in (replay, compare):
        command.add_argument("--case", required=True)
        command.add_argument("--scorer", help="Require this registered numeric artifact ID")
        command.add_argument("--models-dir", type=Path)
        command.add_argument("--config", type=Path, default=Path("configs/baseline_smoke_v1.json"))
        command.add_argument("--snapshot-dir", type=Path, default=Path("data/snapshots/ait-ads-v1"))
        command.add_argument("--run-dir", type=Path, default=Path("artifacts/replays"))
    cases = commands.add_parser("cases", help="Prepare offline research cases")
    cases_commands = cases.add_subparsers(dest="action", required=True)
    prepare = cases_commands.add_parser("prepare", help="Derive provisional presets and references")
    _research_arguments(prepare)
    prepare.add_argument("--run-dir", type=Path, required=True)
    prepare.add_argument("--anchor-rejections", type=Path)
    duplicate = cases_commands.add_parser("audit-duplicates", help="Index exact cross-scenario raw copies")
    _research_arguments(duplicate)
    duplicate.add_argument("--input-dir", type=Path, required=True)
    duplicate.add_argument("--run-dir", type=Path, required=True)
    review = commands.add_parser("review", help="Prepare and import offline adjudication")
    review_commands = review.add_subparsers(dest="action", required=True)
    packets = review_commands.add_parser("prepare", help="Prepare blinded review packets")
    _research_arguments(packets)
    packets.add_argument("--stage", required=True, choices=("pre-fit", "pre-fit-repeat", "pre-fit-reserve", "pre-fit-reserve-repeat",
                                                           "output-only", "output-only-repeat"))
    packets.add_argument("--draft-dir", type=Path)
    packets.add_argument("--packet-dir", type=Path)
    packets.add_argument("--base-check", type=Path)
    packets.add_argument("--predictions", type=Path)
    packets.add_argument("--assessment", type=Path)
    packets.add_argument("--prior-review", type=Path, action="append", nargs=4,
                         metavar=("PACKETS", "JUDGMENTS", "REPEAT_PACKETS", "REPEAT_JUDGMENTS"))
    packets.add_argument("--run-dir", type=Path, required=True)
    imported = review_commands.add_parser("import", help="Validate an adjudication file against its packet set")
    _research_arguments(imported)
    imported.add_argument("--packet-dir", type=Path, required=True)
    imported.add_argument("--submission", type=Path, required=True)
    imported.add_argument("--initial-judgments", type=Path)
    imported.add_argument("--interval-waiver", choices=tuple(INTERVAL_WAIVER_STAGES),
                          help="Record the approved timing deviation for this repeat stage")
    imported.add_argument("--run-dir", type=Path, required=True)
    folds = commands.add_parser("folds", help="Check scenario partitions and supervised fit readiness")
    folds_commands = folds.add_subparsers(dest="action", required=True)
    readiness = folds_commands.add_parser("check", help="Write fit coverage and blocker report")
    _research_arguments(readiness)
    readiness.add_argument("--draft-dir", type=Path, required=True)
    readiness.add_argument("--duplicate-dir", type=Path)
    readiness.add_argument("--initial", type=Path, nargs=4, metavar=("PACKETS", "JUDGMENTS", "REPEAT_PACKETS", "REPEAT_JUDGMENTS"))
    readiness.add_argument("--reserve", type=Path, nargs=4, metavar=("PACKETS", "JUDGMENTS", "REPEAT_PACKETS", "REPEAT_JUDGMENTS"))
    readiness.add_argument("--run-dir", type=Path, required=True)
    bundle = folds_commands.add_parser("prepare", help="Export one isolated numeric training partition")
    _training_inputs(bundle)
    _training_variant(bundle)
    bundle.add_argument("--partition", required=True, help="Inner validation scenario name or refit")
    fit = commands.add_parser("fit", help="Fit one portable numeric scorer")
    fit.add_argument("--bundle", type=Path, required=True)
    fit.add_argument("--c", type=float, required=True)
    fit.add_argument("--run-dir", type=Path, required=True)
    model = commands.add_parser("model", help="Import numeric scorers or run local nested selection")
    model_commands = model.add_subparsers(dest="action", required=True)
    imported_model = model_commands.add_parser("import", help="Check and register scorer provenance and parity")
    inner = model_commands.add_parser("validate", help="Score a candidate only on its matching inner scenario")
    for command in (inner, imported_model):
        command.add_argument("--bundle", type=Path, required=True)
        command.add_argument("--artifact", type=Path, required=True)
    imported_model.add_argument("--run-dir", type=Path, required=True)
    _training_inputs(inner)
    inner.add_argument("--partition", required=True)
    selection = model_commands.add_parser("select", help="Select C using only the supplied inner results")
    selection.add_argument("--config", type=Path, default=Path("configs/evaluation_v1.json"))
    selection.add_argument("--fold", required=True)
    selection.add_argument("--run-dir", type=Path, required=True)
    selection.add_argument("--inner-result", type=Path, nargs="+", required=True)
    _training_variant(selection)
    train = model_commands.add_parser("train", help="Run preparation, fit, inner selection and import locally")
    _training_inputs(train)
    _training_variant(train, required=False)

    evaluation = commands.add_parser("evaluate", help="Run the locked offline evaluation")
    actions = evaluation.add_subparsers(dest="action", required=True)
    plan = actions.add_parser("plan", help="Bind the case catalog and fitted models to the E1–E5 matrix")
    plan.add_argument("--config", type=Path, default=Path("configs/evaluation_v1.json"))
    plan.add_argument("--draft-dir", type=Path, default=Path("artifacts/research/m3-pre-fit"))
    plan.add_argument("--models-dir", type=Path, required=True)
    plan.add_argument("--output", type=Path, required=True)
    prediction = actions.add_parser("predict", help="Publish the observation-only prediction matrix")
    prediction.add_argument("--plan", type=Path, required=True)
    prediction.add_argument("--models-dir", type=Path, required=True)
    verification = actions.add_parser("verify-predictions", help="Check replay integrity before opening the references")
    verification.add_argument("--compare", type=Path)
    assessment = actions.add_parser("score", help="Score the verified predictions with the frozen held-out reference")
    assessment.add_argument("--config", type=Path, default=Path("configs/evaluation_v1.json"))
    assessment.add_argument("--draft-dir", type=Path, default=Path("artifacts/research/m3-pre-fit"))
    assessment.add_argument("--output", type=Path, required=True)
    e6 = actions.add_parser("score-output", help="Compute E6 bounds from completed initial and repeat reviews")
    e6.add_argument("--config", type=Path, default=Path("configs/evaluation_v1.json"))
    e6.add_argument("--assessment", type=Path, required=True)
    e6.add_argument("--packet-root", type=Path, required=True)
    e6.add_argument("--initial-dir", type=Path, required=True)
    e6.add_argument("--initial", type=Path, required=True)
    e6.add_argument("--repeat-dir", type=Path, required=True)
    e6.add_argument("--repeat", type=Path, required=True)
    e6.add_argument("--output", type=Path, required=True)
    for task in (prediction, verification, assessment):
        task.add_argument("--snapshot-dir", type=Path, default=Path("data/snapshots/ait-ads-v1"))
        task.add_argument("--run-dir", type=Path, required=True)

    report = commands.add_parser("report", help="Prepare academic evidence from a verified evaluation")
    reports = report.add_subparsers(dest="action", required=True)
    build = reports.add_parser("build", help="Build source-linked tables and figures")
    for argument in ("predictions", "assessment", "output-assessment", "timing", "output"):
        build.add_argument(f"--{argument}", type=Path, required=True)

    options = parser.parse_args()
    if options.command is None:
        parser.print_help()
        return 0
    try:
        if options.command == "serve":
            from ai_soc.web.app import serve

            serve(options.snapshot_dir, options.config, options.run_dir, options.bind, options.port, options.models_dir)
            return 0
        if options.command in ("replay", "compare"):
            return _run_replay(options)
        if options.command in ("fit", "model") or (options.command == "folds" and options.action == "prepare"):
            print(json.dumps(_training_command(options), sort_keys=True, indent=2))
            return 0
        if options.command == "report":
            from ai_soc.research.report import build_report

            result = build_report(options.predictions, options.assessment, options.output_assessment,
                                  options.timing, options.output)
            print(json.dumps(result, sort_keys=True, indent=2))
            return 0
        if options.command == "evaluate":
            if options.action == "plan":
                result = plan_predictions(options.draft_dir, load_protocol(options.config), options.models_dir,
                                          options.output)
            elif options.action == "predict":
                result = predict(options.plan, options.snapshot_dir, options.models_dir, options.run_dir)
            elif options.action == "verify-predictions":
                result = verify_predictions(options.run_dir, options.snapshot_dir, options.compare)
            elif options.action == "score":
                assessment_result = score_predictions(options.run_dir, options.snapshot_dir, options.draft_dir,
                                                      load_protocol(options.config), options.output)
                result = {key: assessment_result[key] for key in ("assessment_sha256", "verification_cells")}
            else:
                output_result = output_bounds(options.packet_root, options.initial_dir, options.initial,
                                              options.repeat_dir, options.repeat, options.assessment,
                                              load_protocol(options.config), options.output)
                result = {key: output_result[key] for key in ("output_assessment_sha256", "distinct_unrelated_case_units",
                                                               "scenarios_with_unrelated", "unrelated_comparison_allowed")}
            print(json.dumps(result, sort_keys=True, indent=2))
            return 0
        if options.command != "data":
            result, status = _offline_command(options)
            print(json.dumps(result, sort_keys=True, indent=2))
            return status
        spec = CorpusSpec.from_path(options.manifest)
        if options.action == "verify":
            phases = verify_inputs(options.input_dir, spec)
            result = spec.identity | {
                "snapshot_id": snapshot_id(**spec.identity),
                "scenario_count": len(spec.scenarios),
                "phase_window_count": len(phases),
            }
        else:
            result = build_snapshot(options.input_dir, spec, options.snapshot_dir)
    except KeyboardInterrupt as error:
        print(f"{options.command.capitalize()} operation interrupted", file=sys.stderr)
        for note in getattr(error, "__notes__", ()):
            print(note, file=sys.stderr)
        return 130
    except (OSError, ValueError, LookupError, csv.Error, BadZipFile, sqlite3.Error) as error:
        code = f" [{error.code}]" if isinstance(error, ReplayError) else ""
        print(f"{options.command.capitalize()} operation failed{code}: {error}", file=sys.stderr)
        for note in getattr(error, "__notes__", ()):
            print(note, file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
