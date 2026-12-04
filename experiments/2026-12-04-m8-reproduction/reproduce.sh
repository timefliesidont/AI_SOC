#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 2 ]]; then
    echo "Usage: bash reproduce.sh RAW_INPUT_DIRECTORY NEW_OUTPUT_DIRECTORY" >&2
    exit 2
fi

repo=$(cd -- "$(dirname -- "$0")/../.." && pwd)
archive=$(cd -- "$1" && pwd)
mkdir -- "$2"
run=$(cd -- "$2" && pwd)
revision=$(git -C "$repo" rev-parse 3418b0d)
root=$(mktemp -d "${TMPDIR:-/tmp}/ai-soc-m8.XXXXXX")
printf '%s\n' "$root" > "$run/clean-root.txt"
printf '%s\n' "$revision" > "$run/source-revision.txt"
git -C "$repo" archive "$revision" | LC_ALL=C tar -xf - -C "$root"
ln -s "$repo/data" "$root/data"
ln -s "$repo/artifacts" "$root/artifacts"
cd "$root"

export MPLCONFIGDIR="$root/.matplotlib"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
export AI_SOC_AIT_INPUT_DIR="$archive" AI_SOC_AIT_SNAPSHOT_DIR="$root/data/snapshots/ait-ads-v1"
uvenv=${UV_BIN:-uv}
"$uvenv" sync --locked --offline --group train --group report --python "${AI_SOC_PYTHON:-3.12}"
python="$root/.venv/bin/python"
models=artifacts/research/m5-verified
m7=artifacts/research/m7

"$python" -m ai_soc data verify --input-dir "$archive" --manifest configs/ait_ads_v1.json > "$run/inputs.json"
"$python" experiments/2026-12-04-m5-portable-ranker/verify_inputs.py > "$run/frozen-inputs.json"
"$python" -m pytest -q > "$run/tests.txt"
"$python" experiments/2026-12-04-m6-comparison/verify.py --snapshot-dir "$AI_SOC_AIT_SNAPSHOT_DIR" \
    --archive "$archive/ait_ads.zip" --models-dir "$models" --run-dir "$run/defense" > "$run/defense.json"
"$python" -m ai_soc evaluate plan --models-dir "$models" --output "$run/plan.json" > "$run/plan-command.json"
cmp "$run/plan.json" "$m7/plan.json"
"$python" -m ai_soc evaluate predict --plan "$run/plan.json" --models-dir "$models" \
    --run-dir "$run/predictions" > "$run/predict-command.json"
"$python" -m ai_soc evaluate verify-predictions --run-dir "$run/predictions" \
    --compare "$m7/locked" > "$run/verify-command.json"
"$python" -m ai_soc evaluate score --run-dir "$run/predictions" \
    --output "$run/assessment.json" > "$run/assessment-command.json"
cmp "$run/assessment.json" "$m7/assessment.json"
"$python" -m ai_soc evaluate score-output --assessment "$run/assessment.json" --packet-root "$m7/e6" \
    --initial-dir "$m7/e6/review" --initial "$m7/e6-initial-import/judgments.json" \
    --repeat-dir "$m7/e6-repeat" --repeat "$m7/e6-repeat-import/judgments.json" \
    --output "$run/output-assessment.json" > "$run/e6-command.json"
cmp "$run/output-assessment.json" "$m7/output-assessment.json"
printf '%s\n' 'All clean reproduction comparisons passed.' > "$run/complete.txt"
