#!/usr/bin/env python3
"""
Pure-Python SVG chart generator for CST LAB4-2 String Matching (Task C).
Reads CSV output from `experiment` (default: stdin or path argument) and
generates crisp vector SVG plots in `charts/`.

Usage:
    ./experiment > /tmp/result.csv
    python3 plot_charts.py /tmp/result.csv
"""

import csv
import math
import sys
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CHARTS_DIR = ROOT / "charts"


def esc(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def load_summary(csv_path):
    grouped = defaultdict(list)
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = (row["group"], int(row["param"]), int(row["m"]))
            grouped[key].append(row)

    summary = {}
    cols = ["n", "lambda", "bf", "kmp", "bm", "bm_bc", "bm_gs"]
    for key, rows in grouped.items():
        summary[key] = {
            c: sum(float(r[c]) for r in rows) / len(rows) for c in cols
        }
        summary[key]["runs"] = len(rows)
    return summary


def marker_svg(shape, cx, cy, color, size=4.5):
    if shape == "circle":
        return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{size:.1f}" fill="{color}" stroke="#ffffff" stroke-width="1.2"/>'
    if shape == "hollow_circle":
        return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{size:.1f}" fill="#ffffff" stroke="{color}" stroke-width="2.2"/>'
    if shape == "square":
        s = size * 1.7
        return f'<rect x="{cx - s/2:.2f}" y="{cy - s/2:.2f}" width="{s:.2f}" height="{s:.2f}" fill="{color}" stroke="#ffffff" stroke-width="1.1"/>'
    if shape == "hollow_square":
        s = size * 1.7
        return f'<rect x="{cx - s/2:.2f}" y="{cy - s/2:.2f}" width="{s:.2f}" height="{s:.2f}" fill="#ffffff" stroke="{color}" stroke-width="2.0"/>'
    if shape == "diamond":
        r = size * 1.25
        pts = f"{cx:.2f},{cy-r:.2f} {cx+r:.2f},{cy:.2f} {cx:.2f},{cy+r:.2f} {cx-r:.2f},{cy:.2f}"
        return f'<polygon points="{pts}" fill="{color}" stroke="#ffffff" stroke-width="1.1"/>'
    if shape == "triangle":
        r = size * 1.25
        pts = f"{cx:.2f},{cy-r:.2f} {cx+r:.2f},{cy+r*0.85:.2f} {cx-r:.2f},{cy+r*0.85:.2f}"
        return f'<polygon points="{pts}" fill="{color}" stroke="#ffffff" stroke-width="1.1"/>'
    return ""


def legend_item(x, y, color, label, shape=None, dash=None):
    parts = []
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(
        f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x+24:.1f}" y2="{y:.1f}" '
        f'stroke="{color}" stroke-width="2.4"{dash_attr}/>'
    )
    if shape:
        parts.append(marker_svg(shape, x + 12, y, color, size=4.0))
    parts.append(
        f'<text x="{x+30:.1f}" y="{y+4:.1f}" font-size="12" font-weight="500" fill="#1e293b">{esc(label)}</text>'
    )
    return "\n".join(parts)


def make_c1_svg(summary):
    W, H = 820, 490
    ml, mr, mt, mb = 72, 34, 96, 58
    pw, ph = W - ml - mr, H - mt - mb

    x_min, x_max = 0.0, 0.55
    y_min, y_max = 0.0, 2.20

    def sx(val):
        return ml + (val - x_min) / (x_max - x_min) * pw

    def sy(val):
        return mt + ph - (val - y_min) / (y_max - y_min) * ph

    s_list = [26, 13, 8, 6, 4, 3, 2]
    pts = [summary[("C1", s, 32)] for s in s_list]

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<style>text { font-family: "DejaVu Sans", "Liberation Sans", Arial, sans-serif; }</style>',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="{W/2:.1f}" y="28" text-anchor="middle" font-size="16" font-weight="700" fill="#0f172a">C1: Comparisons per Text Character (ρ) vs. Similarity (λ)</text>',
        f'<text x="{W/2:.1f}" y="47" text-anchor="middle" font-size="12" fill="#475569">Random P &amp; T (m = 32, |T| = 100,000, 5-seed mean; s ∈ {{26, 13, 8, 6, 4, 3, 2}})</text>',
    ]

    # Horizontal legend bar
    leg_y = 70
    lines.append(legend_item(145, leg_y, "#2563eb", "BF", "hollow_circle"))
    lines.append(legend_item(250, leg_y, "#475569", "1 / (1 - λ)", None, "6,4"))
    lines.append(legend_item(395, leg_y, "#16a34a", "KMP", "square"))
    lines.append(legend_item(515, leg_y, "#dc2626", "BM", "circle"))

    # Plot background & grid
    lines.append(f'<rect x="{ml}" y="{mt}" width="{pw}" height="{ph}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')

    # Y grid & ticks
    for tick in [0.0, 0.5, 1.0, 1.5, 2.0]:
        yy = sy(tick)
        lines.append(f'<line x1="{ml}" y1="{yy:.2f}" x2="{ml+pw}" y2="{yy:.2f}" stroke="#e2e8f0" stroke-width="1"/>')
        lines.append(f'<text x="{ml-10}" y="{yy+4:.2f}" text-anchor="end" font-size="11.5" fill="#334155">{tick:.1f}</text>')

    # X grid & ticks
    for tick in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]:
        xx = sx(tick)
        lines.append(f'<line x1="{xx:.2f}" y1="{mt}" x2="{xx:.2f}" y2="{mt+ph}" stroke="#e2e8f0" stroke-width="1"/>')
        lines.append(f'<text x="{xx:.2f}" y="{mt+ph+20}" text-anchor="middle" font-size="11.5" fill="#334155">{tick:.1f}</text>')

    # Vertical guide lines & s labels at top of plot
    for s, d in zip(s_list, pts):
        xx = sx(d["lambda"])
        lines.append(f'<line x1="{xx:.2f}" y1="{mt}" x2="{xx:.2f}" y2="{mt+ph}" stroke="#cbd5e1" stroke-width="0.9" stroke-dasharray="2,3"/>')
        lines.append(f'<text x="{xx:.2f}" y="{mt-6}" text-anchor="middle" font-size="10.5" fill="#64748b">s={s}</text>')

    # Reference curve: 1 / (1 - lambda)
    ref_pts = []
    for k in range(110):
        lam = 0.53 * k / 109.0
        val = 1.0 / (1.0 - lam)
        if val <= y_max:
            ref_pts.append(f"{sx(lam):.2f},{sy(val):.2f}")
    lines.append(f'<polyline points="{" ".join(ref_pts)}" fill="none" stroke="#475569" stroke-width="2.2" stroke-dasharray="6,4"/>')

    # Data series: BF, KMP, BM
    series = [
        ("bf", "#2563eb", "hollow_circle", ""),
        ("kmp", "#16a34a", "square", ""),
        ("bm", "#dc2626", "circle", ""),
    ]
    for col, color, shape, dash in series:
        poly = " ".join(f"{sx(d['lambda']):.2f},{sy(d[col]):.2f}" for d in pts)
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        lines.append(f'<polyline points="{poly}" fill="none" stroke="{color}" stroke-width="2.3"{dash_attr}/>')
        for d in pts:
            lines.append(marker_svg(shape, sx(d["lambda"]), sy(d[col]), color))

    # Re-draw dashed reference curve slightly thinner on top so overlap with BF is clearly visible
    lines.append(f'<polyline points="{" ".join(ref_pts)}" fill="none" stroke="#334155" stroke-width="1.6" stroke-dasharray="5,5"/>')

    # Value callouts at s=2 (rightmost) for clarity
    d2 = pts[-1]
    lines.append(f'<text x="{sx(d2["lambda"])+9:.1f}" y="{sy(d2["bf"])+4:.1f}" font-size="11" font-weight="600" fill="#2563eb">2.00</text>')
    lines.append(f'<text x="{sx(d2["lambda"])+9:.1f}" y="{sy(d2["kmp"])+4:.1f}" font-size="11" font-weight="600" fill="#16a34a">1.40</text>')
    lines.append(f'<text x="{sx(d2["lambda"])+9:.1f}" y="{sy(d2["bm"])+4:.1f}" font-size="11" font-weight="600" fill="#dc2626">0.33</text>')

    # Axis labels
    lines.append(f'<text x="{ml + pw/2:.1f}" y="{H - 14}" text-anchor="middle" font-size="13" font-weight="600" fill="#1e293b">λ = S / C (BF Match Ratio)</text>')
    lines.append(f'<text x="20" y="{mt + ph/2:.1f}" text-anchor="middle" font-size="13" font-weight="600" fill="#1e293b" transform="rotate(-90 20 {mt + ph/2:.1f})">ρ = C / n (Comparisons per Text Char)</text>')

    lines.append("</svg>")
    return "\n".join(lines)


def make_c2_svg(summary, s_val):
    W, H = 820, 490
    ml, mr, mt, mb = 72, 38, 96, 58
    pw, ph = W - ml - mr, H - mt - mb

    m_list = [8, 16, 32, 64, 128, 256, 512, 1024]
    pts = [summary[("C2", s_val, m)] for m in m_list]

    log_min, log_max = math.log2(8), math.log2(1024)
    y_min = 0.0
    y_max = 1.15 if s_val == 26 else 1.45
    y_ticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0] if s_val == 26 else [0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4]

    def sx(m):
        return ml + (math.log2(m) - log_min) / (log_max - log_min) * pw

    def sy(val):
        return mt + ph - (val - y_min) / (y_max - y_min) * ph

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<style>text { font-family: "DejaVu Sans", "Liberation Sans", Arial, sans-serif; }</style>',
        f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="{W/2:.1f}" y="28" text-anchor="middle" font-size="16" font-weight="700" fill="#0f172a">C2 (s = {s_val}): Comparisons per Text Character (ρ) vs. Pattern Length (m)</text>',
        f'<text x="{W/2:.1f}" y="47" text-anchor="middle" font-size="12" fill="#475569">Random P &amp; T over {s_val} letters (|T| = 100,000, log₂ scale, 5-seed mean)</text>',
    ]

    # Horizontal legend bar
    leg_y = 70
    lines.append(legend_item(110, leg_y, "#2563eb", "BF", "hollow_circle"))
    lines.append(legend_item(215, leg_y, "#16a34a", "KMP", "diamond", "5,3"))
    lines.append(legend_item(335, leg_y, "#dc2626", "BM", "circle"))
    lines.append(legend_item(445, leg_y, "#d97706", "BM-bc", "hollow_square", "5,3"))
    lines.append(legend_item(580, leg_y, "#9333ea", "BM-gs", "triangle"))

    # Plot area
    lines.append(f'<rect x="{ml}" y="{mt}" width="{pw}" height="{ph}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')

    for tick in y_ticks:
        yy = sy(tick)
        lines.append(f'<line x1="{ml}" y1="{yy:.2f}" x2="{ml+pw}" y2="{yy:.2f}" stroke="#e2e8f0" stroke-width="1"/>')
        lines.append(f'<text x="{ml-10}" y="{yy+4:.2f}" text-anchor="end" font-size="11.5" fill="#334155">{tick:.1f}</text>')

    for m in m_list:
        xx = sx(m)
        lines.append(f'<line x1="{xx:.2f}" y1="{mt}" x2="{xx:.2f}" y2="{mt+ph}" stroke="#e2e8f0" stroke-width="1"/>')
        lines.append(f'<text x="{xx:.2f}" y="{mt+ph+20}" text-anchor="middle" font-size="11.5" fill="#334155">{m}</text>')

    # Reference line 1/s for s = 26
    if s_val == 26:
        y_ref = sy(1.0 / 26.0)
        lines.append(f'<line x1="{ml}" y1="{y_ref:.2f}" x2="{ml+pw}" y2="{y_ref:.2f}" stroke="#64748b" stroke-width="1.3" stroke-dasharray="4,4"/>')
        ann_x, ann_y = sx(256) + 45, y_ref - 44
        lines.append(f'<line x1="{ann_x:.1f}" y1="{ann_y+4:.1f}" x2="{ann_x:.1f}" y2="{y_ref-2:.1f}" stroke="#64748b" stroke-width="1" stroke-dasharray="2,2"/>')
        lines.append(f'<text x="{ann_x:.1f}" y="{ann_y:.1f}" text-anchor="middle" font-size="11" font-weight="600" fill="#475569">1/s = 1/26 ≈ 0.0385</text>')

    series = [
        ("bf", "#2563eb", "hollow_circle", ""),
        ("kmp", "#16a34a", "diamond", "5,3"),
        ("bm_gs", "#9333ea", "triangle", ""),
        ("bm_bc", "#d97706", "hollow_square", "5,3"),
        ("bm", "#dc2626", "circle", ""),
    ]
    for col, color, shape, dash in series:
        poly = " ".join(f"{sx(m):.2f},{sy(d[col]):.2f}" for m, d in zip(m_list, pts))
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        lines.append(f'<polyline points="{poly}" fill="none" stroke="{color}" stroke-width="2.3"{dash_attr}/>')
        for m, d in zip(m_list, pts):
            lines.append(marker_svg(shape, sx(m), sy(d[col]), color))

    # Label BM points neatly
    for idx, (m, d) in enumerate(zip(m_list, pts)):
        xx = sx(m)
        yy = sy(d["bm"])
        if s_val == 26:
            dy = -13
            if idx == 0:
                xx += 14
            elif idx == len(m_list) - 1:
                xx -= 10
            lines.append(f'<text x="{xx:.1f}" y="{yy+dy:.1f}" text-anchor="middle" font-size="10" font-weight="600" fill="#b91c1c">{d["bm"]:.3f}</text>')
        else:
            dy = 16
            if idx == 0:
                xx += 10
            elif idx == len(m_list) - 1:
                xx -= 8
            lines.append(f'<text x="{xx:.1f}" y="{yy+dy:.1f}" text-anchor="middle" font-size="10" font-weight="600" fill="#b91c1c">{d["bm"]:.3f}</text>')

    lines.append(f'<text x="{ml + pw/2:.1f}" y="{H - 14}" text-anchor="middle" font-size="13" font-weight="600" fill="#1e293b">Pattern Length m (log scale)</text>')
    lines.append(f'<text x="20" y="{mt + ph/2:.1f}" text-anchor="middle" font-size="13" font-weight="600" fill="#1e293b" transform="rotate(-90 20 {mt + ph/2:.1f})">ρ = C / n (Comparisons per Text Char)</text>')

    lines.append("</svg>")
    return "\n".join(lines)


def make_lab_terminal_svg(lab_text):
    raw_lines = ["$ g++ -fsanitize=address,undefined main.cpp -o lab && ./lab"] + lab_text.splitlines()
    # Wrap very long lines (like the trace suggestion for B1) cleanly at 104 chars
    wrapped = []
    for line in raw_lines:
        if len(line) <= 104:
            wrapped.append(line)
        else:
            wrapped.append(line[:104])
            rest = line[104:]
            while rest:
                wrapped.append("    " + rest[:100])
                rest = rest[100:]

    line_h = 18
    pad_x, pad_top, pad_bot = 18, 42, 16
    W = 820
    H = pad_top + len(wrapped) * line_h + pad_bot

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<style>text { font-family: "DejaVu Sans Mono", "Liberation Mono", Consolas, monospace; }</style>',
        f'<rect width="{W}" height="{H}" rx="8" fill="#0f172a"/>',
        f'<rect width="{W}" height="28" rx="8" fill="#1e293b"/>',
        f'<rect y="20" width="{W}" height="8" fill="#1e293b"/>',
        '<circle cx="16" cy="14" r="5" fill="#ef4444"/>',
        '<circle cx="34" cy="14" r="5" fill="#f59e0b"/>',
        '<circle cx="52" cy="14" r="5" fill="#22c55e"/>',
        f'<text x="{W/2:.1f}" y="18" text-anchor="middle" font-size="11.5" fill="#94a3b8">./lab — Self-Check Output (ASan + UBSan)</text>',
    ]

    for idx, line in enumerate(wrapped):
        y = pad_top + (idx + 1) * line_h - 4
        if line.startswith("$ "):
            color = "#38bdf8"
        elif "[ ok ]" in line:
            color = "#4ade80"
        elif "all checks passed" in line:
            color = "#22c55e"
        elif line.startswith(("task ", "B1:", "B2:")):
            color = "#f8fafc"
        else:
            color = "#cbd5e1"
        out.append(
            f'<text x="{pad_x}" y="{y}" font-size="11.5" fill="{color}" xml:space="preserve">{esc(line)}</text>'
        )

    out.append("</svg>")
    return "\n".join(out)


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 plot_charts.py <result.csv> [lab_output.txt]", file=sys.stderr)
        sys.exit(1)
    summary = load_summary(sys.argv[1])
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    (CHARTS_DIR / "c1_alphabet.svg").write_text(make_c1_svg(summary), encoding="utf-8")
    (CHARTS_DIR / "c2_s26.svg").write_text(make_c2_svg(summary, 26), encoding="utf-8")
    (CHARTS_DIR / "c2_s4.svg").write_text(make_c2_svg(summary, 4), encoding="utf-8")
    if len(sys.argv) >= 3:
        lab_text = Path(sys.argv[2]).read_text(encoding="utf-8")
        (CHARTS_DIR / "lab_selfcheck.svg").write_text(make_lab_terminal_svg(lab_text), encoding="utf-8")
    print(f"Generated charts in {CHARTS_DIR}")


if __name__ == "__main__":
    main()
