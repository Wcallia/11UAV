#!/usr/bin/env python3
"""Run reviewer-oriented experiment additions for the MBRCS manuscript.

The script keeps the simulation settings aligned with the manuscript and
generates raw CSV files, mean/std summaries, and robustness figures.
"""

from __future__ import annotations

import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev
from typing import Dict, Iterable, List, Sequence, Tuple

import matplotlib.pyplot as plt

from mbrcs_sim import Config, simulate


RESULTS = Path("experiments/results")

DISPLAY = {
    "mbrcs": "Proposed MBRCS",
    "uav_relay_greedy": "Greedy-UAV",
    "relay_only": "Relay-only",
    "fixed_uav": "Fixed-UAV",
    "deadline_no_uav": "No-UAV",
    "direct_only": "Direct-only",
}

COLORS = {
    "mbrcs": "#155e75",
    "uav_relay_greedy": "#7c3aed",
    "relay_only": "#b45309",
    "fixed_uav": "#64748b",
    "deadline_no_uav": "#166534",
    "direct_only": "#991b1b",
}

MARKERS = {
    "mbrcs": "o",
    "uav_relay_greedy": "D",
    "relay_only": "s",
    "fixed_uav": "^",
    "deadline_no_uav": "v",
    "direct_only": "x",
}


def base_config(seed: int, **overrides: float | int) -> Config:
    params = dict(
        area_x=50.0,
        area_y=50.0,
        slots=500,
        terminals=40,
        gateways=4,
        blockers=5,
        blocker_speed=1.2,
        blocker_radius=5.0,
        task_prob=0.25,
        task_data_min_mbit=10.0,
        task_data_max_mbit=60.0,
        task_cycles_min_g=1.0,
        task_cycles_max_g=2.0,
        task_deadline_min_s=4.0,
        task_deadline_max_s=8.0,
        local_cpu_min_ghz=0.25,
        local_cpu_max_ghz=0.5,
        gateway_cpu_min_ghz=20.0,
        gateway_cpu_max_ghz=60.0,
        hotspot_fraction=0.25,
        hotspot_weight=2.5,
        background_weight=0.7,
        burst_period=40,
        burst_width=6,
        burst_multiplier=2.2,
        uav_speed=10.0,
        uav_accel=2.0,
        uav_altitude=5.0,
        uav_cache_mbit=2400.0,
        min_rate_mbps=20.0,
        lookahead_slots=10,
        lyapunov_v=0.3,
        energy_avg_j=0.03,
        seed=seed,
    )
    params.update(overrides)
    return Config(**params)


def cache_pressure_config(seed: int, **overrides: float | int) -> Config:
    params = dict(
        slots=300,
        blocker_radius=12.0,
        task_prob=0.35,
        task_data_min_mbit=10.0,
        task_data_max_mbit=60.0,
        task_cycles_min_g=0.5,
        task_cycles_max_g=5.0,
        task_deadline_min_s=6.0,
        task_deadline_max_s=10.0,
        local_cpu_min_ghz=0.12,
        local_cpu_max_ghz=0.25,
        min_rate_mbps=80.0,
        lookahead_slots=25,
    )
    params.update(overrides)
    return base_config(seed, **params)


def expected_rate_per_second(cfg: Config) -> float:
    hotspot_count = max(1, int(round(cfg.terminals * cfg.hotspot_fraction)))
    background_count = cfg.terminals - hotspot_count
    normal_slot = hotspot_count * min(0.95, cfg.task_prob * cfg.hotspot_weight)
    normal_slot += background_count * min(0.95, cfg.task_prob * cfg.background_weight)
    burst_slot = hotspot_count * min(0.95, cfg.task_prob * cfg.hotspot_weight * cfg.burst_multiplier)
    burst_slot += background_count * min(0.95, cfg.task_prob * cfg.background_weight * cfg.burst_multiplier)
    avg_slot = (
        (cfg.burst_period - cfg.burst_width) * normal_slot
        + cfg.burst_width * burst_slot
    ) / cfg.burst_period
    return avg_slot / cfg.dt


def run_rows(
    methods: Sequence[str],
    seeds: Iterable[int],
    config_factory,
    extra_factory=None,
) -> List[Dict[str, float | int | str]]:
    rows: List[Dict[str, float | int | str]] = []
    for seed in seeds:
        cfg = config_factory(seed)
        extra = extra_factory(cfg) if extra_factory else {}
        for method in methods:
            row = simulate(method, cfg).as_row()
            row.update(extra)
            rows.append(row)
    return rows


def write_csv(rows: Sequence[Dict[str, float | int | str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    keys = list(rows[0].keys())
    for row in rows:
        for key in row:
            if key not in keys:
                keys.append(key)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows: Sequence[Dict[str, float | int | str]], group_keys: Sequence[str]) -> List[Dict[str, float | int | str]]:
    metric_keys = [
        "tasks",
        "completed",
        "failed",
        "tcr",
        "ptcr",
        "avg_delay_s",
        "uav_energy_j",
        "avg_z",
        "max_z",
        "final_z",
        "cached",
        "cache_forward_success",
        "runtime_ms",
    ]
    grouped: Dict[Tuple[str, ...], List[Dict[str, float | int | str]]] = defaultdict(list)
    for row in rows:
        grouped[tuple(str(row[key]) for key in group_keys)].append(row)

    out: List[Dict[str, float | int | str]] = []
    for group, group_rows in sorted(grouped.items()):
        summary: Dict[str, float | int | str] = {key: value for key, value in zip(group_keys, group)}
        summary["runs"] = len(group_rows)
        for key in metric_keys:
            vals = [float(row[key]) for row in group_rows if key in row and row[key] != ""]
            if not vals:
                continue
            summary[f"{key}_mean"] = mean(vals)
            summary[f"{key}_std"] = stdev(vals) if len(vals) > 1 else 0.0
        out.append(summary)
    return out


def setup_plot() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans", "sans-serif"],
            "font.size": 8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.linewidth": 0.8,
            "legend.frameon": False,
            "pdf.fonttype": 42,
        }
    )


def save_figure(fig: plt.Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=450, bbox_inches="tight")
    fig.savefig(path.with_suffix(".pdf"), bbox_inches="tight")


def plot_robustness(load_summary: Sequence[Dict[str, float | int | str]], cache_summary: Sequence[Dict[str, float | int | str]]) -> None:
    setup_plot()
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.8))

    ax = axes[0]
    load_methods = ["mbrcs", "uav_relay_greedy", "relay_only", "deadline_no_uav", "direct_only"]
    for method in load_methods:
        rows = [row for row in load_summary if row["method"] == method]
        rows = sorted(rows, key=lambda row: float(row["arrival_rate_s"]))
        x = [float(row["arrival_rate_s"]) for row in rows]
        y = [100.0 * float(row["tcr_mean"]) for row in rows]
        yerr = [100.0 * float(row["tcr_std"]) for row in rows]
        ax.errorbar(
            x,
            y,
            yerr=yerr,
            marker=MARKERS[method],
            color=COLORS[method],
            linewidth=1.4,
            markersize=4.2,
            capsize=2.5,
            label=DISPLAY[method],
        )
    ax.set_xlabel("Expected arrival rate (tasks/s)")
    ax.set_ylabel("TCR (%)")
    ax.set_ylim(55, 101.5)
    ax.grid(True, linestyle="--", linewidth=0.45, alpha=0.35)
    ax.text(0.01, 0.98, "(a)", transform=ax.transAxes, fontweight="bold", va="top")
    ax.legend(loc="lower left", fontsize=6.4, ncol=1)

    ax = axes[1]
    rows = sorted(cache_summary, key=lambda row: float(row["cache_mbit"]))
    x = [float(row["cache_mbit"]) for row in rows]
    y = [float(row["cached_mean"]) for row in rows]
    yerr = [float(row["cached_std"]) for row in rows]
    ax.errorbar(
        x,
        y,
        yerr=yerr,
        marker="o",
        color=COLORS["mbrcs"],
        linewidth=1.6,
        markersize=4.5,
        capsize=2.5,
        label="Proposed MBRCS",
    )
    ax.set_xlabel("UAV cache capacity (Mbit)")
    ax.set_ylabel("Admitted cached tasks")
    ax.set_ylim(0, max(y) + max(yerr) + 10)
    ax.grid(True, linestyle="--", linewidth=0.45, alpha=0.35)
    ax.text(0.01, 0.98, "(b)", transform=ax.transAxes, fontweight="bold", va="top")
    ax.legend(loc="best", fontsize=6.4)

    fig.tight_layout(w_pad=1.4)
    save_figure(fig, RESULTS / "fig6_robustness_sweeps.png")
    plt.close(fig)


def main() -> None:
    seeds10 = range(1, 11)
    seeds5 = range(1, 6)

    main_methods = ["mbrcs", "uav_relay_greedy", "relay_only", "fixed_uav", "deadline_no_uav", "direct_only"]
    main_rows = run_rows(main_methods, seeds10, base_config)
    write_csv(main_rows, RESULTS / "final_baselines_50m.csv")
    main_summary = summarize(main_rows, ["method"])
    write_csv(main_summary, RESULTS / "final_baselines_50m_stats.csv")

    load_rows: List[Dict[str, float | int | str]] = []
    load_methods = ["mbrcs", "uav_relay_greedy", "relay_only", "deadline_no_uav", "direct_only"]
    for task_prob in [0.15, 0.20, 0.25, 0.30, 0.35, 0.50]:
        def cfg_factory(seed: int, task_prob: float = task_prob) -> Config:
            return base_config(seed, task_prob=task_prob)

        def extra(cfg: Config, task_prob: float = task_prob) -> Dict[str, float]:
            return {"task_prob": task_prob, "arrival_rate_s": expected_rate_per_second(cfg)}

        load_rows.extend(run_rows(load_methods, seeds5, cfg_factory, extra))
    write_csv(load_rows, RESULTS / "load_sensitivity.csv")
    load_summary = summarize(load_rows, ["arrival_rate_s", "task_prob", "method"])
    write_csv(load_summary, RESULTS / "load_sensitivity_stats.csv")

    cache_rows: List[Dict[str, float | int | str]] = []
    for cache_mbit in [0.0, 50.0, 100.0, 200.0, 400.0, 800.0, 1600.0, 2400.0]:
        def cfg_factory(seed: int, cache_mbit: float = cache_mbit) -> Config:
            return cache_pressure_config(seed, uav_cache_mbit=cache_mbit)

        def extra(cfg: Config, cache_mbit: float = cache_mbit) -> Dict[str, float]:
            return {"cache_mbit": cache_mbit}

        cache_rows.extend(run_rows(["mbrcs"], seeds5, cfg_factory, extra))
    write_csv(cache_rows, RESULTS / "cache_capacity_sweep.csv")
    cache_summary = summarize(cache_rows, ["cache_mbit", "method"])
    write_csv(cache_summary, RESULTS / "cache_capacity_sweep_stats.csv")

    pressure_methods = ["mbrcs", "relay_only", "deadline_no_uav"]
    pressure_rows = run_rows(pressure_methods, seeds5, cache_pressure_config)
    write_csv(pressure_rows, RESULTS / "cache_pressure_ablation.csv")
    pressure_summary = summarize(pressure_rows, ["method"])
    write_csv(pressure_summary, RESULTS / "cache_pressure_ablation_stats.csv")

    plot_robustness(load_summary, cache_summary)
    print("Wrote reviewer experiment CSV summaries and fig6_robustness_sweeps.")


if __name__ == "__main__":
    main()
