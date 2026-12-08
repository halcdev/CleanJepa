"""PREREGISTRATION_select.md: per level, the combination of model (A, B) and planner setting (s05final, s05min) with the
most successes over dev task seeds 1038 and 1039; ties in the order A-final, A-min, B-final, B-min. Fails on a missing
file. Prints "<level> <model> <setting>" per level.
    python select_combo.py RESULTS_DIR"""
import json
import sys
from pathlib import Path

d = Path(sys.argv[1])
order = [("A", "s05final"), ("A", "s05min"), ("B", "s05final"), ("B", "s05min")]
for lv in ("l0", "l1", "l2", "l3", "l4", "l5"):
    wins = {}
    for r, c in order:
        n = 0
        for s in (1038, 1039):
            f = d / f"dev_{r}_{c}_d{s}_{lv}.json"
            if not f.exists():
                sys.exit(f"missing {f}")
            x = json.loads(f.read_text())
            n += round(x["metrics"]["success_rate"] * x["config"]["num_eval"])
        wins[(r, c)] = n
    best = max(order, key=lambda k: (wins[k], -order.index(k)))
    print(lv, *best)
    print(lv, {f"{r}-{c}": n for (r, c), n in wins.items()}, "->", best, file=sys.stderr)
