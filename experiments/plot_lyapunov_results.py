#!/usr/bin/env python3
"""Plot Lyapunov V-sweep figures from MBRCS simulation CSV files."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Dict, Iterable, List

import matplotlib.pyplot as plt


def read_rows(path: Path) -> List[Dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def as_float(row: Dict[str, str], key: str) -> float:
    return float(row[key])


def metric(row: Dict[str, str], key: str) -> float:
    mean_key = f"{key}_mean"
    if mean_key in row:
        return as_float(row, mean_key)
    return as_float(row, key)


def metric_std(row: Dict[str, str], key: str) -> float | None:
    std_key = f"{key}_std"
    if std_key in row and row[std_key] != "":
        return as_float(row, std_key)
    return None


def save_all(fig: plt.Figure, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=300, bbox_inches="tight")
    fig.savefig(output.with_suffix(".pdf"), bbox_inches="tight")


def plot_tradeoff(summary_rows: Iterable[Dict[str, str]], output: Path) -> None:
    rows = sorted(summary_rows, key=lambda row: as_float(row, "lyapunov_v"))
    v = [as_float(row, "lyapunov_v") for row in rows]
    delay = [metric(row, "avg_delay_s") for row in rows]
    energy = [metric(row, "uav_energy_j") for row in rows]
    delay_err = [metric_std(row, "avg_delay_s") for row in rows]
    energy_err = [metric_std(row, "uav_energy_j") for row in rows]
    delay_err = None if any(value is None for value in delay_err) else delay_err
    energy_err = None if any(value is None for value in energy_err) else energy_err

    fig, ax1 = plt.subplots(figsize=(6.2, 3.6))
    ax1.errorbar(
        v,
        delay,
        yerr=delay_err,
        marker="o",
        linewidth=2.2,
        capsize=3.0,
        color="#155e75",
        label="Average delay",
    )
    ax1.set_xscale("log")
    ax1.set_xlabel("Lyapunov control parameter V")
    ax1.set_ylabel("Average task delay (s)", color="#155e75")
    ax1.tick_params(axis="y", labelcolor="#155e75")
    ax1.grid(True, which="both", linestyle="--", linewidth=0.55, alpha=0.35)

    ax2 = ax1.twinx()
    ax2.errorbar(
        v,
        energy,
        yerr=energy_err,
        marker="s",
        linewidth=2.0,
        capsize=3.0,
        color="#b45309",
        label="UAV energy",
    )
    ax2.set_ylabel("UAV energy consumption (J)", color="#7c2d12")
    ax2.tick_params(axis="y", labelcolor="#7c2d12")

    handles1, labels1 = ax1.get_legend_handles_labels()
    handles2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(handles1 + handles2, labels1 + labels2, loc="best", frameon=False)
    fig.tight_layout()
    save_all(fig, output)
    plt.close(fig)


def plot_stability(trace_rows: Iterable[Dict[str, str]], output: Path, v_value: float) -> None:
    by_slot: Dict[int, List[float]] = defaultdict(list)
    for row in trace_rows:
        if abs(as_float(row, "lyapunov_v") - v_value) > 1e-9:
            continue
        by_slot[int(as_float(row, "slot"))].append(as_float(row, "z"))
    slots = sorted(by_slot)
    z_mean = [mean(by_slot[slot]) for slot in slots]
    z_min = [min(by_slot[slot]) for slot in slots]
    z_max = [max(by_slot[slot]) for slot in slots]

    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    ax.plot(slots, z_mean, linewidth=2.1, color="#7c2d12", label=f"Mean Z(t), V={v_value:g}")
    ax.fill_between(slots, z_min, z_max, color="#fed7aa", alpha=0.55, linewidth=0, label="Seed range")
    ax.set_xlabel("Time slot")
    ax.set_ylabel("Virtual energy-deficit queue Z(t)")
    ax.grid(True, linestyle="--", linewidth=0.55, alpha=0.35)
    ax.legend(loc="best", frameon=False)
    fig.tight_layout()
    save_all(fig, output)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Plot Lyapunov stability and V trade-off figures.")
    parser.add_argument("--summary", default="experiments/results/lyapunov_v_sweep_summary.csv")
    parser.add_argument("--trace", default="experiments/results/lyapunov_v_trace.csv")
    parser.add_argument("--tradeoff-out", default="experiments/results/fig5_v_tradeoff.png")
    parser.add_argument("--stability-out", default="experiments/results/fig3_lyapunov_stability.png")
    parser.add_argument("--stability-v", type=float, default=1.0)
    args = parser.parse_args()

    plot_tradeoff(read_rows(Path(args.summary)), Path(args.tradeoff_out))
    plot_stability(read_rows(Path(args.trace)), Path(args.stability_out), args.stability_v)
    print(f"Wrote {args.tradeoff_out} and {args.stability_out}")


if __name__ == "__main__":
    main()
