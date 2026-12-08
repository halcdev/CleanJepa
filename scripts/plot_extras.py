"""Two more charts in the Grid9 figure style.
  lowest.svg: each model's lowest level (the six-level minimum), sorted.
  ablation.svg: PlayWM's proposer alone (no search) vs full PlayWM, per level, seed 0.
python plot_extras.py MERGED_RESULTS ABLATION_DIR OUTDIR"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import plot_grid9_playwm as P
R, A, O = (Path(x) for x in sys.argv[1:4])
TEXT, MUTED, BG, RIM, GRID, VERM, CELL, LINE = P.TEXT, P.MUTED, P.BG, P.RIM, P.GRIDLINE, P.VERM, P.CELL, P.LINE
def frame(W, H, title, sub):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{P.FONT}">',
            f'<rect width="{W}" height="{H}" rx="22" fill="{BG}"/>',
            f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="21" fill="none" stroke="{RIM}" stroke-width="2"/>',
            f'<text x="56" y="90" font-size="44" font-weight="750" fill="{TEXT}">{title}</text>',
            f'<text x="56" y="140" font-size="27" fill="{MUTED}">{sub}</text>']
# 1. Lowest level per model.
rows = []
for label, model, color, vcolor in P.SERIES[:-1]:
    vals = {lv: 100 * json.loads((R / f"plan_grid9_{lv}_{model}.json").read_text())["metrics"]["success_rate"] for lv, *_ in P.LEVELS}
    lo = min(vals, key=vals.get); rows.append((vals[lo], dict((l, (t, n)) for l, t, n in P.LEVELS)[lo], label, color, vcolor))
rows.sort(key=lambda r: -r[0])
W, H = 1200, 1150
s = frame(W, H, "Grid9, the hardest level for each model", "Success on the model's own lowest of the six levels (%)")
x0, x1, y0, rh = 306, W - 200, 200, 88
for t in (0, 25, 50, 75, 100):
    x = x0 + (x1 - x0) * t / 100
    s.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y0-14}" y2="{y0+9*rh-16}" stroke="{GRID}" stroke-width="2" stroke-dasharray="{"0" if t == 0 else "3 6"}"/>')
    s.append(f'<text x="{x:.1f}" y="{y0+9*rh+12}" font-size="22" fill="{MUTED}" text-anchor="middle">{t}</text>')
for j, (v, (tag, name), label, color, vcolor) in enumerate(rows):
    cy = y0 + j * rh + rh / 2 - 20; ours = label.startswith("PlayWM")
    s.append(f'<text x="{x0-20}" y="{cy+10:.1f}" font-size="{30 if ours else 26}" font-weight="{800 if ours else 500}" fill="{TEXT}" text-anchor="end">{label}</text>')
    s.append(f'<rect x="{x0}" y="{cy-20:.1f}" width="{max((x1-x0)*v/100, 4):.1f}" height="40" rx="7" fill="{color}"/>')
    s.append(f'<text x="{x0 + max((x1-x0)*v/100, 4) + 14:.1f}" y="{cy+11:.1f}" font-size="{34 if ours else 30}" font-weight="800" fill="{vcolor}">{v:.0f}</text>')
    s.append(f'<text x="{x1 + 30}" y="{cy+9:.1f}" font-size="22" fill="{MUTED}"><tspan fill="{VERM}" font-weight="700">{tag}</tspan> {name}</text>')
s.append(f'<text x="56" y="{H-72}" font-size="23" fill="{MUTED}">50 tasks per level (seed 0), the same tasks for every model.</text>')
s.append(f'<text x="56" y="{H-36}" font-size="23" fill="{MUTED}">The other models are CleanJepa\'s published results.</text>')
s.append("</svg>"); (O / "lowest.svg").write_text("\n".join(s) + "\n")
print("lowest", [(r[2], r[0], r[1][0]) for r in rows])
# 2. Ablation: proposer alone vs PlayWM, per level.
full = {lv: 100 * json.loads((R / f"plan_grid9_{lv}_playwm.json").read_text())["metrics"]["success_rate"] for lv, *_ in P.LEVELS}
prop = {lv: 100 * json.loads((A / f"proposer_only_s0_{lv}.json").read_text())["metrics"]["success_rate"] for lv, *_ in P.LEVELS}
W, H = 1200, 900
s = frame(W, H, "What planning in the world model adds", "PlayWM's policy alone vs PlayWM planning with its world model (%)")
PROP, FULL = "#6E7280", "#FFFFFF"
gx0, gy, gw, base, span = 70, 220, (W - 140) / 6, 720, 470
for t in (25, 50, 75, 100):
    y = base - span * t / 100
    s.append(f'<line x1="{gx0}" x2="{W-70}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}" stroke-width="2" stroke-dasharray="3 6"/>')
s.append(f'<line x1="{gx0}" x2="{W-70}" y1="{base}" y2="{base}" stroke="#34343C" stroke-width="2"/>')
for k, (lv, tag, name) in enumerate(P.LEVELS):
    cx = gx0 + k * gw + gw / 2; bw = 58
    for x, v, c in ((cx - bw - 4, prop[lv], PROP), (cx + 4, full[lv], FULL)):
        s.append(P.bar(x, base, bw, max(span * v / 100, 3), 7, c))
        s.append(f'<text x="{x + bw/2:.1f}" y="{base - span*v/100 - 12:.1f}" font-size="26" font-weight="800" fill="{c if c == FULL else "#A9ADB8"}" text-anchor="middle">{v:.0f}</text>')
    s.append(f'<text x="{cx:.1f}" y="{base + 40}" font-size="26" text-anchor="middle"><tspan fill="{VERM}" font-weight="700">{tag}</tspan></text>')
    s.append(f'<text x="{cx:.1f}" y="{base + 72}" font-size="22" fill="{MUTED}" text-anchor="middle">{name}</text>')
ly = 180
s.append(f'<rect x="{W-470}" y="{ly-20}" width="22" height="22" rx="5" fill="{PROP}"/><text x="{W-438}" y="{ly}" font-size="23" fill="{TEXT}">Policy alone</text>')
s.append(f'<rect x="{W-270}" y="{ly-20}" width="22" height="22" rx="5" fill="{FULL}"/><text x="{W-238}" y="{ly}" font-size="23" fill="{TEXT}">With planning</text>')
mp, mf = sum(prop.values()) / 6, sum(full.values()) / 6
s.append(f'<text x="56" y="{H-40}" font-size="23" fill="{MUTED}">Same trained models and seed 0 tasks. Mean {mp:.0f} without planning, {mf:.0f} with it.</text>')
s.append("</svg>"); (O / "ablation.svg").write_text("\n".join(s) + "\n")
print("ablation", prop, full)
