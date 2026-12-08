#!/bin/bash
# PlayWM on CleanJepa Grid9: train six levels in parallel on one GPU, sweep two planner settings on dev tasks
# (task seed 1038, never 0), pick one setting for all levels by a pre-registered rule (select_config.py), then
# evaluate seed 0 (the published protocol) on all levels, then seeds 1 and 2.
# Rerunnable: finished training stages and valid result files are skipped, so a second job continues the first.
#   python3 /projects/bgcr/halchaer/ascent3/tools/gpu.py submit grid9_playwm.sh --minutes 55
#   TINY=1 DEV=cpu TAG=tiny bash grid9_playwm.sh        (CPU crash test of this exact script)
#SBATCH --job-name=cj-playwm-grid9
#SBATCH --account=bgcr-delta-gpu
#SBATCH --nodes=1
#SBATCH --gpus-per-node=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=40G
#SBATCH --output=/work/nvme/bgcr/halchaer/cleanjepa-playwm/logs/%x-%j.out
set -uo pipefail
REPO=${REPO:-/projects/bgcr/halchaer/cleanjepa-playwm}
OPS=${OPS:-/projects/bgcr/halchaer/cleanjepa-playwm-ops}
W=${W:-/work/nvme/bgcr/halchaer/cleanjepa-playwm}
PY=${PY:-$REPO/.venv/bin/python}
DEV=${DEV:-cuda}
TAG=${TAG:-main}
TINY=${TINY:-0}
MAXMIN=${MAXMIN:-600}  # only a runaway guard; training resumes across jobs, so time cuts are not fatal
FITMIN=${FITMIN:-0}  # 0: fixed step counts (the recipe defaults), whatever the card
DEV_SEED=1038
cd $REPO
export PYTHONPATH=$REPO OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
RUNS=$W/runs/$TAG; RES=$W/results/$TAG; LOG=$W/logs/$TAG
mkdir -p $RUNS $RES $LOG
date -u; hostname
git -C $REPO log --oneline -1; git -C $REPO status --short
if [ "$DEV" = cuda ]; then
  nvidia-smi --query-gpu=name,memory.total,driver_version,compute_mode --format=csv,noheader
  $PY -c "import torch; assert torch.cuda.is_available(); print(torch.__version__, torch.cuda.get_device_name())" \
    || { echo "NO CUDA"; exit 3; }
  # MPS lets the six processes share the GPU at once instead of time-slicing (and works in exclusive mode).
  export CUDA_MPS_PIPE_DIRECTORY=/tmp/mps_pipe_$$ CUDA_MPS_LOG_DIRECTORY=/tmp/mps_log_$$
  mkdir -p $CUDA_MPS_PIPE_DIRECTORY $CUDA_MPS_LOG_DIRECTORY
  if nvidia-cuda-mps-control -d; then
    trap 'echo quit | nvidia-cuda-mps-control' EXIT
    echo "MPS on"
  else
    echo "MPS unavailable; processes time-slice"
    unset CUDA_MPS_PIPE_DIRECTORY CUDA_MPS_LOG_DIRECTORY
  fi
fi

if [ "$TINY" = 1 ]; then
  TRAIN_EXTRA="--n-episodes 12 --val-episodes 2 --enc-steps 3 --phi-steps 3 --prop-steps 3 --wm-steps 3 --critic-steps 3 --log-every 3 --enc-batch 8 --phi-batch 16 --prop-batch 16 --wm-batch 8 --critic-batch 16"
  EVAL_EXTRA="--num-eval 2 --budget 2 --num-samples 4 --n-steps 2"
else
  TRAIN_EXTRA=""
  EVAL_EXTRA="--max-batch 16384"  # rollouts evaluated at once per eval: ~2.2 GB each (CPU-measured), plans unchanged
fi
LEVELS="l0 l1 l2 l3 l4 l5"
FAIL=0

# 1. Train the six levels side by side (each skips stages it already finished).
T0=$(date +%s)
declare -A TP
for lv in $LEVELS; do
  [ -s $RUNS/$lv/playwm.pt ] && continue
  $PY -u recipes/train_playwm.py --data $W/data/grid_$lv.h5 --save-dir $RUNS/$lv --device $DEV --seed 0 \
      --max-minutes $MAXMIN --fit-minutes $FITMIN $TRAIN_EXTRA >> $LOG/train_$lv.log 2>&1 &
  TP[$lv]=$!
done
for lv in "${!TP[@]}"; do
  wait ${TP[$lv]}; rc=$?
  echo "train $lv exit $rc"; [ $rc = 0 ] || FAIL=1
done
echo "training took $(( $(date +%s) - T0 )) s"
grep -h "probe\|stopping\|ms/step\|val_\|copy_err\|wrote" $LOG/train_*.log | tail -80
[ $FAIL = 0 ] || { echo "TRAINING FAILED: see $LOG"; exit 4; }

# 2. Evaluations. A valid result file is skipped, so a rerun picks up where a cut job stopped.
valid() { [ -s "$1" ] && $PY -c "import json,sys; json.load(open(sys.argv[1]))['metrics']['success_rate']" "$1" 2>/dev/null; }
evalrun() {  # name level seed extra...
  local name=$1 lv=$2 seed=$3; shift 3
  valid $RES/${name}_$lv.json && return 0
  $PY -u recipes/eval_plan.py --env grid9-$lv --ckpt $RUNS/$lv/playwm.pt --planner playwm --device $DEV \
      --seed $seed $EVAL_EXTRA "$@" --out $RES/${name}_$lv.json > $LOG/eval_${name}_$lv.log 2>&1
}
evalset() {  # name seed extra...: six levels at once; failures counted
  local name=$1 seed=$2; shift 2
  local pids=() t=$(date +%s)
  for lv in $LEVELS; do evalrun $name $lv $seed "$@" & pids+=($!); done
  for p in "${pids[@]}"; do wait $p || { echo "an eval of $name failed"; FAIL=1; }; done
  echo "$name took $(( $(date +%s) - t )) s"
}
CONFIGS="s05final s05min"
args_of() { case $1 in
  s05final) echo "--playwm-sigma 0.5 --playwm-score final";;
  s05min) echo "--playwm-sigma 0.5 --playwm-score min";; esac; }

for c in $CONFIGS; do evalset dev_$c $DEV_SEED $(args_of $c); done
[ $FAIL = 0 ] || { echo "DEV SWEEP FAILED"; exit 5; }
BEST=$($PY $OPS/select_config.py $RES $CONFIGS) || { echo "SELECTION FAILED"; exit 5; }
echo "chosen: $BEST ($(args_of $BEST))"; echo "$BEST" > $RES/chosen.txt

# 3. Final: seed 0 (the published protocol) first, then seeds 1 and 2.
for seed in 0 1 2; do evalset final_s$seed $seed $(args_of $BEST); done
for f in $RES/final_s*_l*.json; do
  $PY -c "import json,sys; m=json.load(open(sys.argv[1]))['metrics']; print(sys.argv[1].split('/')[-1], round(100*m['success_rate']), round(100*m['random/success_rate']), round(m['plan_ms']))" $f
done
date -u
[ $FAIL = 0 ] || { echo "SOME EVALS FAILED"; exit 6; }
echo "ALL DONE"
