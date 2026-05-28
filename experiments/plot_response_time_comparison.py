#!/usr/bin/env python3
"""Draw the response-time comparison chart with matplotlib.

The data are transcribed from the provided reference figure.  The script saves
publication-friendly PNG/PDF/SVG files and a source-data CSV for traceability.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

import matplotlib as mpl
import matplotlib.pyplot as plt


X_VALUES = [50, 100, 150, 200, 250, 300]

SERIES: Dict[str, Dict[str, object]] = {
    "TESer": {
        "y": [0.0310, 0.0314, 0.0330, 0.0335, 0.0340, 0.0338],
        "color": "#E5252A",
        "marker": "o",
        "linestyle": "-",
    },
    "D3QNS": {
        "y": [0.0320, 0.0366, 0.0367, 0.0378, 0.0387, 0.0410],
        "color": "#B83E91",
        "marker": "s",
        "linestyle": "--",
    },
    "FTPPOS": {
        "y": [0.0337, 0.0337, 0.0390, 0.0452, 0.0515, 0.0600],
        "color": "#2C3B67",
        "marker": "s",
        "linestyle": "--",
    },
    "DepGS": {
        "y": [0.0520, 0.0570, 0.0585, 0.0645, 0.0725, 0.0670],
        "color": "#E566C9",
        "marker": "s",
        "linestyle": "--",
    },
    "NPPOS": {
        "y": [0.0367, 0.0388, 0.0410, 0.0498, 0.0634, 0.0702],
        "color": "#90958D",
        "marker": "D",
        "linestyle": "-.",
    },
    "EDSP": {
        "y": [0.0320, 0.0350, 0.0410, 0.0410, 0.0583, 0.0788],
        "color": "#1F77B4",
        "marker": "^",
        "linestyle": ":",
    },
    "RAND": {
        "y": [0.0590, 0.0555, 0.0548, 0.0561, 0.0568, 0.0588],
        "color": "#8E60C8",
        "marker": "v",
        "linestyle": "-.",
    },
    "ALLS": {
        "y": [0.0285, 0.0295, 0.0304, 0.0314, 0.0324, 0.0336],
        "color": "#B46049",
        "marker": "p",
        "linestyle": (0, (5, 4)),
    },
}

LEGEND_ORDER = ["TESer", "D3QNS", "FTPPOS", "DepGS", "NPPOS", "EDSP", "RAND", "ALLS"]


def configure_style() -> None:
    mpl.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
            "mathtext.fontset": "dejavuserif",
            "font.size": 12,
            "axes.labelsize": 14,
            "axes.labelweight": "bold",
            "axes.linewidth": 1.0,
            "xtick.labelsize": 12,
            "ytick.labelsize": 12,
            "xtick.major.size": 4.0,
            "ytick.major.size": 4.0,
            "xtick.major.width": 0.9,
            "ytick.major.width": 0.9,
            "lines.linewidth": 1.9,
            "lines.markersize": 7.3,
            "lines.markeredgewidth": 0.95,
            "legend.fontsize": 10,
            "legend.handlelength": 2.2,
            "legend.labelspacing": 0.42,
            "legend.columnspacing": 1.05,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "savefig.facecolor": "white",
            "figure.facecolor": "white",
        }
    )


def source_rows() -> Iterable[Dict[str, object]]:
    for method, cfg in SERIES.items():
        for x, y in zip(X_VALUES, cfg["y"]):
            yield {"terminals": x, "method": method, "response_time_s": y}


def write_source_data(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["terminals", "method", "response_time_s"])
        writer.writeheader()
        writer.writerows(source_rows())


def plot_response_time(output_base: Path, panel_label: str = "(a)", dpi: int = 600) -> List[Path]:
    configure_style()

    fig, ax = plt.subplots(figsize=(7.11, 5.13))
    fig.subplots_adjust(left=0.135, right=0.976, bottom=0.135, top=0.945)

    handles = []
    labels = []
    for name in LEGEND_ORDER:
        cfg = SERIES[name]
        (line,) = ax.plot(
            X_VALUES,
            cfg["y"],
            label=name,
            color=str(cfg["color"]),
            marker=str(cfg["marker"]),
            linestyle=cfg["linestyle"],  # type: ignore[arg-type]
            markerfacecolor=str(cfg["color"]),
            markeredgecolor="white",
            solid_capstyle="round",
            dash_capstyle="round",
            zorder=3,
        )
        handles.append(line)
        labels.append(name)

    ax.set_xlim(37.5, 312.5)
    ax.set_ylim(0.026, 0.0813)
    ax.set_xticks(X_VALUES)
    ax.set_yticks([0.03, 0.04, 0.05, 0.06, 0.07, 0.08])
    ax.set_ylabel("Response time (s)")

    ax.grid(True, which="major", axis="both", color="#D9DDE2", linestyle="--", linewidth=0.8, alpha=0.72)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", direction="out", pad=5)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("black")
        spine.set_linewidth(1.0)

    legend = ax.legend(
        handles,
        labels,
        ncol=2,
        loc="upper left",
        frameon=True,
        fancybox=False,
        framealpha=1.0,
        borderpad=0.40,
        handletextpad=0.55,
        bbox_to_anchor=(0.012, 0.988),
        borderaxespad=0.0,
    )
    legend.get_frame().set_facecolor("white")
    legend.get_frame().set_edgecolor("#555555")
    legend.get_frame().set_linewidth(0.95)

    if panel_label:
        fig.text(0.555, 0.045, panel_label, ha="center", va="center", fontsize=13, fontweight="bold")

    output_base.parent.mkdir(parents=True, exist_ok=True)
    png = output_base.with_suffix(".png")
    pdf = output_base.with_suffix(".pdf")
    svg = output_base.with_suffix(".svg")
    fig.savefig(png, dpi=dpi)
    fig.savefig(pdf)
    fig.savefig(svg)
    plt.close(fig)
    return [png, pdf, svg]


def main() -> None:
    parser = argparse.ArgumentParser(description="Plot the response-time comparison figure.")
    parser.add_argument("--output-base", default="experiments/results/fig_response_time_comparison")
    parser.add_argument("--source-out", default="experiments/results/response_time_comparison_source.csv")
    parser.add_argument("--panel-label", default="(a)")
    parser.add_argument("--dpi", type=int, default=600)
    args = parser.parse_args()

    output_base = Path(args.output_base)
    source_out = Path(args.source_out)
    saved = plot_response_time(output_base, panel_label=args.panel_label, dpi=args.dpi)
    write_source_data(source_out)
    print("Wrote:")
    for path in saved:
        print(f"  {path}")
    print(f"  {source_out}")


if __name__ == "__main__":
    main()
