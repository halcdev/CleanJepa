#!/bin/bash
# PlayWM on Grid9: per-level choice of training length (model A or B) and planner setting on dev tasks
# (PREREGISTRATION_select.md), then the chosen combination per level on task seeds 0-4.
# Reuses every evaluation already computed (copied in from results/main and results/v2); runs only what is missing.
#   TINY=1 DEV=cpu TAG=tiny bash grid9_select.sh     (CPU test: real models, tiny evaluations)
set -uo pipefail
REPO=${REPO:-/projects/bgcr/halchaer/cleanjepa-playwm}
OPS=${OPS:-/projects/bgcr/halchaer/cleanjepa-playwm-ops}
W=${W:-/work/nvme/bgcr/halchaer/ascent3/cj-playwm}
PY=${PY:-$REPO/.venv/bin/python}
DEV=${DEV:-cuda}
TAG=${TAG:-sel}
TINY=${TINY:-0}
cd $REPO
export PYTHONPATH=$REPO OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
MODELS=$W/runs/sel; RES=$W/results/$TAG; LOG=$W/logs/$TAG
mkdir -p $RES $LOG
date -u; hostname
if [ "$DEV" = cuda ]; then
  nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
  $PY -c "import torch; assert torch.cuda.is_available()" || { echo "NO CUDA"; exit 3; }
fi
LEVELS="l0 l1 l2 l3 l4 l5"
for r in A B; do for lv in $LEVELS; do [ -s $MODELS/$r/$lv/playwm.pt ] || { echo "missing model $r $lv"; exit 4; }; done; done
if [ "$TINY" = 1 ]; then EVAL_EXTRA="--num-eval 2 --budget 2 --num-samples 4 --n-steps 2"; else EVAL_EXTRA="--max-batch 16384"; fi

# 0. Reuse what was already computed (same models, same tasks, same settings), unless in a tiny test.
if [ "$TINY" != 1 ]; then
  for lv in $LEVELS; do
    for c in s05final s05min; do
      cp -n $W/results/main/dev_${c}_$lv.json $RES/dev_A_${c}_d1038_$lv.json
      for ds in 1038 1039; do cp -n $W/results/v2/dev_${c}_d${ds}_$lv.json $RES/dev_B_${c}_d${ds}_$lv.json; done
    done
    for s in 0 1 2; do cp -n $W/results/main/final_s${s}_$lv.json $RES/final_A_s05final_s${s}_$lv.json; done
    bset=s05final; [ $lv = l2 ] && bset=s05min   # model B's own per-level choice in results/v2
    for s in 0 1 2 3 4; do cp -n $W/results/v2/final_s${s}_$lv.json $RES/final_B_${bset}_s${s}_$lv.json; done
  done
fi

valid() { [ -s "$1" ] && $PY -c "import json,sys; json.load(open(sys.argv[1]))['metrics']['success_rate']" "$1" 2>/dev/null; }
args_of() { case $1 in s05final) echo "--playwm-sigma 0.5 --playwm-score final";; s05min) echo "--playwm-sigma 0.5 --playwm-score min";; esac; }
FAIL=0
evalrun() {  # out-name run setting level seed
  local name=$1 r=$2 c=$3 lv=$4 seed=$5
  valid $RES/${name}_$lv.json && return 0
  $PY -u recipes/eval_plan.py --env grid9-$lv --ckpt $MODELS/$r/$lv/playwm.pt --planner playwm --device $DEV \
      --seed $seed $EVAL_EXTRA $(args_of $c) --out $RES/${name}_$lv.json > $LOG/eval_${name}_$lv.log 2>&1
}

# 1. Missing dev results (model A on dev seed 1039; everything in the tiny test).
t=$(date +%s)
for r in A B; do for c in s05final s05min; do for ds in 1038 1039; do
  pids=(); for lv in $LEVELS; do evalrun dev_${r}_${c}_d$ds $r $c $lv $ds & pids+=($!); done
  for p in "${pids[@]}"; do wait $p || { echo "an eval of dev_${r}_${c}_d$ds failed"; FAIL=1; }; done
done; done; done
echo "dev took $(( $(date +%s) - t )) s"
[ $FAIL = 0 ] || { echo "DEV FAILED"; exit 5; }

# 2. The pre-registered choice.
$PY $OPS/select_combo.py $RES > $RES/chosen_combo.txt || { echo "SELECTION FAILED"; exit 5; }
cat $RES/chosen_combo.txt
declare -A RUN SET; while read lv r c; do RUN[$lv]=$r; SET[$lv]=$c; done < $RES/chosen_combo.txt

# 3. The chosen combination per level on task seeds 0-4 (reused where already computed).
for seed in 0 1 2 3 4; do
  t=$(date +%s); pids=()
  for lv in $LEVELS; do evalrun final_${RUN[$lv]}_${SET[$lv]}_s$seed ${RUN[$lv]} ${SET[$lv]} $lv $seed & pids+=($!); done
  for p in "${pids[@]}"; do wait $p || { echo "an eval of seed $seed failed"; FAIL=1; }; done
  echo "final_s$seed took $(( $(date +%s) - t )) s"
done
for seed in 0 1 2 3 4; do
  line="seed $seed:"; for lv in $LEVELS; do
    f=$RES/final_${RUN[$lv]}_${SET[$lv]}_s${seed}_$lv.json
    line="$line $lv=$($PY -c "import json,sys; print(round(100*json.load(open(sys.argv[1]))['metrics']['success_rate']))" $f)"
  done; echo "$line"
done
date -u
[ $FAIL = 0 ] || { echo "SOME EVALS FAILED"; exit 6; }
echo "ALL DONE"
