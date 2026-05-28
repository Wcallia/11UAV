#!/usr/bin/env python3
"""Plot blocker-speed sensitivity for task completion ratio."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev
from typing import Dict, Iterable, List, Sequence

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from mpl_toolkits.axes_grid1.inset_locator import inset_axes


# Modern academic color cycle.
COLOR_CYCLE = [
    "#1A73E8",  # Proposed: Google Blue
    "#80CBC4",  # Baseline 1: Teal
    "#FBC02D",  # Baseline 2: Amber/Gold
    "#9E9E9E",  # Baseline 3: Grey
    "#81D4FA",  # Baseline 4: Light Blue
    "#673AB7",  # Reserved accent: Purple
]

DISPLAY = {
    "mbrcs": "Proposed MBRCS",
    "relay_only": "Relay-only",
    "fixed_uav": "Fixed-UAV",
    "deadline_no_uav": "No-UAV",
    "direct_only": "Direct-only",
}

ORDER = ["mbrcs", "relay_only", "fixed_uav", "deadline_no_uav", "direct_only"]

COLORS = {
    "mbrcs": COLOR_CYCLE[0],
    "relay_only": COLOR_CYCLE[1],
    "fixed_uav": COLOR_CYCLE[2],
    "deadline_no_uav": COLOR_CYCLE[3],
    "direct_only": COLOR_CYCLE[4],
}

MARKERS = {
    "mbrcs": "o",
    "relay_only": "s",
    "fixed_uav": "^",
    "deadline_no_uav": "D",
    "direct_only": "x",
}


def configure_style() -> None:
    # Academic base style; fall back cleanly if SciencePlots is unavailable.
    try:
        import scienceplots  # noqa: F401

        plt.style.use(["science", "ieee"])
    except ImportError:
        plt.style.use("default")

    plt.rcParams["axes.prop_cycle"] = plt.cycler(color=COLOR_CYCLE)
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
            "font.size": 9,
            "axes.labelsize": 9,
            "axes.labelweight": "medium",
            "axes.linewidth": 0.75,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "lines.linewidth": 1.5,
            "lines.markersize": 5.0,
            "lines.markeredgewidth": 0.8,
            "errorbar.capsize": 2.0,
            "grid.color": "0.95",
            "grid.linestyle": ":",
            "grid.linewidth": 0.55,
            "legend.frameon": False,
            "legend.fontsize": 8,
            "legend.labelspacing": 0.3,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.dpi": 600,
        }
    )


def read_rows(path: Path) -> List[Dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def summarize(rows: Iterable[Dict[str, str]]) -> List[Dict[str, float | str]]:
    grouped: Dict[tuple[str, float], List[float]] = defaultdict(list)
    for row in rows:
        grouped[(row["method"], float(row["blocker_speed"]))].append(100.0 * float(row["tcr"]))

    out: List[Dict[str, float | str]] = []
    for (method, speed), values in grouped.items():
        out.append(
            {
                "method": method,
                "blocker_speed": speed,
                "tcr_mean": mean(values),
                "tcr_std": stdev(values) if len(values) > 1 else 0.0,
            }
        )
    return sorted(out, key=lambda item: (ORDER.index(str(item["method"])), float(item["blocker_speed"])))


def method_rows(summary: Sequence[Dict[str, float | str]], method: str) -> List[Dict[str, float | str]]:
    return [row for row in summary if row["method"] == method]


def plot_speed_tcr(summary: Sequence[Dict[str, float | str]], output: Path) -> None:
    configure_style()
    fig, ax = plt.subplots(figsize=(3.55, 2.70))

    for method in ORDER:
        rows = method_rows(summary, method)
        x = [float(row["blocker_speed"]) for row in rows]
        y = [float(row["tcr_mean"]) for row in rows]
        yerr = [float(row["tcr_std"]) for row in rows]
        is_proposed = method == "mbrcs"
        ax.errorbar(
            x,
            y,
            yerr=yerr,
            color=COLORS[method],
            marker=MARKERS[method],
            linewidth=2.25 if is_proposed else 1.35,
            markersize=5.5 if is_proposed else 4.2,
            markeredgecolor="white" if method != "direct_only" else COLORS[method],
            markeredgewidth=0.8,
            markerfacecolor=COLORS[method],
            capsize=2.0,
            elinewidth=0.8 if is_proposed else 0.6,
            alpha=1.0 if is_proposed else 0.88,
            label=DISPLAY[method],
            zorder=5 if is_proposed else 3,
        )

    ax.set_xlabel("Mobile-blocker speed (m/s)")
    ax.set_ylabel("Task completion ratio (%)")
    ax.set_xlim(0.35, 3.15)
    ax.set_ylim(60, 101)
    ax.set_yticks([60, 70, 80, 90, 100])
    ax.grid(True, alpha=1.0)
    ax.add_patch(Rectangle((0.45, 94.0), 2.6, 6.35, fill=False, ec="#bdbdbd", lw=0.7, alpha=0.85))
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 1.18),
        ncol=3,
        fontsize=7.0,
        handlelength=1.55,
        columnspacing=0.65,
        borderpad=0.12,
        labelspacing=0.18,
    )

    inset = inset_axes(ax, width="49%", height="38%", loc="lower right", borderpad=0.7)
    for method in ORDER[:-1]:
        rows = method_rows(summary, method)
        x = [float(row["blocker_speed"]) for row in rows]
        y = [float(row["tcr_mean"]) for row in rows]
        is_proposed = method == "mbrcs"
        inset.plot(
            x,
            y,
            color=COLORS[method],
            marker=MARKERS[method],
            linewidth=1.9 if is_proposed else 1.05,
            markersize=3.9 if is_proposed else 3.0,
            markeredgecolor="white" if method != "direct_only" else COLORS[method],
            markeredgewidth=0.65,
            markerfacecolor=COLORS[method],
            alpha=1.0 if is_proposed else 0.88,
            zorder=5 if is_proposed else 3,
        )
    inset.set_xlim(0.45, 3.05)
    inset.set_ylim(94.0, 100.35)
    inset.set_xticks([0.5, 1.5, 2.5])
    inset.set_yticks([94, 96, 98, 100])
    inset.tick_params(axis="both", labelsize=6.0, pad=0.8)
    inset.grid(True, alpha=1.0)
    for spine in inset.spines.values():
        spine.set_edgecolor("#9e9e9e")
        spine.set_linewidth(0.75)
    fig.subplots_adjust(left=0.145, right=0.985, bottom=0.155, top=0.80)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=600, bbox_inches="tight")
    fig.savefig(output.with_suffix(".pdf"), bbox_inches="tight")
    fig.savefig(output.with_suffix(".svg"), bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Plot TCR under different mobile-blocker speeds.")
    parser.add_argument("--input", default="experiments/results/speed_sweep.csv")
    parser.add_argument("--output", default="experiments/results/fig4_speed_tcr.png")
    args = parser.parse_args()

    summary = summarize(read_rows(Path(args.input)))
    plot_speed_tcr(summary, Path(args.output))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
