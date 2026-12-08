# PlayWM on Grid9, 2026-12-07

Results behind the PlayWM pull request to CleanJepa. The code is in that pull request; this branch holds only results, logs and the scripts that produced them, as CleanJepa keeps those out of the repository.

## Protocol

- Data: the six `CleanJepa/grid9-*` datasets, offline, episodes 950 to 999 held out for validation.
- Training: `recipes/train_playwm.py`, one training seed (0), one model per level, on a shared A40.
- Settings chosen on dev tasks: for each level, the training length (world model 5k steps and critic 15k, or 15k and 30k) and the planner setting (`final` or `min`) with the most successes over dev task seeds 1038 and 1039, ties in a fixed order (`SELECTION.md`, `scripts/select_combo.py`, `dev/chosen_per_level.txt`).
- Evaluation: `recipes/eval_plan.py --env grid9-<level> --planner playwm --max-batch 16384` at the Grid9 defaults (50 tasks per level, horizon 8, budget 25, 1000 candidates per replan), task seeds 0 to 4, with `--playwm-score min` where chosen.

## Success rate (%)

| Level | Seed 0 | Seeds 1 to 4 | Random (seed 0) |
|---|---|---|---|
| L0 Empty | 98 | 96, 88, 98, 94 | 20 |
| L1 Maze | 96 | 94, 96, 96, 98 | 16 |
| L2 Distractor | 90 | 78, 84, 90, 94 | 16 |
| L3 Push | 82 | 86, 90, 94, 94 | 8 |
| L4 Stochastic | 84 | 80, 88, 80, 84 | 6 |
| L5 Wind | 92 | 88, 98, 94, 96 | 34 |
| Mean | 90 | 87, 91, 92, 93 | 17 |

The random baseline matches CleanJepa's published Grid9 results (grid9/2026-12-06) on every level, so the tasks are the same.

## Files

- `results/`: `cleanjepa.result/v1` files, `plan_grid9_<level>_playwm_seed<seed>.json`.
- `dev/`: the dev-task results the per-level choice was made from, and the choice.
- `policy_alone/`: PlayWM's proposer as a closed-loop policy with no world-model search, seed 0.
- `logs/`: training logs per level (`_longer` continues the same run to the longer training length).
- `grid9_playwm.svg`, `grid9_playwm.png`: CleanJepa's Grid9 figure with PlayWM added, drawn by `scripts/plot_grid9_playwm.py` (CleanJepa's `plot_grid9.py` with a PlayWM series and a summary panel). `x_summary.png`, `lowest.png`, `ablation.png`: `scripts/plot_x_summary.py`, `scripts/plot_extras.py`.
- `scripts/grid9_playwm.sh`, `scripts/grid9_select.sh`: the jobs that trained, chose and evaluated.
