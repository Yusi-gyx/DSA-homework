#!/usr/bin/env python3
"""
Pure-Python SVG chart generator for CST LAB3-2 Set experiment results.
Reads results/benchmark_results.json and outputs crisp vector charts into results/charts/.
"""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS_JSON = ROOT / "results" / "benchmark_results.json"
CHARTS_DIR = ROOT / "results" / "charts"

COLORS = {
    "avl": "#2563eb",       # Blue
    "rb": "#dc2626",        # Red
    "splay": "#16a34a",     # Green
    "skiplist": "#d97706",  # Amber
    "stl": "#7c3aed",       # Purple
}

LABELS = {
    "avl": "AVL Tree",
    "rb": "Red-Black Tree",
    "splay": "Splay Tree",
    "skiplist": "Skip List",
    "stl": "std::set (STL)",
}

ORDER = ["rb", "avl", "stl", "skiplist", "splay"]


def esc(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def svg_header(w, h):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" font-family="system-ui, -apple-system, Segoe UI, Roboto, sans-serif">\n'
        f'<rect width="{w}" height="{h}" fill="#ffffff" rx="8"/>\n'
    )


def nice_max(val):
    if val <= 0:
        return 10.0
    exp = math.floor(math.log10(val))
    base = 10 ** exp
    frac = val / base
    for step in (1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0):
        if frac <= step:
            return step * base
    return 10.0 * base


def plot_task3_1(data):
    """Grouped bar chart for Task 3-1: Small / Medium / Large median runtime."""
    w, h = 880, 460
    ml, mr, mt, mb = 78, 30, 65, 78
    pw, ph = w - ml - mr, h - mt - mb

    cases = data["task3_1"]
    max_val = max(c["impls"][k]["median_ms"] for c in cases for k in ORDER)
    ymax = nice_max(max_val * 1.12)

    out = [svg_header(w, h)]
    out.append(
        f'<text x="{w/2:.1f}" y="28" text-anchor="middle" font-size="17" font-weight="700" fill="#0f172a">'
        f'Task 3-1: Random Workload Runtime Across Scales (5-Run Median)</text>'
    )
    out.append(
        f'<text x="{w/2:.1f}" y="47" text-anchor="middle" font-size="12" fill="#475569">'
        f'Init inserts + uniform random 1/3 insert, 1/3 erase, 1/3 lower_bound (Lower is faster)</text>'
    )

    # Horizontal grid & Y axis ticks
    n_ticks = 5
    for i in range(n_ticks + 1):
        yv = ymax * i / n_ticks
        y = mt + ph - ph * (yv / ymax)
        out.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml+pw}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{ml-10}" y="{y+4:.1f}" text-anchor="end" font-size="11" fill="#475569">{yv:.0f}</text>')

    out.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="#64748b" stroke-width="1.5"/>')
    out.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="#64748b" stroke-width="1.5"/>')
    out.append(
        f'<text x="20" y="{mt + ph/2:.1f}" text-anchor="middle" font-size="12" font-weight="600" '
        f'fill="#334155" transform="rotate(-90 20 {mt + ph/2:.1f})">Median Runtime (ms)</text>'
    )

    group_w = pw / len(cases)
    bar_w = (group_w * 0.74) / len(ORDER)
    group_pad = group_w * 0.13

    for ci, c in enumerate(cases):
        gx = ml + ci * group_w
        out.append(
            f'<text x="{gx + group_w/2:.1f}" y="{mt+ph+22}" text-anchor="middle" font-size="12" '
            f'font-weight="600" fill="#1e293b">{esc(c["spec"]["label"])}</text>'
        )
        for ii, impl in enumerate(ORDER):
            val = c["impls"][impl]["median_ms"]
            bh = ph * (val / ymax)
            bx = gx + group_pad + ii * bar_w
            by = mt + ph - bh
            out.append(
                f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w-3:.1f}" height="{bh:.1f}" '
                f'fill="{COLORS[impl]}" rx="3" opacity="0.92"/>'
            )
            lbl = f"{val:.1f}" if val < 100 else f"{val:.0f}"
            out.append(
                f'<text x="{bx + (bar_w-3)/2:.1f}" y="{by-5:.1f}" text-anchor="middle" '
                f'font-size="10" font-weight="600" fill="#1e293b">{lbl}</text>'
            )

    # Legend
    lx = ml + 80
    ly = h - 22
    for impl in ORDER:
        out.append(f'<rect x="{lx}" y="{ly-10}" width="12" height="12" fill="{COLORS[impl]}" rx="2"/>')
        out.append(f'<text x="{lx+17}" y="{ly}" font-size="12" fill="#1e293b">{esc(LABELS[impl])}</text>')
        lx += 145

    out.append("</svg>\n")
    (CHARTS_DIR / "task3_1_random_time.svg").write_text("\n".join(out), encoding="utf-8")


def plot_task3_2(data):
    """Two-panel chart for Task 3-2 on random_large: stacked visits & normalized ratios."""
    w, h = 920, 440
    c = data["task3_1"][2]  # random_large
    impls = ["rb", "avl", "skiplist", "splay"]

    out = [svg_header(w, h)]
    out.append(
        f'<text x="{w/2:.1f}" y="28" text-anchor="middle" font-size="17" font-weight="700" fill="#0f172a">'
        f'Task 3-2: Node Visits Breakdown vs. Wall-Clock Time (Large, 2M Ops)</text>'
    )
    out.append(
        f'<text x="{w/2:.1f}" y="47" text-anchor="middle" font-size="12" fill="#475569">'
        f'Left: Absolute Locate + Rebalance Node Visits | Right: Ratios Relative to Red-Black Tree (1.00x)</text>'
    )

    # ---- Left Panel: Stacked Bars (Locate vs Rebalance) ----
    ml1, mt1, pw1, ph1 = 72, 82, 355, 275
    max_v = max(c["impls"][k]["total_visits"] / 1e6 for k in impls)
    ymax1 = nice_max(max_v * 1.12)

    for i in range(6):
        yv = ymax1 * i / 5
        y = mt1 + ph1 - ph1 * (yv / ymax1)
        out.append(f'<line x1="{ml1}" y1="{y:.1f}" x2="{ml1+pw1}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{ml1-8}" y="{y+4:.1f}" text-anchor="end" font-size="11" fill="#475569">{yv:.0f}M</text>')

    out.append(f'<line x1="{ml1}" y1="{mt1}" x2="{ml1}" y2="{mt1+ph1}" stroke="#64748b" stroke-width="1.5"/>')
    out.append(f'<line x1="{ml1}" y1="{mt1+ph1}" x2="{ml1+pw1}" y2="{mt1+ph1}" stroke="#64748b" stroke-width="1.5"/>')
    out.append(
        f'<text x="18" y="{mt1+ph1/2:.1f}" text-anchor="middle" font-size="12" font-weight="600" '
        f'fill="#334155" transform="rotate(-90 18 {mt1+ph1/2:.1f})">Total Node Visits (Millions)</text>'
    )

    bw1 = 52
    step1 = pw1 / len(impls)
    for idx, impl in enumerate(impls):
        loc = c["impls"][impl]["locate_visits"] / 1e6
        reb = c["impls"][impl]["rebalance_visits"] / 1e6
        tot = loc + reb
        cx = ml1 + idx * step1 + step1 / 2
        bx = cx - bw1 / 2
        h_loc = ph1 * (loc / ymax1)
        h_reb = ph1 * (reb / ymax1)
        y_loc = mt1 + ph1 - h_loc
        y_reb = y_loc - h_reb

        out.append(f'<rect x="{bx:.1f}" y="{y_loc:.1f}" width="{bw1}" height="{h_loc:.1f}" fill="#3b82f6" rx="2"/>')
        out.append(f'<rect x="{bx:.1f}" y="{y_reb:.1f}" width="{bw1}" height="{h_reb:.1f}" fill="#f97316" rx="2"/>')
        out.append(
            f'<text x="{cx:.1f}" y="{y_reb-6:.1f}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0f172a">'
            f'{tot:.1f}M</text>'
        )
        out.append(
            f'<text x="{cx:.1f}" y="{mt1+ph1+18}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#1e293b">'
            f'{esc(LABELS[impl].replace(" Tree", ""))}</text>'
        )

    # Left Legend
    out.append(f'<rect x="{ml1+45}" y="{h-34}" width="12" height="12" fill="#3b82f6" rx="2"/>')
    out.append(f'<text x="{ml1+62}" y="{h-24}" font-size="11.5" fill="#1e293b">Locate Visits</text>')
    out.append(f'<rect x="{ml1+175}" y="{h-34}" width="12" height="12" fill="#f97316" rx="2"/>')
    out.append(f'<text x="{ml1+192}" y="{h-24}" font-size="11.5" fill="#1e293b">Rebalance Visits</text>')

    # ---- Right Panel: Normalized Ratios vs RB ----
    ml2, mt2, pw2, ph2 = 515, 82, 375, 275
    rb_loc = c["impls"]["rb"]["locate_visits"]
    rb_tot = c["impls"]["rb"]["total_visits"]
    rb_t = c["impls"]["rb"]["median_ms"]

    ymax2 = 5.0
    for i in range(6):
        yv = ymax2 * i / 5
        y = mt2 + ph2 - ph2 * (yv / ymax2)
        out.append(f'<line x1="{ml2}" y1="{y:.1f}" x2="{ml2+pw2}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{ml2-8}" y="{y+4:.1f}" text-anchor="end" font-size="11" fill="#475569">{yv:.1f}x</text>')

    out.append(f'<line x1="{ml2}" y1="{mt2}" x2="{ml2}" y2="{mt2+ph2}" stroke="#64748b" stroke-width="1.5"/>')
    out.append(f'<line x1="{ml2}" y1="{mt2+ph2}" x2="{ml2+pw2}" y2="{mt2+ph2}" stroke="#64748b" stroke-width="1.5"/>')
    out.append(
        f'<text x="468" y="{mt2+ph2/2:.1f}" text-anchor="middle" font-size="12" font-weight="600" '
        f'fill="#334155" transform="rotate(-90 468 {mt2+ph2/2:.1f})">Relative Ratio (RB = 1.00x)</text>'
    )

    m_colors = ["#0ea5e9", "#8b5cf6", "#ef4444"]
    m_names = ["Locate Visits", "Total Visits", "Median Time"]
    step2 = pw2 / len(impls)
    bw2 = 22
    for idx, impl in enumerate(impls):
        d = c["impls"][impl]
        ratios = [d["locate_visits"] / rb_loc, d["total_visits"] / rb_tot, d["median_ms"] / rb_t]
        gx = ml2 + idx * step2 + (step2 - 3 * bw2 - 4) / 2
        for mi, rv in enumerate(ratios):
            bh = ph2 * (rv / ymax2)
            bx = gx + mi * (bw2 + 2)
            by = mt2 + ph2 - bh
            out.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw2}" height="{bh:.1f}" fill="{m_colors[mi]}" rx="2"/>')
            out.append(
                f'<text x="{bx+bw2/2:.1f}" y="{by-4:.1f}" text-anchor="middle" font-size="9.5" font-weight="600" fill="#1e293b">'
                f'{rv:.2f}x</text>'
            )
        cx = ml2 + idx * step2 + step2 / 2
        out.append(
            f'<text x="{cx:.1f}" y="{mt2+ph2+18}" text-anchor="middle" font-size="11.5" font-weight="600" fill="#1e293b">'
            f'{esc(LABELS[impl].replace(" Tree", ""))}</text>'
        )

    # Right Legend
    lx = ml2 + 15
    for mi, mn in enumerate(m_names):
        out.append(f'<rect x="{lx}" y="{h-34}" width="12" height="12" fill="{m_colors[mi]}" rx="2"/>')
        out.append(f'<text x="{lx+17}" y="{h-24}" font-size="11.5" fill="#1e293b">{mn}</text>')
        lx += 118

    out.append("</svg>\n")
    (CHARTS_DIR / "task3_2_visits_vs_time.svg").write_text("\n".join(out), encoding="utf-8")


def plot_line_chart(filename, title, subtitle, x_label, y_label, x_vals, x_fmt, series_dict, y_max_override=None, note_text=None):
    w, h = 880, 470
    ml, mr, mt, mb = 78, 36, 65, 86
    pw, ph = w - ml - mr, h - mt - mb

    all_y = [v for vals in series_dict.values() for v in vals]
    ymax = y_max_override if y_max_override is not None else nice_max(max(all_y) * 1.10)
    xmin, xmax = min(x_vals), max(x_vals)

    def x_to_px(xv):
        if xmax == xmin:
            return ml + pw / 2
        return ml + pw * ((xv - xmin) / (xmax - xmin))

    def y_to_px(yv):
        return mt + ph - ph * (yv / ymax)

    out = [svg_header(w, h)]
    out.append(
        f'<text x="{w/2:.1f}" y="28" text-anchor="middle" font-size="17" font-weight="700" fill="#0f172a">{esc(title)}</text>'
    )
    out.append(
        f'<text x="{w/2:.1f}" y="47" text-anchor="middle" font-size="12" fill="#475569">{esc(subtitle)}</text>'
    )

    # Grid Y
    n_ticks = 5
    for i in range(n_ticks + 1):
        yv = ymax * i / n_ticks
        y = y_to_px(yv)
        out.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml+pw}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{ml-10}" y="{y+4:.1f}" text-anchor="end" font-size="11" fill="#475569">{yv:.0f}</text>')

    # Grid X
    for xv in x_vals:
        x = x_to_px(xv)
        out.append(f'<line x1="{x:.1f}" y1="{mt}" x2="{x:.1f}" y2="{mt+ph}" stroke="#f1f5f9" stroke-width="1"/>')
        out.append(f'<text x="{x:.1f}" y="{mt+ph+18}" text-anchor="middle" font-size="11.5" fill="#334155">{esc(x_fmt(xv))}</text>')

    out.append(f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt+ph}" stroke="#64748b" stroke-width="1.5"/>')
    out.append(f'<line x1="{ml}" y1="{mt+ph}" x2="{ml+pw}" y2="{mt+ph}" stroke="#64748b" stroke-width="1.5"/>')
    out.append(
        f'<text x="{ml+pw/2:.1f}" y="{mt+ph+40}" text-anchor="middle" font-size="12" font-weight="600" fill="#334155">{esc(x_label)}</text>'
    )
    out.append(
        f'<text x="20" y="{mt+ph/2:.1f}" text-anchor="middle" font-size="12" font-weight="600" '
        f'fill="#334155" transform="rotate(-90 20 {mt+ph/2:.1f})">{esc(y_label)}</text>'
    )

    # Lines & markers
    for key, y_vals in series_dict.items():
        base_impl = key.split(":")[0]
        color = COLORS[base_impl]
        dashed = ' stroke-dasharray="6,4"' if ":dashed" in key else ""
        pts = " ".join(f"{x_to_px(xv):.1f},{y_to_px(yv):.1f}" for xv, yv in zip(x_vals, y_vals))
        out.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.6"{dashed} points="{pts}"/>')
        for xv, yv in zip(x_vals, y_vals):
            cx, cy = x_to_px(xv), y_to_px(yv)
            out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.2" fill="#ffffff" stroke="{color}" stroke-width="2.2"/>')

    if note_text:
        out.append(
            f'<text x="{ml+pw-8}" y="{mt+18}" text-anchor="end" font-size="11" font-style="italic" fill="#475569">{esc(note_text)}</text>'
        )

    # Legend
    keys = list(series_dict.keys())
    total_leg_w = len(keys) * 145
    lx = (w - total_leg_w) / 2 + 10
    ly = h - 18
    for key in keys:
        base_impl = key.split(":")[0]
        color = COLORS[base_impl]
        lbl = key.split(":")[2] if len(key.split(":")) >= 3 else LABELS[base_impl]
        dashed = ' stroke-dasharray="4,3"' if ":dashed" in key else ""
        out.append(f'<line x1="{lx:.1f}" y1="{ly-4}" x2="{lx+20:.1f}" y2="{ly-4}" stroke="{color}" stroke-width="2.8"{dashed}/>')
        out.append(f'<circle cx="{lx+10:.1f}" cy="{ly-4}" r="3.5" fill="#ffffff" stroke="{color}" stroke-width="2"/>')
        out.append(f'<text x="{lx+26:.1f}" y="{ly}" font-size="11.5" fill="#1e293b">{esc(lbl)}</text>')
        lx += 145

    out.append("</svg>\n")
    (CHARTS_DIR / filename).write_text("\n".join(out), encoding="utf-8")


def main():
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(RESULTS_JSON.read_text(encoding="utf-8"))

    # 1. Task 3-1
    plot_task3_1(data)

    # 2. Task 3-2
    plot_task3_2(data)

    # 3. Task 3-3: Read/Write Ratio
    rw_cases = data["task3_3"]
    rw_x = [c["spec"]["read_ratio"] * 100.0 for c in rw_cases]
    rw_series = {
        impl: [c["impls"][impl]["median_ms"] for c in rw_cases]
        for impl in ORDER
    }
    plot_line_chart(
        "task3_3_rw_ratio.svg",
        "Task 3-3: Runtime vs. Read/Write Ratio (N0=200k, 1M Measured Ops)",
        "Warmup 200k inserts excluded; writes split 50/50 insert/erase (5-Run Median)",
        "Read (lower_bound) Ratio (%)",
        "Median Runtime (ms)",
        rw_x,
        lambda v: f"{v:.0f}%",
        rw_series,
        note_text="AVL overtakes RB at >=95% Read; Splay stays high due to read-time rotations",
    )

    # 4. Task 3-4: Locality Runtime
    loc_cases = data["task3_4"]
    loc_x = [c["spec"]["alpha"] for c in loc_cases]
    loc_time_series = {
        impl: [c["impls"][impl]["median_ms"] for c in loc_cases]
        for impl in ORDER
    }
    plot_line_chart(
        "task3_4_locality_time.svg",
        "Task 3-4: Runtime vs. Zipfian Skewness alpha (N0=200k, 1M Queries)",
        "Warmup 200k inserts excluded; queries follow P(r) ~ r^(-alpha) on shuffled keys (5-Run Median)",
        "Zipfian Skewness Parameter (alpha)",
        "Median Runtime (ms)",
        loc_x,
        lambda v: f"{v:.1f}",
        loc_time_series,
        note_text="Splay speeds up 23.4x (351.5 ms -> 15.0 ms) and ranks #1 at alpha=2.0",
    )

    # 5. Task 3-4: Locality Visits per Query
    loc_visit_series = {
        "rb:solid:RB Total (=Locate)": [c["impls"]["rb"]["avg_total_per_op"] for c in loc_cases],
        "avl:solid:AVL Total (=Locate)": [c["impls"]["avl"]["avg_total_per_op"] for c in loc_cases],
        "skiplist:solid:SkipList Total": [c["impls"]["skiplist"]["avg_total_per_op"] for c in loc_cases],
        "splay:solid:Splay Total": [c["impls"]["splay"]["avg_total_per_op"] for c in loc_cases],
        "splay:dashed:Splay Locate Only": [c["impls"]["splay"]["avg_locate_per_op"] for c in loc_cases],
    }
    plot_line_chart(
        "task3_4_locality_visits.svg",
        "Task 3-4: Average Node Visits per Query vs. Zipfian Skewness",
        "Static trees stay flat (~17 visits/query); Splay collapses from 68.5 to 5.7 total (2.57 locate)",
        "Zipfian Skewness Parameter (alpha)",
        "Avg. Node Visits per Query",
        loc_x,
        lambda v: f"{v:.1f}",
        loc_visit_series,
    )

    print(f"[DONE] Generated 5 SVG charts in {CHARTS_DIR}")


if __name__ == "__main__":
    main()
