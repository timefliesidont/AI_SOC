# M5 portable CPU ranker

2026-12-04 · Step 8 ranker engineering verification from M3 commit `b13d435`. M5 uses the frozen AIT-ADS v1 case catalog, ready report and fit inventory. The [input verifier](verify_inputs.py) checks these against the committed [M3 fingerprints](../2026-12-04-m3-pre-fit/completion-summary.json) and [M1 snapshot manifest](../2026-12-04-m1-ait-snapshot/snapshot-manifest.json). It authenticates both reference files and the adjudication imports by digest.

## Local and portable inputs

`folds prepare` resolves the selected fit scenarios' admitted units through the full-source replay. It computes the approved feature order from each unit representative, then joins the admitted binary targets and computes the partition's weights. It resolves exactly the distinct class support recorded by M3. The portable subdirectory holds only `fit.csv` and `bundle.json`. The latter binds the CSV digest, row and class counts, feature and review policies, opaque split and group tokens, snapshot ID, seed and fit settings. Keep the rest of the preparation directory local. Treat the opaque tokens as identifiers under the artifact handoff, with no claim of anonymization.

The portable `fit` command reads the two files in that bundle. scikit-learn fits one weighted L2 logistic regression for the requested `C` and records convergence, the fit-only log-time transform and fixed-fixture scores. The numeric scorer uses a signed positive-class score. `model import` verifies expected fold and bundle provenance, the positive-class label convention, finite values, the transform and feature order, and scores and ordering on the seven fixed fixture rows. Exact tied scores use ascending unit ID. The import check also runs with the Python standard library alone.

`model validate` checks the binding for the assigned inner scenario, ranks the full-source candidate universe locally and queries the frozen reference for those case IDs only. `model select` uses the complete inner scenarios for each eligible `C`, then uses the selection for the outer refit. The grouped signature control stays local alongside its outer-refit bundle and uses the same draws and weights. Neither outer recall nor E6 output judgments are assessed at M5.

## Reproduce

Run from the repository root with a verified M1 snapshot and completed M3 directories. Use an unused destination for each operation. The commands here assume the project lock and CPython 3.12. On this machine, uv 0.13.12 was available from the M0 bootstrap, and the already-cached dependencies ran with `--offline`.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
export AI_SOC_AIT_INPUT_DIR=/private/tmp/ai-soc-feasibility.JIGvTJ
export AI_SOC_AIT_SNAPSHOT_DIR=data/snapshots/ait-ads-v1
uv run --locked python experiments/2026-12-04-m5-portable-ranker/verify_inputs.py
uv run --locked --group train pytest -q
uv run --locked --group train python -m ai_soc model train --fold all \
  --run-dir artifacts/research/m5-reproduction
uv run --locked --group train python experiments/2026-12-04-m5-portable-ranker/verify_run.py \
  artifacts/research/m5-reproduction
```

The local run stores each variant under `<run-dir>/<outer-fold>/<review-policy>/<model>`. Each validation partition has one `bundle`, separate candidate directories named `c-0.1`, `c-1`, and `c-10`, and per-candidate `inner-validation.local.json` files. `selection.json` retains unrounded inner macro recalls. `refit` contains the outer-development bundle and selected fit. `registered` contains the approved binding, scorer and import parity record for replay. The pipeline leaves failed staging directories beside their intended destinations for diagnosis. Use a fresh run location to preserve all recorded artifacts.

To reproduce the isolated real partition used for the process memory measurements:

```sh
pilot=artifacts/research/m5-isolated-reproduction
uv run --locked python -m ai_soc folds prepare --fold holdout-fox --partition harrison \
  --policy second-signature-v1 --model logistic_context --run-dir "$pilot/prepared"
uv run --locked --group train python -m ai_soc fit --bundle "$pilot/prepared/bundle" \
  --c 1 --run-dir "$pilot/fit"
uv run --locked python -m ai_soc model import --bundle "$pilot/prepared/bundle" \
  --artifact "$pilot/fit/scorer.json" --run-dir "$pilot/import"
uv run --locked python -m ai_soc model validate --fold holdout-fox --partition harrison \
  --bundle "$pilot/prepared/bundle" --artifact "$pilot/fit/scorer.json" --run-dir "$pilot/validate"
```

The isolated command outputs reproduced the batch's portable CSV, bundle manifest and scorer JSON byte-for-byte. The inner validation counts, recalls and artifact identities matched after omitting elapsed time and RSS. Timers use monotonic wall time. RSS is the lifetime peak of each process.

| Isolated real stage | Wall time | Peak process RSS |
|---|---:|---:|
| Bundle preparation for one grouped inner partition | 15.89 s | 29.44 MiB |
| Portable fit including input and parity checks | 0.043 s | 105.22 MiB |
| Local validation of that candidate on two cases | 10.13 s | 26.72 MiB |

Preparation and validation figures describe the recorded processes and may include uncontrolled filesystem cache effects and concurrent local verification load. The preparation and validation timers exclude opening and verifying the observation snapshot on command startup. The fit timer starts after loading the numerical libraries. The lock provided scikit-learn 1.8.0 and NumPy 2.5.5. Runs used the Apple M1 with 8 GB unified memory, CPython 3.12.4 and macOS ARM64. The fitter used one thread and incurred no cloud or API cost. Native Linux fitting was outside this run.

## Observed results

The frozen inputs matched M1 and M3, and the 128 readiness checks carried their verified pass status into M5. The numeric tests ran first on synthetic examples. On real inputs, all eight outer folds completed their 21 inner fits per variant and their selected outer refit. The audit revalidated each numeric artifact and its binding, recomputed the inner candidate selections, and compared the portable score against NumPy float64 linear algebra on every row in the 24 refit bundles.

| Review policy and ranker | Bundles | Converged fits | Inner validations | Outer refit rows | Folds choosing C = 0.1 / 1 / 10 |
|---|---:|---:|---:|---:|---:|
| Grouped context | 64 | 176 | 168 | 1,416–1,431 | 4 / 2 / 2 |
| Grouped ablation | 64 | 176 | 168 | 1,416–1,431 | 7 / 0 / 1 |
| Record context | 64 | 176 | 168 | 1,426–1,441 | 1 / 5 / 2 |

The greatest absolute fixture score difference over all 528 fits was `2.66e-15`. The NumPy comparison on the actual refit rows differed by at most `3.55e-15`. The largest optimizer iteration count was 77 against the configured limit of 1,000. These checks establish numeric parity and training isolation. They do not establish retrieval effectiveness or robustness on any test scenario. Pre-fit negative sampling and the existing M3 reviewer limitations still apply. [M3 methods](../2026-12-04-m3-pre-fit/README.md) · [Aggregate verification](summary.json)

The final run took 327.32 s end to end with peak process RSS of 150.12 MiB. Summed in-process stage times were 55.05 s for preparation, 4.65 s for fitting and 261.24 s for local validation. All 58 tests passed in 79.92 s. A second full execution matched the bytes of each bundle, scorer, selection and signature table. The 504 inner validation records matched after discarding timers and RSS. To check a repeat, pass its run directory to `verify_run.py --compare` in addition to the main run directory.
