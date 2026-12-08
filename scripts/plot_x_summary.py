"""Phone-first summary for X: each model's mean Grid9 success over the six levels (bar) and its lowest level (tick).
Same result files and same-task check as plot_grid9_playwm.py.  python plot_x_summary.py RESULTS_DIR OUT.svg"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import plot_grid9_playwm as P

R, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = []
for label, model, color, vcolor in P.SERIES[:-1]:
    vals, rand = [], []
    for lv, *_ in P.LEVELS:
        r = json.loads((R / f"plan_grid9_{lv}_{model}.json").read_text())
        vals.append(100 * r["metrics"]["success_rate"]); rand.append(r["metrics"]["random/success_rate"])
    rows.append((sum(vals) / 6, min(vals), label, color, vcolor, tuple(rand)))
assert len({r[5] for r in rows}) == 1, "models were evaluated on different tasks"
rows.sort(key=lambda r: -r[0])
W, H, M = 1200, 1180, 56
TEXT, MUTED, BG, RIM, GRID, VERM = P.TEXT, P.MUTED, P.BG, P.RIM, P.GRIDLINE, P.VERM
s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{P.FONT}">',
     f'<rect width="{W}" height="{H}" rx="22" fill="{BG}"/>',
     f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="21" fill="none" stroke="{RIM}" stroke-width="2"/>',
     f'<text x="{M}" y="{M + 34}" font-size="44" font-weight="750" fill="{TEXT}">Grid9, all six levels</text>',
     f'<text x="{M}" y="{M + 84}" font-size="27" fill="{MUTED}">Planning success, mean over the six levels (%)</text>']
x0, x1, y0, rh = M + 250, W - M - 120, M + 150, 88
for t in (0, 25, 50, 75, 100):
    x = x0 + (x1 - x0) * t / 100
    s.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y0 - 14}" y2="{y0 + 9 * rh - 16}" stroke="{GRID}" stroke-width="2" stroke-dasharray="{"0" if t == 0 else "3 6"}"/>')
    s.append(f'<text x="{x:.1f}" y="{y0 + 9 * rh + 12}" font-size="22" fill="{MUTED}" text-anchor="middle">{t}</text>')
for j, (mean, low, label, color, vcolor, _) in enumerate(rows):
    cy = y0 + j * rh + rh / 2 - 20
    ours = label.startswith("PlayWM")
    w = "800" if ours else "500"
    s.append(f'<text x="{x0 - 20}" y="{cy + 10:.1f}" font-size="{30 if ours else 26}" font-weight="{w}" fill="{TEXT}" text-anchor="end">{label}</text>')
    s.append(f'<rect x="{x0}" y="{cy - 20:.1f}" width="{(x1 - x0) * mean / 100:.1f}" height="40" rx="7" fill="{color}"/>')
    lx = x0 + (x1 - x0) * low / 100
    s.append(f'<line x1="{lx:.1f}" x2="{lx:.1f}" y1="{cy - 27:.1f}" y2="{cy + 27:.1f}" stroke="{BG}" stroke-width="9"/>')
    s.append(f'<line x1="{lx:.1f}" x2="{lx:.1f}" y1="{cy - 26:.1f}" y2="{cy + 26:.1f}" stroke="{TEXT}" stroke-width="4"/>')
    s.append(f'<text x="{x1 + 20}" y="{cy + 12:.1f}" font-size="{38 if ours else 32}" font-weight="800" fill="{vcolor}">{mean:.0f}</text>')
ly = H - 82
s.append(f'<line x1="{M + 8}" x2="{M + 8}" y1="{ly - 26}" y2="{ly + 4}" stroke="{TEXT}" stroke-width="4"/>')
s.append(f'<text x="{M + 26}" y="{ly}" font-size="23" fill="{MUTED}">marks each model\'s lowest level. 50 tasks per level (seed 0), the same tasks for every model.</text>')
s.append(f'<text x="{M}" y="{H - 34}" font-size="23" fill="{MUTED}">The other models are CleanJepa\'s published Grid9 results.</text>')
s.append("</svg>")
out.write_text("\n".join(s) + "\n")
print([(r[2], round(r[0], 1), r[1]) for r in rows])
