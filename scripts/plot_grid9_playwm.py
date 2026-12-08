"""CleanJepa's plot_grid9.py (results archive grid9/2026-12-06), with PlayWM added as a series and a summary panel
under the six level panels: each model's mean over the six levels (bar) and its lowest level (tick).

Draw the Grid9 planning results (cleanjepa.result/v1 files from eval_grid9.py) as an SVG chart.

Usage: python plot_grid9.py RESULTS_DIR OUT.svg
The chart keeps the 3x2 grid of level panels and the dark card of make_grid9_anim.py, with the
panels widened to fit more bars, since the README shows it on its own row. Each panel has one bar per model
(plan_grid9_<level>_<model>.json) plus the random-move baseline, which every model's evaluation
measures on the same tasks (checked here). A model is drawn only when its results for all six
levels exist.
"""

import json
import sys
from pathlib import Path

LEVELS = [
    ("l0", "L0", "Empty"),
    ("l1", "L1", "Maze"),
    ("l2", "L2", "Distractor"),
    ("l3", "L3", "Push"),
    ("l4", "L4", "Stochastic"),
    ("l5", "L5", "Wind"),
]
# (label, result file model name or None for the random baseline, bar color, value color)
SERIES = [
    ("LeWM", "lewm", "#FF5A1F", "#FF8A5C"),
    ("LpWM", "lpwm", "#FFC15E", "#FFD08A"),
    ("DINO-WM", "dinowm", "#5EC8FF", "#8AD8FF"),
    ("VICReg WM", "vicreg", "#7CDB8A", "#A6E8B0"),
    ("Token WM", "token", "#B68CFF", "#CDB2FF"),
    ("SADL", "sadl", "#FF7AB8", "#FFA3CD"),
    ("INTACT (CEM)", "intact_cem", "#2EC4B6", "#6FDACF"),
    ("INTACT (direct)", "intact_direct", "#A8E6DF", "#C9F0EB"),
    ("PlayWM", "playwm", "#FFFFFF", "#FFFFFF"),
    ("Random", None, "#3A3D47", "#8A8A93"),
]
BG, RIM, CELL, LINE, GRIDLINE, TEXT, MUTED, VERM = (
    "#0A0A0B", "#26262B", "#131316", "#1E1E23", "#202027", "#EDEDED", "#8A8A93", "#FF5A1F")
FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

# Panel height from make_grid9_anim.py (9 cells of 26 px); panels are wider to hold one bar per series.
PH, PW = 26 * 9, 400
COLS, MARGIN, GAP, LABEL, TOP, BOTTOM = 3, 26, 26, 38, 30, 18
W = 2 * MARGIN + COLS * PW + (COLS - 1) * GAP
ROW_H, SUM_LABEL = 27, 38
GRID_H = TOP + 2 * (LABEL + PH) + GAP
H = GRID_H + GAP + SUM_LABEL + 9 * ROW_H + 30 + BOTTOM + 26


def bar(x: float, base: float, w: float, h: float, r: float, fill: str) -> str:
    """A bar with rounded top corners only."""
    r = min(r, h, w / 2)
    top = base - h
    return (f'<path d="M{x:.1f},{base:.1f} V{top + r:.1f} Q{x:.1f},{top:.1f} {x + r:.1f},{top:.1f} '
            f'H{x + w - r:.1f} Q{x + w:.1f},{top:.1f} {x + w:.1f},{top + r:.1f} V{base:.1f} Z" fill="{fill}"/>')


def main() -> None:
    results_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    models = [m for m in SERIES[:-1]
              if all((results_dir / f"plan_grid9_{lv}_{m[1]}.json").exists() for lv, *_ in LEVELS)]
    series = models + SERIES[-1:]
    print("models:", [m[0] for m in models])
    data, commits, cem, evals = {}, {}, set(), set()
    for lv, *_ in LEVELS:
        row, rand = [], set()
        for label, model, *_ in models:
            r = json.loads((results_dir / f"plan_grid9_{lv}_{model}.json").read_text())
            row.append(100 * r["metrics"]["success_rate"])
            rand.add(r["metrics"]["random/success_rate"])
            commits.setdefault(r["provenance"]["git_commit"][:7], []).append(label)
            if r["config"].get("planner", "cem") == "cem":
                cem.add((r["config"]["num_samples"], r["config"]["n_steps"]))
            evals.add(r["config"]["num_eval"])
        assert len(rand) == 1, f"{lv}: the models were evaluated on different tasks"
        data[lv] = row + [100 * rand.pop()]
    assert len(cem) == 1, "the CEM models were planned with different CEM budgets"
    assert len(evals) == 1, "the models were evaluated on different numbers of tasks"
    # The protocol (tasks, seed, CEM budget, eval commits) is in the archive README, not on the chart.
    samples, iters = cem.pop()
    num_eval = evals.pop()
    print(f"{num_eval} tasks per level, CEM {samples}x{iters}, eval commits:",
          {c: list(dict.fromkeys(m)) for c, m in commits.items()})

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'font-family="{FONT}" role="img" aria-label="Grid9 planning success rate per level">',
         f'<rect width="{W}" height="{H}" rx="18" fill="{BG}"/>',
         f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="17.5" fill="none" stroke="{RIM}" '
         'stroke-width="1.5"/>']

    n = len(series)
    pad, gap = 18, 6
    bw = (PW - 2 * pad - (n - 1) * gap) / n
    for k, (lv, tag, name) in enumerate(LEVELS):
        gx = MARGIN + (k % COLS) * (PW + GAP)
        py = TOP + (k // COLS) * (LABEL + PH + GAP)
        gy = py + LABEL
        s.append(f'<text x="{gx}" y="{py + 24}" font-size="21"><tspan font-weight="700" fill="{VERM}">{tag}</tspan>'
                 f'<tspan dx="8" font-weight="650" fill="{TEXT}">{name}</tspan>'
                 f'<tspan dx="10" font-size="14" font-weight="400" fill="{MUTED}">success (%)</tspan></text>')
        s.append(f'<rect x="{gx}" y="{gy}" width="{PW}" height="{PH}" rx="6" fill="{CELL}" '
                 f'stroke="{LINE}" stroke-width="2"/>')
        base, span = gy + PH - 16, PH - 16 - 40  # 0 % at base, 100 % at base - span.
        for t in (25, 50, 75, 100):
            y = base - span * t / 100
            s.append(f'<line x1="{gx + 12}" x2="{gx + PW - 12}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRIDLINE}" '
                     'stroke-dasharray="2 4"/>')
        s.append(f'<line x1="{gx + 12}" x2="{gx + PW - 12}" y1="{base}" y2="{base}" stroke="#34343C"/>')
        for i, v in enumerate(data[lv]):
            x = gx + pad + i * (bw + gap)
            s.append(bar(x, base, bw, max(span * v / 100, 2), 5, series[i][2]))
            s.append(f'<text x="{x + bw / 2:.1f}" y="{base - span * v / 100 - 7:.1f}" font-size="15" '
                     f'font-weight="700" fill="{series[i][3]}" text-anchor="middle">{v:.0f}</text>')

    # Summary panel: mean over the six levels (bar) and the lowest level (tick), models sorted by mean.
    sy = GRID_H + GAP
    s.append(f'<text x="{MARGIN}" y="{sy + 24}" font-size="21"><tspan font-weight="700" fill="{VERM}">All six</tspan>'
             f'<tspan dx="8" font-weight="650" fill="{TEXT}">Mean over the six levels, and the lowest level</tspan></text>')
    py = sy + SUM_LABEL
    ph = 9 * ROW_H + 30
    s.append(f'<rect x="{MARGIN}" y="{py}" width="{W - 2 * MARGIN}" height="{ph}" rx="6" fill="{CELL}" '
             f'stroke="{LINE}" stroke-width="2"/>')
    x0, x1 = MARGIN + 190, W - MARGIN - 120
    for t in (0, 25, 50, 75, 100):
        x = x0 + (x1 - x0) * t / 100
        s.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{py + 12}" y2="{py + ph - 16}" stroke="{GRIDLINE}" '
                 f'stroke-dasharray="{"0" if t == 0 else "2 4"}"/>')
        s.append(f'<text x="{x:.1f}" y="{py + ph - 3}" font-size="12" fill="{MUTED}" text-anchor="middle">{t}</text>')
    rows = []
    for i, (label, _, color, vcolor) in enumerate(series[:-1]):
        vals = [data[lv][i] for lv, *_ in LEVELS]
        rows.append((sum(vals) / len(vals), min(vals), label, color, vcolor))
    rows.sort(key=lambda r: -r[0])
    for j, (mean, low, label, color, vcolor) in enumerate(rows):
        cy = py + 16 + j * ROW_H + ROW_H / 2
        bold = ' font-weight="700"' if label.startswith("PlayWM") else ""
        s.append(f'<text x="{x0 - 14}" y="{cy + 5:.1f}" font-size="15" fill="{TEXT}" text-anchor="end"{bold}>{label}</text>')
        s.append(f'<rect x="{x0}" y="{cy - 8:.1f}" width="{(x1 - x0) * mean / 100:.1f}" height="16" rx="4" fill="{color}"/>')
        lx = x0 + (x1 - x0) * low / 100
        s.append(f'<line x1="{lx:.1f}" x2="{lx:.1f}" y1="{cy - 12:.1f}" y2="{cy + 12:.1f}" stroke="{BG}" stroke-width="6"/>')
        s.append(f'<line x1="{lx:.1f}" x2="{lx:.1f}" y1="{cy - 11:.1f}" y2="{cy + 11:.1f}" stroke="{TEXT}" stroke-width="2.5"/>')
        s.append(f'<text x="{x1 + 14}" y="{cy + 5:.1f}" font-size="15" fill="{vcolor}" font-weight="700">{mean:.0f}</text>')
        s.append(f'<text x="{x1 + 52}" y="{cy + 5:.1f}" font-size="13" fill="{MUTED}">lowest {low:.0f}</text>')

    # Legend in the top band.
    lx = MARGIN
    for label, _, color, _ in series:
        s.append(f'<rect x="{lx}" y="9" width="13" height="13" rx="3" fill="{color}"/>')
        s.append(f'<text x="{lx + 20}" y="21" font-size="15" fill="{TEXT}">{label}</text>')
        lx += 20 + 8.7 * len(label) + 18

    s.append(f'<text x="{MARGIN}" y="{H - 16}" font-size="13" fill="{MUTED}">Same {num_eval} tasks per level (seed 0) for '
             'every model (identical random baseline). The other models are CleanJepa\'s published results '
             '(CleanJepa/results, grid9/2026-12-06).</text>')
    s.append("</svg>")
    out.write_text("\n".join(s) + "\n")
    for lv, *_ in LEVELS:
        print(lv, [round(v, 1) for v in data[lv]])


if __name__ == "__main__":
    main()
