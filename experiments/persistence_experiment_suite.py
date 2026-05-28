#!/usr/bin/env python3
"""Persistence-oriented blockage experiments for the MBRCS manuscript."""

from __future__ import annotations

import csv
import math
import argparse
import os
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, stdev
from typing import Dict, Iterable, List, Sequence, Tuple

import matplotlib.pyplot as plt

from mbrcs_sim import Config, has_direct_path, make_world, simulate


RESULTS = Path("experiments/results")

METHODS = [
    "mbrcs",
    "relay_cache_greedy",
    "uav_relay_greedy",
    "relay_only",
    "static_relay",
    "fixed_uav",
    "deadline_no_uav",
    "direct_only",
]

# Keep the full ablation in Table 1/Fig. 4, but use representative methods in
# curve figures so redundant baselines do not visually collapse onto each other.
STRESS_METHODS = ["mbrcs", "relay_cache_greedy", "static_relay", "deadline_no_uav"]
HARDCALL_METHODS = ["mbrcs", "relay_cache_greedy", "static_relay", "deadline_no_uav"]
LOOKAHEAD_METHODS = ["mbrcs", "cache_only"]

DISPLAY = {
    "mbrcs": "Proposed SWRS",
    "relay_cache_greedy": "Greedy R/C Recovery",
    "uav_relay_greedy": "Greedy Mobile Recovery",
    "static_relay": "Static Recovery Relay",
    "fixed_uav": "Fixed Platform",
    "cache_only": "Cache-only diagnostic",
    "relay_only": "Relay Only",
    "deadline_no_uav": "No Recovery",
    "direct_only": "Direct Only",
}

COLORS = {
    "mbrcs": "#d62728",
    "relay_cache_greedy": "#1f77b4",
    "uav_relay_greedy": "#2ca02c",
    "static_relay": "#7f7f7f",
    "fixed_uav": "#8c564b",
    "cache_only": "#e377c2",
    "relay_only": "#9467bd",
    "deadline_no_uav": "#ff7f0e",
    "direct_only": "#111827",
}

MARKERS = {
    "mbrcs": "o",
    "relay_cache_greedy": "s",
    "uav_relay_greedy": "^",
    "static_relay": "D",
    "fixed_uav": "P",
    "cache_only": "*",
    "relay_only": "v",
    "deadline_no_uav": "x",
    "direct_only": "x",
}

LINESTYLES = {
    "mbrcs": "-",
    "relay_cache_greedy": "--",
    "uav_relay_greedy": "-.",
    "static_relay": "--",
    "fixed_uav": "-.",
    "cache_only": "--",
    "relay_only": ":",
    "deadline_no_uav": ":",
    "direct_only": "--",
}

FLOW_COLORS = {
    "direct": "#4e79a7",
    "local": "#59a14f",
    "relay": "#f28e2b",
    "cache": "#b07aa1",
    "dropped": "#bab0ac",
}


def base_config(seed: int, **overrides: float | int) -> Config:
    params = dict(
        area_x=50.0,
        area_y=50.0,
        slots=500,
        terminals=40,
        gateways=4,
        blockers=16,
        blocker_speed=1.0,
        blocker_radius=6.0,
        task_prob=0.25,
        task_data_min_mbit=10.0,
        task_data_max_mbit=60.0,
        task_cycles_min_g=1.0,
        task_cycles_max_g=2.0,
        task_deadline_min_s=1.5,
        task_deadline_max_s=2.5,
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
        lyapunov_v=10.0,
        energy_avg_j=12.5,
        seed=seed,
    )
    params.update(overrides)
    return Config(**params)


def percentile(values: Sequence[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil(q * len(ordered)) - 1))
    return ordered[idx]


def measure_persistence(cfg: Config) -> Dict[str, float]:
    terminals, gateways, blockers, _ = make_world(cfg)
    active = [0 for _ in terminals]
    episodes: List[float] = []
    blocked_slots = 0
    total_slots = cfg.slots * len(terminals)

    for _ in range(cfg.slots):
        for blocker in blockers:
            blocker.step(cfg.dt, cfg.area_x, cfg.area_y)
        for idx, term in enumerate(terminals):
            blocked = not has_direct_path(term, gateways, blockers, cfg)
            if blocked:
                active[idx] += 1
                blocked_slots += 1
            elif active[idx] > 0:
                episodes.append(active[idx] * cfg.dt)
                active[idx] = 0

    for length in active:
        if length > 0:
            episodes.append(length * cfg.dt)

    return {
        "mean_abd_s": mean(episodes) if episodes else 0.0,
        "p95_abd_s": percentile(episodes, 0.95),
        "max_abd_s": max(episodes) if episodes else 0.0,
        "blocked_terminal_ratio": blocked_slots / total_slots if total_slots else 0.0,
        "abd_episodes": len(episodes),
    }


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


def read_csv(path: Path) -> List[Dict[str, float | int | str]]:
    with path.open("r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_baseline_table_rows(rows: Sequence[Dict[str, float | int | str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows_by_method = {row["method"]: row for row in rows}

    def pct(row: Dict[str, float | int | str], key: str) -> str:
        return f"{100.0 * row_float(row, key + '_mean'):.1f}$\\pm${100.0 * row_float(row, key + '_std'):.1f}"

    def num(row: Dict[str, float | int | str], key: str, digits: int = 2) -> str:
        return f"{row_float(row, key + '_mean'):.{digits}f}$\\pm${row_float(row, key + '_std'):.{digits}f}"

    lines: List[str] = []
    for method in METHODS:
        if method not in rows_by_method:
            continue
        row = rows_by_method[method]
        label = DISPLAY[method]
        if method == "mbrcs":
            label = r"\textbf{Proposed SWRS}"
        line = (
            f"{label} & {pct(row, 'tbcr')} & {pct(row, 'rgb')} & "
            f"{num(row, 'epb_j_per_mbit')} & {num(row, 'avg_delay_s')} & "
            f"{num(row, 'uav_energy_j', 1)} \\\\"
        )
        lines.append(line)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def summarize(rows: Sequence[Dict[str, float | int | str]], group_keys: Sequence[str]) -> List[Dict[str, float | int | str]]:
    metric_keys = [
        "tasks",
        "completed",
        "failed",
        "affected_by_blockage",
        "recovered_blocked",
        "hard_blocked_tasks",
        "hard_blocked_recovered",
        "hard_blocked_recovery",
        "generated_mbit",
        "success_mbit",
        "direct_mbit",
        "local_mbit",
        "relay_mbit",
        "cache_mbit",
        "dropped_mbit",
        "uav_recovered_mbit",
        "tbcr",
        "rgb",
        "epb_j_per_mbit",
        "hard_blocked_mbit",
        "hard_recovered_mbit",
        "hard_recovery_mbit_ratio",
        "tcr",
        "ptcr",
        "avg_delay_s",
        "brr",
        "uav_energy_j",
        "uav_move_energy_j",
        "uav_hover_energy_j",
        "uav_tx_energy_j",
        "uav_store_energy_j",
        "avg_z",
        "max_z",
        "final_z",
        "avg_slot_energy_j",
        "runtime_ms",
        "cached",
        "cache_forward_success",
        "mean_abd_s",
        "p95_abd_s",
        "max_abd_s",
        "blocked_terminal_ratio",
        "abd_deadline_ratio",
        "deadline_mid_s",
        "lookahead_slots",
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


def run_rows(
    methods: Sequence[str],
    seeds: Iterable[int],
    config_factory,
    extra_factory,
    workers: int = 1,
) -> List[Dict[str, float | int | str]]:
    jobs: List[Tuple[str, Config, Dict[str, float], Dict[str, float | int | str]]] = []
    for seed in seeds:
        cfg = config_factory(seed)
        persistence = measure_persistence(cfg)
        extra = extra_factory(cfg, persistence)
        for method in methods:
            jobs.append((method, cfg, persistence, extra))
    if workers <= 1:
        return [run_simulation_job(job) for job in jobs]
    with ProcessPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(run_simulation_job, jobs))


def run_simulation_job(job: Tuple[str, Config, Dict[str, float], Dict[str, float | int | str]]) -> Dict[str, float | int | str]:
    method, cfg, persistence, extra = job
    row = simulate(method, cfg).as_row()
    row.update(persistence)
    row.update(extra)
    return row


def setup_plot() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Times New Roman", "Times", "DejaVu Serif", "serif"],
            "mathtext.fontset": "dejavuserif",
            "font.size": 6.2,
            "axes.labelsize": 6.4,
            "axes.labelweight": "bold",
            "axes.spines.top": True,
            "axes.spines.right": True,
            "axes.linewidth": 0.45,
            "axes.edgecolor": "#222222",
            "xtick.labelsize": 5.5,
            "ytick.labelsize": 5.5,
            "xtick.major.width": 0.45,
            "ytick.major.width": 0.45,
            "xtick.major.size": 2.4,
            "ytick.major.size": 2.4,
            "legend.frameon": True,
            "legend.framealpha": 0.92,
            "legend.edgecolor": "#333333",
            "legend.facecolor": "white",
            "legend.borderpad": 0.25,
            "legend.handlelength": 1.4,
            "legend.handletextpad": 0.35,
            "legend.columnspacing": 0.65,
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
            "savefig.pad_inches": 0.03,
        }
    )


def save_figure(fig: plt.Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=600, bbox_inches="tight", pad_inches=0.03)
    fig.savefig(path.with_suffix(".pdf"), bbox_inches="tight", pad_inches=0.03)
    fig.savefig(path.with_suffix(".svg"), bbox_inches="tight", pad_inches=0.03)


def style_axes(ax: plt.Axes, axis: str = "both") -> None:
    ax.set_axisbelow(True)
    ax.grid(True, axis=axis, linestyle="--", color="#d7d7d7", linewidth=0.35, alpha=0.85)
    ax.tick_params(width=0.45, length=2.4, pad=1.2)
    for spine in ax.spines.values():
        spine.set_linewidth(0.45)
        spine.set_color("#222222")


def panel_label(ax: plt.Axes, label: str) -> None:
    ax.text(
        0.03,
        0.95,
        label,
        transform=ax.transAxes,
        ha="left",
        va="top",
        fontsize=5.6,
        fontweight="bold",
    )


def finish_legend(ax: plt.Axes, **kwargs) -> None:
    legend = ax.legend(**kwargs)
    if legend:
        frame = legend.get_frame()
        frame.set_linewidth(0.35)
        frame.set_edgecolor("#333333")


def plot_series(
    ax: plt.Axes,
    x: Sequence[float],
    y: Sequence[float],
    method: str,
    yerr: Sequence[float] | None = None,
    clamp_zero: bool = True,
    label: str | None = None,
) -> None:
    color = COLORS[method]
    is_proposed = method == "mbrcs"
    if yerr and any(err > 0 for err in yerr):
        lower = [value - err for value, err in zip(y, yerr)]
        if clamp_zero:
            lower = [max(0.0, value) for value in lower]
        upper = [value + err for value, err in zip(y, yerr)]
        ax.fill_between(x, lower, upper, color=color, alpha=0.10 if is_proposed else 0.075, linewidth=0)
    ax.plot(
        x,
        y,
        marker=MARKERS[method],
        color=color,
        linestyle=LINESTYLES[method],
        linewidth=1.05 if is_proposed else 0.85,
        markersize=2.7 if is_proposed else 2.4,
        markeredgewidth=0.45,
        label=label or DISPLAY[method],
        zorder=4 if is_proposed else 3,
    )


def row_float(row: Dict[str, float | int | str], key: str) -> float:
    return float(row[key])


def method_rows(
    rows: Sequence[Dict[str, float | int | str]],
    method: str,
    sort_key: str,
) -> List[Dict[str, float | int | str]]:
    return sorted([row for row in rows if row["method"] == method], key=lambda row: row_float(row, sort_key))


def plot_bit_flow(baseline_summary: Sequence[Dict[str, float | int | str]]) -> None:
    setup_plot()
    rows_by_method = {row["method"]: row for row in baseline_summary}
    methods = [method for method in METHODS if method in rows_by_method]
    parts = [
        ("direct_mbit_mean", "Direct", FLOW_COLORS["direct"]),
        ("local_mbit_mean", "Local", FLOW_COLORS["local"]),
        ("relay_mbit_mean", "Relay recovery", FLOW_COLORS["relay"]),
        ("cache_mbit_mean", "Cache recovery", FLOW_COLORS["cache"]),
        ("dropped_mbit_mean", "Dropped", FLOW_COLORS["dropped"]),
    ]

    fig, ax = plt.subplots(1, 1, figsize=(7.1, 2.85))
    y = list(reversed(range(len(methods))))
    lefts = [0.0 for _ in methods]
    for key, label, color in parts:
        values = [0.001 * row_float(rows_by_method[method], key) for method in methods]
        ax.barh(
            y,
            values,
            left=lefts,
            height=0.58,
            label=label,
            color=color,
            edgecolor="white",
            linewidth=0.28,
        )
        lefts = [base + value for base, value in zip(lefts, values)]

    ax.set_yticks(y)
    ax.set_yticklabels([DISPLAY[method] for method in methods])
    ax.set_xlabel("Task bits per run (Gbit)")
    ax.set_ylim(min(y) - 0.6, max(y) + 0.6)
    style_axes(ax, axis="x")
    finish_legend(ax, ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.16), fontsize=5.3)
    fig.tight_layout(pad=0.35)
    save_figure(fig, RESULTS / "fig4_bit_flow_ablation.png")
    plt.close(fig)


def plot_persistence_stress(density_summary: Sequence[Dict[str, float | int | str]]) -> None:
    setup_plot()
    fig, axes = plt.subplots(1, 3, figsize=(7.1, 2.25), sharex=True)
    panels = [
        ("tbcr_mean", "TBCR (%)", 100.0),
        ("rgb_mean", "RGB (%)", 100.0),
        ("epb_j_per_mbit_mean", "EpB (J/Mbit)", 1.0),
    ]
    for ax, (metric, ylabel, scale) in zip(axes, panels):
        for method in STRESS_METHODS:
            rows = method_rows(density_summary, method, "mean_abd_s_mean")
            if metric == "epb_j_per_mbit_mean":
                rows = [row for row in rows if row_float(row, "uav_recovered_mbit_mean") > 0]
            if not rows:
                continue
            x = [row_float(row, "mean_abd_s_mean") for row in rows]
            y = [scale * row_float(row, metric) for row in rows]
            yerr_key = metric.replace("_mean", "_std")
            yerr = [scale * row_float(row, yerr_key) for row in rows] if yerr_key in rows[0] else None
            plot_series(ax, x, y, method, yerr=yerr)
        ax.set_xlabel("Mean ABD (s)")
        ax.set_ylabel(ylabel)
        style_axes(ax)
    finish_legend(axes[0], loc="lower left", fontsize=4.9)
    for ax, label in zip(axes, ["(a)", "(b)", "(c)"]):
        panel_label(ax, label)
    fig.tight_layout(w_pad=0.85, pad=0.35)
    save_figure(fig, RESULTS / "fig5_persistence_stress.png")
    plt.close(fig)


def plot_service_window_recovery(density_summary: Sequence[Dict[str, float | int | str]]) -> None:
    setup_plot()
    rows = method_rows(density_summary, "mbrcs", "mean_abd_s_mean")
    parts = [
        ("direct_mbit_mean", "Direct", FLOW_COLORS["direct"]),
        ("local_mbit_mean", "Local", FLOW_COLORS["local"]),
        ("relay_mbit_mean", "Relay recovery", FLOW_COLORS["relay"]),
        ("cache_mbit_mean", "Cache recovery", FLOW_COLORS["cache"]),
    ]
    fig, ax = plt.subplots(1, 1, figsize=(7.1, 2.35))
    x = [row_float(row, "mean_abd_s_mean") for row in rows]
    values = [[0.001 * row_float(row, key) for row in rows] for key, _, _ in parts]
    ax.stackplot(
        x,
        values,
        labels=[label for _, label, _ in parts],
        colors=[color for _, _, color in parts],
        alpha=0.82,
        linewidth=0,
    )
    dropped = [0.001 * row_float(row, "dropped_mbit_mean") for row in rows]
    ax.plot(x, dropped, color="#555555", marker="x", linestyle="--", linewidth=0.9, markersize=2.8, label="Dropped")
    deadline = [row_float(row, "deadline_mid_s_mean") for row in rows]
    if deadline and x and min(x) <= mean(deadline) <= max(x):
        ax.axvline(mean(deadline), color="#6b7280", linestyle=":", linewidth=0.9)
        ax.text(mean(deadline) * 1.01, ax.get_ylim()[1] * 0.86, "mean deadline", fontsize=5.3, color="#4b5563")
    ax.set_xlabel("Mean ABD (s)")
    ax.set_ylabel("Bits per run (Gbit)")
    style_axes(ax)
    finish_legend(ax, ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.18), fontsize=5.2)
    fig.tight_layout(pad=0.35)
    save_figure(fig, RESULTS / "fig6_service_window_recovery.png")
    plt.close(fig)


def plot_deadline_hardcase(deadline_summary: Sequence[Dict[str, float | int | str]]) -> None:
    setup_plot()
    fig, ax = plt.subplots(1, 1, figsize=(7.1, 2.35))
    max_ratio = max(row_float(row, "abd_deadline_ratio_mean") for row in deadline_summary)
    for method in HARDCALL_METHODS:
        rows = method_rows(deadline_summary, method, "abd_deadline_ratio_mean")
        if not rows:
            continue
        x = [row_float(row, "abd_deadline_ratio_mean") for row in rows]
        y = [100.0 * row_float(row, "hard_recovery_mbit_ratio_mean") for row in rows]
        yerr = [100.0 * row_float(row, "hard_recovery_mbit_ratio_std") for row in rows]
        plot_series(ax, x, y, method, yerr=yerr)
    ax.axvline(1.0, color="#6b7280", linewidth=0.8, linestyle=":")
    if max_ratio > 1.0:
        ax.axvspan(1.0, max_ratio * 1.04, color="#fee2e2", alpha=0.40, linewidth=0)
        ax.text(1.05, 94.0, "ABD > deadline", color="#7f1d1d", fontsize=5.6)
    ax.set_xlabel("ABD / mean deadline")
    ax.set_ylabel("Hard-case bit recovery (%)")
    ax.set_ylim(-2, 104)
    ax.set_xlim(0, max_ratio * 1.08)
    style_axes(ax)
    finish_legend(ax, loc="lower left", fontsize=5.1, ncol=2)
    fig.tight_layout(pad=0.35)
    save_figure(fig, RESULTS / "fig7_deadline_hardcase.png")
    plt.close(fig)


def plot_lyapunov_efficiency(v_summary: Sequence[Dict[str, float | int | str]]) -> None:
    setup_plot()
    rows = method_rows(v_summary, "mbrcs", "lyapunov_v")
    fig, axes = plt.subplots(1, 3, figsize=(7.1, 2.25))
    x = [row_float(row, "lyapunov_v") for row in rows]
    panels = [
        ("tbcr_mean", "TBCR (%)", 100.0),
        ("avg_delay_s_mean", "Delay (s)", 1.0),
        ("epb_j_per_mbit_mean", "EpB (J/Mbit)", 1.0),
    ]
    for ax, (metric, ylabel, scale) in zip(axes, panels):
        y = [scale * row_float(row, metric) for row in rows]
        yerr_key = metric.replace("_mean", "_std")
        yerr = [scale * row_float(row, yerr_key) for row in rows]
        plot_series(ax, x, y, "mbrcs", yerr=yerr, label="Proposed SWRS")
        ax.set_xscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels([f"{value:g}" for value in x])
        ax.set_xlabel("Lyapunov V")
        ax.set_ylabel(ylabel)
        style_axes(ax)
    for ax, label in zip(axes, ["(a)", "(b)", "(c)"]):
        panel_label(ax, label)
    fig.tight_layout(w_pad=0.85, pad=0.35)
    save_figure(fig, RESULTS / "fig8_lyapunov_efficiency.png")
    plt.close(fig)


def plot_lookahead_robustness(lookahead_summary: Sequence[Dict[str, float | int | str]]) -> None:
    setup_plot()
    fig, axes = plt.subplots(1, 3, figsize=(7.1, 2.25), sharex=True)
    panels = [
        ("tbcr_mean", "TBCR (%)", 100.0),
        ("cache_mbit_mean", "Cache bits (Gbit)", 0.001),
        ("epb_j_per_mbit_mean", "EpB (J/Mbit)", 1.0),
    ]
    for ax, (metric, ylabel, scale) in zip(axes, panels):
        for method in LOOKAHEAD_METHODS:
            rows = method_rows(lookahead_summary, method, "lookahead_slots")
            if not rows:
                continue
            x = [row_float(row, "lookahead_slots") for row in rows]
            y = [scale * row_float(row, metric) for row in rows]
            yerr_key = metric.replace("_mean", "_std")
            yerr = [scale * row_float(row, yerr_key) for row in rows]
            plot_series(ax, x, y, method, yerr=yerr)
        ax.set_xlabel("Look-ahead window L (slots)")
        ax.set_ylabel(ylabel)
        style_axes(ax)
    finish_legend(axes[0], loc="lower right", fontsize=5.1)
    for ax, label in zip(axes, ["(a)", "(b)", "(c)"]):
        panel_label(ax, label)
    fig.tight_layout(w_pad=0.85, pad=0.35)
    save_figure(fig, RESULTS / "fig9_lookahead_robustness.png")
    plt.close(fig)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run persistence-oriented SWRS experiments and generate manuscript figures.")
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--seed-start", type=int, default=1)
    parser.add_argument("--slots", type=int, default=500)
    parser.add_argument("--workers", type=int, default=max(1, min(8, os.cpu_count() or 1)))
    parser.add_argument("--quick", action="store_true", help="Use a short smoke-test grid.")
    parser.add_argument("--plot-only", action="store_true", help="Regenerate manuscript figures from existing CSV summaries.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.plot_only:
        plot_bit_flow(read_csv(RESULTS / "baseline_bit_stats.csv"))
        plot_persistence_stress(read_csv(RESULTS / "persistence_density_stats.csv"))
        plot_service_window_recovery(read_csv(RESULTS / "persistence_density_stats.csv"))
        plot_deadline_hardcase(read_csv(RESULTS / "persistence_deadline_stats.csv"))
        plot_lyapunov_efficiency(read_csv(RESULTS / "lyapunov_efficiency_stats.csv"))
        plot_lookahead_robustness(read_csv(RESULTS / "lookahead_robustness_stats.csv"))
        print("Regenerated manuscript figures fig4--fig9 from existing CSV summaries.")
        return

    seeds = range(args.seed_start, args.seed_start + args.seeds)
    density_grid = [4, 8, 12, 16, 20, 24, 28, 32]
    deadline_ranges = [(1.0, 2.0), (1.5, 2.5), (2.0, 3.0), (3.0, 4.0), (4.0, 5.0), (5.0, 6.0), (6.0, 8.0)]
    v_values = [1.0, 3.0, 6.0, 10.0, 20.0, 40.0]
    lookahead_values = [0, 3, 5, 10, 20, 30]
    if args.quick:
        seeds = range(args.seed_start, args.seed_start + 1)
        density_grid = [4, 12]
        deadline_ranges = [(1.5, 2.5), (4.0, 5.0)]
        v_values = [0.1, 0.3]
        lookahead_values = [0, 10]

    baseline_rows: List[Dict[str, float | int | str]] = []

    def baseline_cfg(seed: int) -> Config:
        return base_config(seed, slots=args.slots)

    def baseline_extra(cfg: Config, persistence: Dict[str, float]) -> Dict[str, float | int | str]:
        deadline_mid = 0.5 * (cfg.task_deadline_min_s + cfg.task_deadline_max_s)
        return {
            "experiment": "baseline",
            "blockers": cfg.blockers,
            "deadline_mid_s": deadline_mid,
            "abd_deadline_ratio": persistence["mean_abd_s"] / deadline_mid if deadline_mid else 0.0,
            "lookahead_slots": cfg.lookahead_slots,
        }

    baseline_rows.extend(run_rows(METHODS, seeds, baseline_cfg, baseline_extra, args.workers))

    density_rows: List[Dict[str, float | int | str]] = []
    for blocker_count in density_grid:
        def cfg_factory(seed: int, blocker_count: int = blocker_count) -> Config:
            return base_config(seed, slots=args.slots, blockers=blocker_count)

        def extra(cfg: Config, persistence: Dict[str, float], blocker_count: int = blocker_count) -> Dict[str, float | int | str]:
            deadline_mid = 0.5 * (cfg.task_deadline_min_s + cfg.task_deadline_max_s)
            return {
                "experiment": "density",
                "blockers": blocker_count,
                "deadline_mid_s": deadline_mid,
                "abd_deadline_ratio": persistence["mean_abd_s"] / deadline_mid if deadline_mid else 0.0,
                "lookahead_slots": cfg.lookahead_slots,
            }

        density_rows.extend(run_rows(METHODS, seeds, cfg_factory, extra, args.workers))

    deadline_rows: List[Dict[str, float | int | str]] = []
    for deadline_min, deadline_max in deadline_ranges:
        def cfg_factory(seed: int, deadline_min: float = deadline_min, deadline_max: float = deadline_max) -> Config:
            return base_config(
                seed,
                slots=args.slots,
                blockers=16,
                task_deadline_min_s=deadline_min,
                task_deadline_max_s=deadline_max,
            )

        def extra(
            cfg: Config,
            persistence: Dict[str, float],
            deadline_min: float = deadline_min,
            deadline_max: float = deadline_max,
        ) -> Dict[str, float | int | str]:
            deadline_mid = 0.5 * (deadline_min + deadline_max)
            return {
                "experiment": "deadline",
                "blockers": cfg.blockers,
                "deadline_min_s": deadline_min,
                "deadline_max_s": deadline_max,
                "deadline_mid_s": deadline_mid,
                "abd_deadline_ratio": persistence["mean_abd_s"] / deadline_mid if deadline_mid else 0.0,
                "lookahead_slots": cfg.lookahead_slots,
            }

        deadline_rows.extend(run_rows(METHODS, seeds, cfg_factory, extra, args.workers))

    v_rows: List[Dict[str, float | int | str]] = []
    for lyapunov_v in v_values:
        def cfg_factory(seed: int, lyapunov_v: float = lyapunov_v) -> Config:
            return base_config(seed, slots=args.slots, blockers=16, lyapunov_v=lyapunov_v)

        def extra(cfg: Config, persistence: Dict[str, float], lyapunov_v: float = lyapunov_v) -> Dict[str, float | int | str]:
            deadline_mid = 0.5 * (cfg.task_deadline_min_s + cfg.task_deadline_max_s)
            return {
                "experiment": "lyapunov_v",
                "blockers": cfg.blockers,
                "lyapunov_v": lyapunov_v,
                "deadline_mid_s": deadline_mid,
                "abd_deadline_ratio": persistence["mean_abd_s"] / deadline_mid if deadline_mid else 0.0,
                "lookahead_slots": cfg.lookahead_slots,
            }

        v_rows.extend(run_rows(["mbrcs"], seeds, cfg_factory, extra, args.workers))

    lookahead_rows: List[Dict[str, float | int | str]] = []
    for lookahead_slots in lookahead_values:
        def cfg_factory(seed: int, lookahead_slots: int = lookahead_slots) -> Config:
            return base_config(
                seed,
                slots=args.slots,
                blockers=16,
                lookahead_slots=lookahead_slots,
                task_deadline_min_s=3.0,
                task_deadline_max_s=5.0,
                task_data_min_mbit=40.0,
                task_data_max_mbit=100.0,
                bandwidth_mhz=2.0,
                uav_power_w=0.01,
                min_rate_mbps=5.0,
            )

        def extra(
            cfg: Config,
            persistence: Dict[str, float],
            lookahead_slots: int = lookahead_slots,
        ) -> Dict[str, float | int | str]:
            deadline_mid = 0.5 * (cfg.task_deadline_min_s + cfg.task_deadline_max_s)
            return {
                "experiment": "lookahead",
                "blockers": cfg.blockers,
                "deadline_mid_s": deadline_mid,
                "abd_deadline_ratio": persistence["mean_abd_s"] / deadline_mid if deadline_mid else 0.0,
                "lookahead_slots": lookahead_slots,
            }

        lookahead_rows.extend(run_rows(LOOKAHEAD_METHODS, seeds, cfg_factory, extra, args.workers))

    baseline_summary = summarize(baseline_rows, ["experiment", "method"])
    density_summary = summarize(density_rows, ["experiment", "blockers", "method"])
    deadline_summary = summarize(deadline_rows, ["experiment", "deadline_mid_s", "method"])
    v_summary = summarize(v_rows, ["experiment", "lyapunov_v", "method"])
    lookahead_summary = summarize(lookahead_rows, ["experiment", "lookahead_slots", "method"])

    write_csv(baseline_rows + density_rows + deadline_rows + v_rows + lookahead_rows, RESULTS / "persistence_experiments.csv")
    write_csv(baseline_summary, RESULTS / "baseline_bit_stats.csv")
    write_baseline_table_rows(baseline_summary, RESULTS / "baseline_bit_table_rows.tex")
    write_csv(density_summary, RESULTS / "persistence_density_stats.csv")
    write_csv(deadline_summary, RESULTS / "persistence_deadline_stats.csv")
    write_csv(v_summary, RESULTS / "lyapunov_efficiency_stats.csv")
    write_csv(lookahead_summary, RESULTS / "lookahead_robustness_stats.csv")
    plot_bit_flow(baseline_summary)
    plot_persistence_stress(density_summary)
    plot_service_window_recovery(density_summary)
    plot_deadline_hardcase(deadline_summary)
    plot_lyapunov_efficiency(v_summary)
    plot_lookahead_robustness(lookahead_summary)
    print("Wrote persistence experiment CSV summaries and manuscript figures fig4--fig9.")


if __name__ == "__main__":
    main()
