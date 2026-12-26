# -*- coding: utf-8 -*-
"""Generate all six revised manuscript figures from the verified JSON results."""
from pathlib import Path
import json
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, FancyArrowPatch
import numpy as np

BASE = Path(__file__).resolve().parent
OUT = BASE / "journal_revision_figures"
OUT.mkdir(exist_ok=True)
with (BASE / "journal_revision_results" / "results.json").open(encoding="utf-8") as f:
    DATA = json.load(f)

NAVY = "#17365D"
BLUE = "#2F75B5"
LIGHT_BLUE = "#DCEAF7"
ORANGE = "#C55A11"
LIGHT_ORANGE = "#FCE4D6"
GREEN = "#548235"
LIGHT_GREEN = "#E2F0D9"
RED = "#A61C2D"
LIGHT_RED = "#F8D7DC"
GRAY = "#595959"
LIGHT_GRAY = "#F2F2F2"
PURPLE = "#7030A0"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10.5,
    "axes.titlesize": 12, "axes.labelsize": 11,
    "text.color": "#000000", "axes.labelcolor": "#000000",
    "axes.titlecolor": "#000000", "axes.edgecolor": "#000000",
    "xtick.color": "#000000", "ytick.color": "#000000",
    "legend.labelcolor": "#000000", "pdf.fonttype": 42,
    "figure.facecolor": "white", "savefig.facecolor": "white",
})


def protocol(n, eps, p=1.0, scenario="full", failure=0.0):
    return next(r for r in DATA["protocol"] if r["n"] == n and r["eps"] == eps
                and r["p"] == p and r["scenario"] == scenario
                and r["failure_rate"] == failure)


def serial(n, eps):
    return next(r for r in DATA["serial"] if r["n"] == n and r["eps"] == eps)


def canvas(width, height):
    fig, ax = plt.subplots(figsize=(width, height))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    return fig, ax


def box(ax, cx, cy, w, h, text, fc="#FFFFFF", ec="#000000", fs=10.5,
        rounded=True, lw=1.8):
    """Black-and-white process box; color arguments are intentionally ignored."""
    if rounded:
        patch = FancyBboxPatch((cx-w/2, cy-h/2), w, h,
                               boxstyle="round,pad=0.35,rounding_size=1.3",
                               facecolor="#FFFFFF", edgecolor="#000000", linewidth=lw)
    else:
        patch = FancyBboxPatch((cx-w/2, cy-h/2), w, h,
                               boxstyle="square,pad=0.0", facecolor="#FFFFFF",
                               edgecolor="#000000", linewidth=lw)
    ax.add_patch(patch)
    ax.text(cx, cy, text, ha="center", va="center", color="#000000",
            fontsize=fs, fontweight="bold", linespacing=1.3)
    return patch


def diamond(ax, cx, cy, w, h, text, fc="#FFFFFF", ec="#000000", fs=10):
    p = Polygon([(cx, cy+h/2), (cx+w/2, cy), (cx, cy-h/2), (cx-w/2, cy)],
                closed=True, facecolor="#FFFFFF", edgecolor="#000000", linewidth=1.8)
    ax.add_patch(p)
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs,
            color="#000000", fontweight="bold", linespacing=1.25)
    return p


def arrow(ax, start, end, color="#000000", lw=1.8, connection="arc3",
          label=None, label_pos=None, label_color="#000000", mutation=15):
    a = FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=mutation,
                        linewidth=lw, color="#000000", shrinkA=0, shrinkB=0,
                        connectionstyle=connection, zorder=2)
    ax.add_patch(a)
    if label:
        x, y = label_pos if label_pos else ((start[0]+end[0])/2, (start[1]+end[1])/2)
        ax.text(x, y, label, fontsize=9.5, color="#000000",
                ha="center", va="center", backgroundcolor="white", zorder=4)
    return a


def poly_arrow(ax, points, color="#000000", lw=1.8, label=None,
               label_pos=None, mutation=15):
    """Exact orthogonal black polyline with one terminal arrowhead."""
    for p, q in zip(points[:-2], points[1:-1]):
        ax.plot([p[0], q[0]], [p[1], q[1]], color="#000000", linewidth=lw, zorder=2)
    arrow(ax, points[-2], points[-1], color="#000000", lw=lw,
          connection="arc3", mutation=mutation)
    if label:
        ax.text(*label_pos, label, fontsize=9.2, color="#000000",
                ha="center", va="center", backgroundcolor="white", zorder=4)


def save(fig, name):
    """Save a 300-dpi PNG for review and an editable vector PDF for submission."""
    png = OUT / name
    pdf = OUT / (Path(name).stem + ".pdf")
    fig.savefig(png, dpi=300, bbox_inches="tight", pad_inches=0.16)
    fig.savefig(pdf, format="pdf", bbox_inches="tight", pad_inches=0.16)
    plt.close(fig)
    print("saved", png)
    print("saved", pdf)


def fig1():
    fig, ax = canvas(14.2, 6.4)
    box(ax, 7, 72, 12, 15, "S0\nReceive MAS", fs=10.5)
    box(ax, 25, 72, 18, 15, "S1  Validate\nheader fields", fs=10.2)
    diamond(ax, 47, 72, 17, 20, "Duplicate\nkey?", fs=9.8)
    box(ax, 79, 72, 28, 15, "Discard duplicate\n(no forwarding / ACK)", fs=9.8)
    box(ax, 58, 31, 25, 15, "S2  Cache fragment\n(s_id, msg_id, frag_id)", fs=9.3)
    diamond(ax, 31, 31, 19, 20, "All fragments\nreceived?", fs=9.3)
    box(ax, 9, 31, 17, 15, "S3  Verify digest\nMessage ready", fs=9.0)
    box(ax, 86, 31, 24, 15, "S4  Await next fragment\n(event restarts S0)", fs=8.9)
    # Keep the lower-left module fully inside the canvas with clear text padding.
    box(ax, 10, 8, 18, 10, "Schedule G / A\nbehavior", fs=9.0)

    arrow(ax, (13,72), (16,72))
    arrow(ax, (34,72), (38.5,72))
    arrow(ax, (55.5,72), (65,72), label="yes", label_pos=(60.5,76))
    poly_arrow(ax, [(47,62), (47,52), (58,52), (58,38.5)],
               label="no", label_pos=(51.5,52))
    arrow(ax, (45.5,31), (40.5,31))
    arrow(ax, (21.5,31), (17.5,31), label="yes", label_pos=(18.5,42))
    arrow(ax, (9,23.5), (9,13))
    arrow(ax, (70.5,31), (74,31))
    # The negative branch uses a separate lower channel and enters S4 from below.
    poly_arrow(ax, [(31,21), (31,16), (86,16), (86,23.5)],
               label="no", label_pos=(36,16))
    ax.text(50, 95, "Broadcast key: (s_id, msg_id)   •   Fragment key: (s_id, msg_id, frag_id)",
            ha="center", va="center", fontsize=10.8, color="#000000", fontweight="bold")
    ax.text(50, 88.5, "frag_total ∈ [1, 255]  •  4-byte message digest  •  no multi-recipient target list",
            ha="center", va="center", fontsize=9.8, color="#000000")
    save(fig, "fig1_state.png")


def fig2():
    fig, ax = canvas(13.2, 7.9)
    ax.text(50, 95, "Fixed alternating schedule followed by bounded residual recovery",
            ha="center", fontsize=13, color="#000000", fontweight="bold")
    # Timeline backbone
    xs = [8, 20, 32, 44, 57, 69, 81, 92]
    labels = ["G₁", "A₁", "G₂", "A₂", "G_Rg", "A_Rg", "A drain", "ARR"]
    labels[4], labels[5] = "G$_{R_g}$", "A$_{R_g}$"
    fills = [LIGHT_BLUE, LIGHT_ORANGE, LIGHT_BLUE, LIGHT_ORANGE,
             LIGHT_BLUE, LIGHT_ORANGE, "#FFF2CC", LIGHT_RED]
    ecs = [BLUE, ORANGE, BLUE, ORANGE, BLUE, ORANGE, "#BF9000", RED]
    for x, lab, fc, ec in zip(xs, labels, fills, ecs):
        box(ax, x, 73, 9.5, 12, lab, fc, ec, 12)
    for a, b in zip(xs[:-1], xs[1:]):
        arrow(ax, (a+4.75,73), (b-4.75,73), mutation=13)
    ax.text(8, 82, "r = 1", ha="center", fontsize=9.5, color="#000000")
    ax.text(50, 63, "All rounds are Δ = 60 s; G = forwarding, A = acknowledgment",
            ha="center", fontsize=10.5, color="#000000")

    # Color-coded role descriptions; no long inter-module arrows are needed.
    box(ax, 26, 43, 42, 23,
        "RRF gossip: R_g = ⌈3 log₂ n⌉\nEach informed terminal forwards\nwith probability p to one random peer",
        LIGHT_BLUE, BLUE, 9.6)
    box(ax, 74, 43, 42, 23,
        "Bounded acknowledgment: K = 3\nOne ACK per informed non-originator\nper A round; no ACK-of-ACK",
        LIGHT_ORANGE, ORANGE, 9.6)
    box(ax, 26, 16, 42, 15,
        "ACK drain: K − 1 extra A rounds\nLast-round recipients complete\nall K attempts",
        fs=9.3)
    box(ax, 74, 16, 42, 15,
        "ARR: at most L = 10 passes\nOne direct message → one target per slot\nStop at U = ∅ or report residual U",
        fs=9.3)
    ax.text(50, 4, "Token invariant: at most one uplink transmission per terminal in any G or A round",
            ha="center", fontsize=10.5, color="#000000", fontweight="bold")
    save(fig, "fig2_framework.png")


def fig3():
    fig, ax = canvas(11.2, 13.2)
    cx = 42
    box(ax, cx, 95, 38, 6, "Start: s creates MAS for M", fs=9.5)
    box(ax, cx, 85, 44, 7, "Initialize r = 1 and AckSet = {s}\nCreate fragment / duplicate cache", fs=9.0)
    box(ax, cx, 74, 44, 7, "G: forward with probability p\nto one random peer", fs=9.2)
    box(ax, cx, 63, 44, 7, "A: send the next blind ACK\n(at most K attempts)", fs=9.2)
    diamond(ax, cx, 51, 32, 10, "r = R_g?", fs=9.6)
    box(ax, cx, 38.5, 44, 7, "Drain K − 1 A rounds\nCompute residual U from AckSet", fs=9.0)
    diamond(ax, cx, 28, 30, 10, "U = ∅?", fs=9.6)
    box(ax, 82, 28, 30, 8, "Terminate\nU is empty", fs=9.2)
    box(ax, cx, 15, 46, 8, "ARR: direct-unicast M to each v ∈ U\nOne recipient per slot; collect ACKs", fs=8.8)
    diamond(ax, cx, 5.5, 44, 7, "U = ∅ or L passes?", fs=8.7)
    box(ax, 82, 5.5, 30, 7, "Terminate; report U\nNonempty U ≠ success", fs=8.3)

    arrow(ax, (cx,92), (cx,88.5))
    arrow(ax, (cx,81.5), (cx,77.5))
    arrow(ax, (cx,70.5), (cx,66.5))
    arrow(ax, (cx,59.5), (cx,56))
    arrow(ax, (cx,46), (cx,42), label="yes", label_pos=(46,44))
    arrow(ax, (cx,35), (cx,33))
    arrow(ax, (57,28), (67,28), label="yes", label_pos=(62,31))
    arrow(ax, (cx,23), (cx,19), label="no", label_pos=(46,21))
    arrow(ax, (cx,11), (cx,9))
    arrow(ax, (64,5.5), (67,5.5), label="yes", label_pos=(65.5,9))
    # Outer left channels keep both backward flows separate from the main flow.
    poly_arrow(ax, [(26,51), (13,51), (13,74), (20,74)],
               label="no: r ← r + 1", label_pos=(11,62))
    poly_arrow(ax, [(20,5.5), (14,5.5), (14,15), (19,15)],
               label="no: next pass", label_pos=(11,10.5))
    save(fig, "fig3_flow.png")


def style_axis(ax):
    ax.grid(True, which="major", color="#D9E2F3", linewidth=0.8)
    ax.grid(True, which="minor", color="#EEEEEE", linewidth=0.45)
    ax.set_axisbelow(True)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)


def fig4():
    ns = [50,100,200,500,1000]
    eps = 0.05
    fig, ax = plt.subplots(figsize=(9.8,5.7))
    series = [
        ([serial(n,eps)["makespan_min_mean"] for n in ns], "Serial unicast", RED, "o"),
        ([protocol(n,eps,1.0)["makespan_min_mean"] for n in ns], "MAS-RRF-ARR, p = 1.0", BLUE, "s"),
        ([protocol(n,eps,0.6)["makespan_min_mean"] for n in ns], "MAS-RRF-ARR, p = 0.6", GREEN, "^"),
    ]
    for ys, lab, col, marker in series:
        ax.plot(ns, ys, label=lab, color=col, marker=marker, linewidth=2.2,
                markersize=6.5)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_xlabel("Number of terminals, n")
    ax.set_ylabel("Mean makespan (min, logarithmic scale)")
    ax.legend(frameon=False, loc="upper left")
    style_axis(ax)
    ax.text(0.99, 0.03, "ε = 0.05; 200 repetitions per point; K = 3, L = 10",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=9, color="#000000")
    fig.tight_layout()
    save(fig, "fig4_makespan.png")


def fig5():
    ns = [50,100,200,500,1000]
    fig, ax = plt.subplots(figsize=(9.8,5.7))
    for eps, col, marker in [(0.05, BLUE, "s"), (0.20, ORANGE, "o")]:
        speedups = [serial(n,eps)["makespan_min_mean"] /
                    protocol(n,eps,1.0)["makespan_min_mean"] for n in ns]
        ax.plot(ns, speedups, color=col, marker=marker, linewidth=2.2,
                markersize=6.5, label=f"ε = {eps:.2f}")
        for n, sp in zip(ns, speedups):
            ax.annotate(f"{sp:.1f}×", (n,sp), textcoords="offset points",
                        xytext=(0,8 if eps == 0.20 else -16), ha="center",
                        fontsize=8.5, color="#000000")
    ax.set_xticks(ns)
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Number of terminals, n")
    ax.set_ylabel("Observed makespan speedup over serial unicast")
    ax.legend(frameon=False, loc="upper left")
    style_axis(ax)
    ax.text(0.99, 0.03, "Ratios of independently simulated means; p = 1.0",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=9, color="#000000")
    fig.tight_layout()
    save(fig, "fig5_speedup.png")


def fig6():
    ns = [50,100,200,500,1000]
    eps = 0.05
    fig, (ax1, ax2) = plt.subplots(1,2,figsize=(12.2,5.4))
    for p, col, marker in [(1.0, BLUE, "s"), (0.6, GREEN, "^")]:
        ax1.plot(ns, [protocol(n,eps,p)["mean_tx_per_node_mean"] for n in ns],
                 color=col, marker=marker, linewidth=2.1, markersize=6,
                 label=f"Protocol mean, p = {p:.1f}")
    ax1.plot(ns, [serial(n,eps)["mean_tx_per_node_mean"] for n in ns],
             color=RED, marker="o", linewidth=2.1, markersize=6,
             label="Serial mean")
    ax1.set_xticks(ns)
    ax1.set_xlabel("Number of terminals, n")
    ax1.set_ylabel("Mean transmissions per node")
    ax1.legend(frameon=False, fontsize=9, loc="upper left")
    ax1.set_title("(a) Aggregate transmission cost")
    style_axis(ax1)

    ax2.plot(ns, [protocol(n,eps,1.0)["max_tx_any_node_mean"] for n in ns],
             color=BLUE, marker="s", linewidth=2.1, markersize=6,
             label="Protocol: mean of per-run maximum")
    ax2.plot(ns, [serial(n,eps)["max_tx_any_node_mean"] for n in ns],
             color=RED, marker="o", linewidth=2.1, markersize=6,
             label="Serial: originator load")
    ax2.set_yscale("log")
    ax2.set_xticks(ns)
    ax2.set_xlabel("Number of terminals, n")
    ax2.set_ylabel("Maximum node transmissions (log scale)")
    ax2.legend(frameon=False, fontsize=9, loc="upper left")
    ax2.set_title("(b) Hot-spot load is reported explicitly")
    style_axis(ax2)
    fig.text(0.99, 0.01, "ε = 0.05; data messages and ACKs are both counted",
             ha="right", fontsize=9, color="#000000")
    fig.tight_layout(rect=(0,0.04,1,1))
    save(fig, "fig6_energy.png")


if __name__ == "__main__":
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    fig6()
    print("ALL_REVISED_FIGURES_DONE")
