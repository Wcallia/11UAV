#!/usr/bin/env python3
"""Slot-level simulator for mobility-induced blockage-aware UAV relay/cache scheduling.

The simulator is intentionally lightweight and dependency-free. It is designed to
produce reproducible CSV results for the manuscript experiments before a more
specialized simulator is introduced.
"""

from __future__ import annotations

import argparse
import csv
import math
import random
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


METHODS = [
    "direct_only",
    "nearest_gateway",
    "deadline_no_uav",
    "uav_relay_greedy",
    "static_relay",
    "relay_only",
    "relay_cache_greedy",
    "fixed_uav",
    "cache_only",
    "no_blockage_risk",
    "oracle_lookahead",
    "mbrcs",
]


@dataclass
class Vec2:
    x: float
    y: float

    def distance(self, other: "Vec2") -> float:
        return math.hypot(self.x - other.x, self.y - other.y)

    def move_towards(self, target: "Vec2", step: float) -> "Vec2":
        dist = self.distance(target)
        if dist <= 1e-9 or step <= 0:
            return Vec2(self.x, self.y)
        ratio = min(1.0, step / dist)
        return Vec2(self.x + (target.x - self.x) * ratio, self.y + (target.y - self.y) * ratio)


@dataclass
class Terminal:
    idx: int
    pos: Vec2
    local_cpu_ghz: float
    task_weight: float = 1.0


@dataclass
class Gateway:
    idx: int
    pos: Vec2
    cpu_ghz: float
    queue_s: float = 0.0


@dataclass
class Blocker:
    pos: Vec2
    vel: Vec2
    radius: float

    def step(self, dt: float, area_x: float, area_y: float) -> None:
        nx = self.pos.x + self.vel.x * dt
        ny = self.pos.y + self.vel.y * dt
        vx, vy = self.vel.x, self.vel.y
        if nx < 0 or nx > area_x:
            vx = -vx
            nx = min(max(nx, 0.0), area_x)
        if ny < 0 or ny > area_y:
            vy = -vy
            ny = min(max(ny, 0.0), area_y)
        self.pos = Vec2(nx, ny)
        self.vel = Vec2(vx, vy)

    def predicted(self, dt: float, steps: int, area_x: float, area_y: float) -> Vec2:
        pos = Vec2(self.pos.x, self.pos.y)
        vel = Vec2(self.vel.x, self.vel.y)
        for _ in range(steps):
            nx = pos.x + vel.x * dt
            ny = pos.y + vel.y * dt
            if nx < 0 or nx > area_x:
                vel = Vec2(-vel.x, vel.y)
                nx = min(max(nx, 0.0), area_x)
            if ny < 0 or ny > area_y:
                vel = Vec2(vel.x, -vel.y)
                ny = min(max(ny, 0.0), area_y)
            pos = Vec2(nx, ny)
        return pos


@dataclass
class Task:
    idx: int
    terminal: int
    data_mbit: float
    cycles_g: float
    deadline_s: float
    priority: int
    created_s: float
    affected_by_blockage: bool
    direct_blockage_duration_s: float = 0.0
    hard_without_uav: bool = False

    @property
    def expire_s(self) -> float:
        return self.created_s + self.deadline_s


@dataclass
class CachedTask:
    task: Task
    upload_delay_s: float
    gateway: int


@dataclass
class UAV:
    pos: Vec2
    vel: Vec2
    altitude_m: float
    speed_mps: float
    accel_mps2: float
    cache_capacity_mbit: float
    energy_j: float
    min_energy_j: float
    energy_deficit_z: float = 0.0
    cache: List[CachedTask] = field(default_factory=list)

    @property
    def cache_load_mbit(self) -> float:
        return sum(item.task.data_mbit for item in self.cache)


@dataclass
class Config:
    area_x: float = 50.0
    area_y: float = 50.0
    slots: int = 160
    dt: float = 0.1
    terminals: int = 40
    gateways: int = 4
    blockers: int = 5
    blocker_speed: float = 1.2
    blocker_radius: float = 1.2
    task_prob: float = 0.28
    task_data_min_mbit: float = 40.0
    task_data_max_mbit: float = 400.0
    task_cycles_min_g: float = 0.5
    task_cycles_max_g: float = 5.0
    task_deadline_min_s: float = 0.5
    task_deadline_max_s: float = 3.0
    local_cpu_min_ghz: float = 0.5
    local_cpu_max_ghz: float = 2.0
    gateway_cpu_min_ghz: float = 20.0
    gateway_cpu_max_ghz: float = 60.0
    hotspot_fraction: float = 0.25
    hotspot_weight: float = 2.5
    background_weight: float = 0.7
    burst_period: int = 40
    burst_width: int = 6
    burst_multiplier: float = 2.2
    uav_speed: float = 10.0
    uav_accel: float = 2.0
    uav_altitude: float = 5.0
    uav_cache_mbit: float = 2400.0
    lookahead_slots: int = 10
    target_set_size: int = 3
    min_rate_mbps: float = 5.0
    bandwidth_mhz: float = 20.0
    terminal_power_w: float = 0.2
    uav_power_w: float = 1.0
    uav_hover_power_w: float = 120.0
    uav_move_energy_j_per_m: float = 25.0
    uav_store_energy_j_per_mbit_s: float = 1e-5
    beta0: float = 1e-3
    los_alpha: float = 2.2
    nlos_alpha: float = 3.5
    nlos_factor: float = 0.1
    noise_density_dbm_hz: float = -174.0
    lyapunov_v: float = 10.0
    energy_avg_j: float = 12.5
    drop_penalty: float = 12.0
    seed: int = 1


@dataclass
class Metrics:
    method: str
    seed: int
    blocker_count: int
    lyapunov_v: float = 0.0
    energy_avg_j: float = 0.0
    tasks: int = 0
    completed: int = 0
    weighted_total: float = 0.0
    weighted_completed: float = 0.0
    generated_mbit: float = 0.0
    success_mbit: float = 0.0
    direct_mbit: float = 0.0
    local_mbit: float = 0.0
    relay_mbit: float = 0.0
    cache_mbit: float = 0.0
    dropped_mbit: float = 0.0
    hard_blocked_mbit: float = 0.0
    hard_recovered_mbit: float = 0.0
    delay_sum_s: float = 0.0
    failed: int = 0
    blocked_failures: int = 0
    affected_by_blockage: int = 0
    recovered_blocked: int = 0
    hard_blocked_tasks: int = 0
    hard_blocked_recovered: int = 0
    cached: int = 0
    cache_forwarded: int = 0
    uav_energy_j: float = 0.0
    uav_move_energy_j: float = 0.0
    uav_hover_energy_j: float = 0.0
    uav_tx_energy_j: float = 0.0
    uav_store_energy_j: float = 0.0
    z_sum: float = 0.0
    z_max: float = 0.0
    z_final: float = 0.0
    slot_energy_sum_j: float = 0.0
    slot_cost_sum: float = 0.0
    slot_count: int = 0
    runtime_ms: float = 0.0

    def as_row(self) -> Dict[str, float | int | str]:
        return {
            "method": self.method,
            "seed": self.seed,
            "blocker_count": self.blocker_count,
            "lyapunov_v": self.lyapunov_v,
            "energy_avg_j": self.energy_avg_j,
            "tasks": self.tasks,
            "completed": self.completed,
            "failed": self.failed,
            "generated_mbit": self.generated_mbit,
            "success_mbit": self.success_mbit,
            "direct_mbit": self.direct_mbit,
            "local_mbit": self.local_mbit,
            "relay_mbit": self.relay_mbit,
            "cache_mbit": self.cache_mbit,
            "dropped_mbit": self.dropped_mbit,
            "uav_recovered_mbit": self.relay_mbit + self.cache_mbit,
            "tbcr": self.success_mbit / self.generated_mbit if self.generated_mbit else 0.0,
            "rgb": (self.relay_mbit + self.cache_mbit) / self.success_mbit if self.success_mbit else 0.0,
            "epb_j_per_mbit": self.uav_energy_j / (self.relay_mbit + self.cache_mbit)
            if (self.relay_mbit + self.cache_mbit)
            else 0.0,
            "affected_by_blockage": self.affected_by_blockage,
            "recovered_blocked": self.recovered_blocked,
            "hard_blocked_tasks": self.hard_blocked_tasks,
            "hard_blocked_recovered": self.hard_blocked_recovered,
            "hard_blocked_recovery": self.hard_blocked_recovered / self.hard_blocked_tasks
            if self.hard_blocked_tasks
            else 0.0,
            "hard_blocked_mbit": self.hard_blocked_mbit,
            "hard_recovered_mbit": self.hard_recovered_mbit,
            "hard_recovery_mbit_ratio": self.hard_recovered_mbit / self.hard_blocked_mbit
            if self.hard_blocked_mbit
            else 0.0,
            "cached": self.cached,
            "cache_forwarded": self.cache_forwarded,
            "tcr": self.completed / self.tasks if self.tasks else 0.0,
            "ptcr": self.weighted_completed / self.weighted_total if self.weighted_total else 0.0,
            "avg_delay_s": self.delay_sum_s / self.completed if self.completed else 0.0,
            "mcfr": self.blocked_failures / self.failed if self.failed else 0.0,
            "brr": self.recovered_blocked / self.affected_by_blockage if self.affected_by_blockage else 0.0,
            "cache_forward_success": self.cache_forwarded / self.cached if self.cached else 0.0,
            "uav_energy_j": self.uav_energy_j,
            "uav_move_energy_j": self.uav_move_energy_j,
            "uav_hover_energy_j": self.uav_hover_energy_j,
            "uav_tx_energy_j": self.uav_tx_energy_j,
            "uav_store_energy_j": self.uav_store_energy_j,
            "avg_z": self.z_sum / self.slot_count if self.slot_count else 0.0,
            "max_z": self.z_max,
            "final_z": self.z_final,
            "avg_slot_energy_j": self.slot_energy_sum_j / self.slot_count if self.slot_count else 0.0,
            "avg_cost": self.slot_cost_sum / self.tasks if self.tasks else 0.0,
            "runtime_ms": self.runtime_ms,
        }


def point_segment_distance(p: Vec2, a: Vec2, b: Vec2) -> float:
    abx = b.x - a.x
    aby = b.y - a.y
    denom = abx * abx + aby * aby
    if denom <= 1e-12:
        return p.distance(a)
    t = ((p.x - a.x) * abx + (p.y - a.y) * aby) / denom
    t = min(1.0, max(0.0, t))
    proj = Vec2(a.x + t * abx, a.y + t * aby)
    return p.distance(proj)


def noise_watts(cfg: Config) -> float:
    bw_hz = cfg.bandwidth_mhz * 1e6
    noise_dbm = cfg.noise_density_dbm_hz + 10.0 * math.log10(bw_hz)
    return 10 ** ((noise_dbm - 30.0) / 10.0)


def rate_mbps(distance_m: float, los: bool, power_w: float, cfg: Config) -> float:
    distance_m = max(distance_m, 1.0)
    alpha = cfg.los_alpha if los else cfg.nlos_alpha
    chi = 1.0 if los else cfg.nlos_factor
    h = cfg.beta0 * (distance_m ** (-alpha)) * chi
    snr = power_w * h / noise_watts(cfg)
    return cfg.bandwidth_mhz * math.log2(1.0 + snr)


def is_blocked(term: Terminal, gw: Gateway, blockers: Sequence[Blocker]) -> bool:
    return any(point_segment_distance(b.pos, term.pos, gw.pos) <= b.radius for b in blockers)


def will_be_blocked(term: Terminal, gw: Gateway, blockers: Sequence[Blocker], cfg: Config, steps: int) -> bool:
    for blocker in blockers:
        pred = blocker.predicted(cfg.dt, steps, cfg.area_x, cfg.area_y)
        if point_segment_distance(pred, term.pos, gw.pos) <= blocker.radius:
            return True
    return False


def direct_rate(term: Terminal, gw: Gateway, blockers: Sequence[Blocker], cfg: Config) -> float:
    blocked = is_blocked(term, gw, blockers)
    rate = rate_mbps(term.pos.distance(gw.pos), not blocked, cfg.terminal_power_w, cfg)
    return rate if (not blocked and rate >= cfg.min_rate_mbps) else 0.0


def has_direct_path(term: Terminal, gateways: Sequence[Gateway], blockers: Sequence[Blocker], cfg: Config) -> bool:
    return any(direct_rate(term, gw, blockers, cfg) > 0 for gw in gateways)


def clone_blockers(blockers: Sequence[Blocker]) -> List[Blocker]:
    return [
        Blocker(Vec2(blocker.pos.x, blocker.pos.y), Vec2(blocker.vel.x, blocker.vel.y), blocker.radius)
        for blocker in blockers
    ]


def direct_outage_duration(
    term: Terminal,
    gateways: Sequence[Gateway],
    blockers: Sequence[Blocker],
    cfg: Config,
    max_steps: int,
) -> float:
    if has_direct_path(term, gateways, blockers, cfg):
        return 0.0
    sim_blockers = clone_blockers(blockers)
    duration = 0.0
    for _ in range(max_steps):
        duration += cfg.dt
        for blocker in sim_blockers:
            blocker.step(cfg.dt, cfg.area_x, cfg.area_y)
        if has_direct_path(term, gateways, sim_blockers, cfg):
            return duration
    return duration


def uav_rate_from_terminal_at(term: Terminal, pos: Vec2, altitude_m: float, cfg: Config) -> float:
    ground = term.pos.distance(pos)
    dist = math.hypot(ground, altitude_m)
    return rate_mbps(dist, True, cfg.terminal_power_w, cfg)


def uav_rate_to_gateway_at(pos: Vec2, altitude_m: float, gw: Gateway, cfg: Config) -> float:
    ground = pos.distance(gw.pos)
    dist = math.hypot(ground, altitude_m)
    return rate_mbps(dist, True, cfg.uav_power_w, cfg)


def uav_rate_from_terminal(term: Terminal, uav: UAV, cfg: Config) -> float:
    return uav_rate_from_terminal_at(term, uav.pos, uav.altitude_m, cfg)


def uav_rate_to_gateway(uav: UAV, gw: Gateway, cfg: Config) -> float:
    return uav_rate_to_gateway_at(uav.pos, uav.altitude_m, gw, cfg)


def limit_vec(vec: Vec2, max_norm: float) -> Vec2:
    norm = math.hypot(vec.x, vec.y)
    if norm <= max_norm or norm <= 1e-12:
        return vec
    scale = max_norm / norm
    return Vec2(vec.x * scale, vec.y * scale)


def next_uav_state(uav: UAV, target: Vec2, cfg: Config) -> Tuple[Vec2, Vec2, float]:
    dx = target.x - uav.pos.x
    dy = target.y - uav.pos.y
    dist = math.hypot(dx, dy)
    if dist <= 1e-9:
        desired_vel = Vec2(0.0, 0.0)
    else:
        desired_vel = Vec2(cfg.uav_speed * dx / dist, cfg.uav_speed * dy / dist)
    dv = limit_vec(Vec2(desired_vel.x - uav.vel.x, desired_vel.y - uav.vel.y), cfg.uav_accel * cfg.dt)
    new_vel = limit_vec(Vec2(uav.vel.x + dv.x, uav.vel.y + dv.y), cfg.uav_speed)
    new_pos = Vec2(uav.pos.x + new_vel.x * cfg.dt, uav.pos.y + new_vel.y * cfg.dt)
    clamped_x = min(max(new_pos.x, 0.0), cfg.area_x)
    clamped_y = min(max(new_pos.y, 0.0), cfg.area_y)
    if clamped_x != new_pos.x:
        new_vel = Vec2(0.0, new_vel.y)
    if clamped_y != new_pos.y:
        new_vel = Vec2(new_vel.x, 0.0)
    new_pos = Vec2(clamped_x, clamped_y)
    move_dist = uav.pos.distance(new_pos)
    energy = cfg.uav_move_energy_j_per_m * move_dist
    return new_pos, new_vel, energy


def move_uav_towards(uav: UAV, target: Vec2, cfg: Config) -> float:
    new_pos, new_vel, energy = next_uav_state(uav, target, cfg)
    uav.pos = new_pos
    uav.vel = new_vel
    uav.energy_j -= energy
    return energy


def make_world(cfg: Config) -> Tuple[List[Terminal], List[Gateway], List[Blocker], UAV]:
    rng = random.Random(cfg.seed)
    terminals = []
    hotspot_count = max(1, int(round(cfg.terminals * cfg.hotspot_fraction)))
    hotspot_ids = set(rng.sample(range(cfg.terminals), hotspot_count))
    for i in range(cfg.terminals):
        task_weight = cfg.hotspot_weight if i in hotspot_ids else cfg.background_weight
        terminals.append(
            Terminal(
                i,
                Vec2(rng.uniform(3, cfg.area_x - 3), rng.uniform(3, cfg.area_y - 3)),
                rng.uniform(cfg.local_cpu_min_ghz, cfg.local_cpu_max_ghz),
                task_weight,
            )
        )
    gateways = []
    for i in range(cfg.gateways):
        x = cfg.area_x * (i + 1) / (cfg.gateways + 1)
        y = 8.0 if i % 2 == 0 else cfg.area_y - 8.0
        gateways.append(Gateway(i, Vec2(x, y), rng.uniform(cfg.gateway_cpu_min_ghz, cfg.gateway_cpu_max_ghz)))
    blockers = []
    for _ in range(cfg.blockers):
        angle = rng.uniform(0, 2 * math.pi)
        speed = rng.uniform(0.5 * cfg.blocker_speed, 1.5 * cfg.blocker_speed)
        blockers.append(
            Blocker(
                Vec2(rng.uniform(0, cfg.area_x), rng.uniform(0, cfg.area_y)),
                Vec2(speed * math.cos(angle), speed * math.sin(angle)),
                rng.uniform(0.5 * cfg.blocker_radius, 1.5 * cfg.blocker_radius),
            )
        )
    uav = UAV(
        pos=Vec2(cfg.area_x / 2.0, cfg.area_y / 2.0),
        vel=Vec2(0.0, 0.0),
        altitude_m=cfg.uav_altitude,
        speed_mps=cfg.uav_speed,
        accel_mps2=cfg.uav_accel,
        cache_capacity_mbit=cfg.uav_cache_mbit,
        energy_j=120000.0,
        min_energy_j=5000.0,
    )
    return terminals, gateways, blockers, uav


def generate_tasks(
    rng: random.Random,
    cfg: Config,
    terminals: Sequence[Terminal],
    gateways: Sequence[Gateway],
    blockers: Sequence[Blocker],
    slot: int,
    start_idx: int,
) -> List[Task]:
    now = slot * cfg.dt
    tasks: List[Task] = []
    idx = start_idx
    burst_factor = 1.0
    if cfg.burst_period > 0 and (slot % cfg.burst_period) < cfg.burst_width:
        burst_factor = cfg.burst_multiplier
    for term in terminals:
        arrival_prob = min(0.95, cfg.task_prob * term.task_weight * burst_factor)
        if rng.random() > arrival_prob:
            continue
        direct_available = has_direct_path(term, gateways, blockers, cfg)
        data_mbit = rng.uniform(cfg.task_data_min_mbit, cfg.task_data_max_mbit)
        cycles_g = rng.uniform(cfg.task_cycles_min_g, cfg.task_cycles_max_g)
        deadline_s = rng.uniform(cfg.task_deadline_min_s, cfg.task_deadline_max_s)
        direct_blockage_duration_s = 0.0
        if not direct_available:
            max_steps = max(1, int(math.ceil(cfg.task_deadline_max_s / cfg.dt)) + 1)
            direct_blockage_duration_s = direct_outage_duration(term, gateways, blockers, cfg, max_steps)
        hard_without_uav = (
            not direct_available
            and direct_blockage_duration_s > deadline_s
            and cycles_g / term.local_cpu_ghz > deadline_s
        )
        tasks.append(
            Task(
                idx=idx,
                terminal=term.idx,
                data_mbit=data_mbit,
                cycles_g=cycles_g,
                deadline_s=deadline_s,
                priority=rng.randint(1, 5),
                created_s=now,
                affected_by_blockage=not direct_available,
                direct_blockage_duration_s=direct_blockage_duration_s,
                hard_without_uav=hard_without_uav,
            )
        )
        idx += 1
    return tasks


def completion_direct(task: Task, term: Terminal, gw: Gateway, blockers: Sequence[Blocker], cfg: Config) -> Optional[float]:
    rate = direct_rate(term, gw, blockers, cfg)
    if rate <= 0:
        return None
    compute = task.cycles_g / gw.cpu_ghz
    return task.data_mbit / rate + gw.queue_s + compute


def completion_relay(task: Task, term: Terminal, uav: UAV, gw: Gateway, cfg: Config) -> Optional[float]:
    r1 = uav_rate_from_terminal(term, uav, cfg)
    r2 = uav_rate_to_gateway(uav, gw, cfg)
    if r1 < cfg.min_rate_mbps or r2 < cfg.min_rate_mbps:
        return None
    compute = task.cycles_g / gw.cpu_ghz
    return task.data_mbit / r1 + task.data_mbit / r2 + gw.queue_s + compute


def completion_static_relay(
    task: Task,
    term: Terminal,
    relay: UAV,
    gw: Gateway,
    blockers: Sequence[Blocker],
    cfg: Config,
) -> Optional[float]:
    blocked_up = any(point_segment_distance(blocker.pos, term.pos, relay.pos) <= blocker.radius for blocker in blockers)
    blocked_down = any(point_segment_distance(blocker.pos, relay.pos, gw.pos) <= blocker.radius for blocker in blockers)
    if blocked_up or blocked_down:
        return None
    r1 = rate_mbps(term.pos.distance(relay.pos), True, cfg.terminal_power_w, cfg)
    r2 = rate_mbps(relay.pos.distance(gw.pos), True, cfg.uav_power_w, cfg)
    if r1 < cfg.min_rate_mbps or r2 < cfg.min_rate_mbps:
        return None
    compute = task.cycles_g / gw.cpu_ghz
    return task.data_mbit / r1 + task.data_mbit / r2 + gw.queue_s + compute


def local_delay(task: Task, term: Terminal) -> float:
    return task.cycles_g / term.local_cpu_ghz


def task_delay_cost(task: Task, delay: float, cfg: Config) -> float:
    return task.priority * (delay / max(task.deadline_s, 1e-6))


def task_drop_cost(task: Task, cfg: Config) -> float:
    return task.priority * cfg.drop_penalty


def relay_delay_at_pos(task: Task, term: Terminal, pos: Vec2, altitude_m: float, gw: Gateway, cfg: Config) -> Optional[float]:
    r1 = uav_rate_from_terminal_at(term, pos, altitude_m, cfg)
    r2 = uav_rate_to_gateway_at(pos, altitude_m, gw, cfg)
    if r1 < cfg.min_rate_mbps or r2 < cfg.min_rate_mbps:
        return None
    compute = task.cycles_g / gw.cpu_ghz
    return task.data_mbit / r1 + task.data_mbit / r2 + gw.queue_s + compute


def estimated_recovery_cost_at_pos(
    pos: Vec2,
    cfg: Config,
    terminals: Sequence[Terminal],
    gateways: Sequence[Gateway],
    blockers: Sequence[Blocker],
    active_tasks: Sequence[Task],
) -> float:
    total = 0.0
    for task in active_tasks:
        term = terminals[task.terminal]
        direct_options = [(completion_direct(task, term, gw, blockers, cfg), gw) for gw in gateways]
        direct_feasible = [d for d, _ in direct_options if d is not None and d <= task.deadline_s]
        if direct_feasible:
            total += task_delay_cost(task, min(direct_feasible), cfg)
            continue
        predicted = blockage_risk(term, gateways, blockers, cfg)
        if predicted <= 0.0 and not task.affected_by_blockage:
            continue
        relay_delays = [
            delay
            for gw in gateways
            for delay in [relay_delay_at_pos(task, term, pos, cfg.uav_altitude, gw, cfg)]
            if delay is not None and delay <= task.deadline_s
        ]
        if relay_delays:
            total += task_delay_cost(task, min(relay_delays), cfg)
        else:
            total += task_drop_cost(task, cfg)
    return total


def blockage_risk(term: Terminal, gateways: Sequence[Gateway], blockers: Sequence[Blocker], cfg: Config) -> float:
    for step in range(1, cfg.lookahead_slots + 1):
        if any(will_be_blocked(term, gw, blockers, cfg, step) for gw in gateways):
            return 1.0 / step
    return 0.0


def update_uav_position(
    method: str,
    cfg: Config,
    terminals: Sequence[Terminal],
    gateways: Sequence[Gateway],
    blockers: Sequence[Blocker],
    uav: UAV,
    active_tasks: Sequence[Task],
    metrics: Metrics,
) -> None:
    if method in {"direct_only", "nearest_gateway", "deadline_no_uav", "fixed_uav", "static_relay"}:
        return
    target: Optional[Vec2] = None
    if method == "mbrcs":
        scored: List[Tuple[float, Terminal]] = []
        for task in active_tasks:
            term = terminals[task.terminal]
            direct_available = any(direct_rate(term, gw, blockers, cfg) > 0 for gw in gateways)
            predicted = blockage_risk(term, gateways, blockers, cfg)
            if direct_available and predicted == 0:
                continue
            score = (
                0.35 * predicted
                + 0.25 * (0.0 if direct_available else 1.0)
                + 0.20 * (task.priority / 5.0)
                + 0.20 * (1.0 / (task.deadline_s + 1e-6))
            )
            scored.append((score, term))
        scored.sort(key=lambda item: item[0], reverse=True)
        candidates = [uav.pos, Vec2(cfg.area_x / 2.0, cfg.area_y / 2.0)]
        top = scored[: cfg.target_set_size]
        if top:
            weight = sum(score for score, _ in top)
            if weight > 1e-9:
                candidates.append(
                    Vec2(
                        sum(score * term.pos.x for score, term in top) / weight,
                        sum(score * term.pos.y for score, term in top) / weight,
                    )
                )
            candidates.extend(term.pos for _, term in top)
        best_score: Optional[float] = None
        for candidate in candidates:
            next_pos, _, move_energy = next_uav_state(uav, candidate, cfg)
            recovery_cost = estimated_recovery_cost_at_pos(next_pos, cfg, terminals, gateways, blockers, active_tasks)
            objective = cfg.lyapunov_v * recovery_cost + uav.energy_deficit_z * move_energy
            if best_score is None or objective < best_score:
                best_score = objective
                target = candidate
    elif method == "uav_relay_greedy":
        disconnected = [
            terminals[t.terminal]
            for t in active_tasks
            if not any(direct_rate(terminals[t.terminal], gw, blockers, cfg) > 0 for gw in gateways)
        ]
        if disconnected:
            target = min(disconnected, key=lambda term: term.pos.distance(uav.pos)).pos
    else:
        scored: List[Tuple[float, Terminal]] = []
        for task in active_tasks:
            term = terminals[task.terminal]
            direct_available = any(direct_rate(term, gw, blockers, cfg) > 0 for gw in gateways)
            predicted = blockage_risk(term, gateways, blockers, cfg)
            if direct_available and predicted == 0:
                continue
            theta = 0.0 if method == "no_blockage_risk" else predicted
            score = (
                0.30 * theta
                + 0.25 * (0.0 if direct_available else 1.0)
                + 0.15 * (task.data_mbit / 400.0)
                + 0.15 * (task.priority / 5.0)
                + 0.15 * (1.0 / (task.deadline_s + 1e-6))
            )
            scored.append((score, term))
        scored.sort(key=lambda item: item[0], reverse=True)
        top = scored[: cfg.target_set_size]
        if top:
            weight = sum(score for score, _ in top)
            if weight > 1e-9:
                target = Vec2(
                    sum(score * term.pos.x for score, term in top) / weight,
                    sum(score * term.pos.y for score, term in top) / weight,
                )
    if target is None:
        target = Vec2(cfg.area_x / 2.0, cfg.area_y / 2.0)
    energy = move_uav_towards(uav, target, cfg)
    metrics.uav_energy_j += energy
    metrics.uav_move_energy_j += energy


def forward_cache(
    cfg: Config,
    gateways: Sequence[Gateway],
    uav: UAV,
    now: float,
    metrics: Metrics,
) -> None:
    remaining: List[CachedTask] = []
    for item in sorted(uav.cache, key=lambda c: (c.task.expire_s, -c.task.priority)):
        task = item.task
        if now >= task.expire_s:
            mark_failure(task, metrics)
            continue
        gw = gateways[item.gateway]
        rate = uav_rate_to_gateway(uav, gw, cfg)
        compute = task.cycles_g / gw.cpu_ghz
        delay = task.data_mbit / rate + gw.queue_s + compute if rate >= cfg.min_rate_mbps else math.inf
        if now + delay <= task.expire_s and uav.energy_j > uav.min_energy_j:
            gw.queue_s += compute
            tx_energy = cfg.uav_power_w * (task.data_mbit / rate)
            store_energy = cfg.uav_store_energy_j_per_mbit_s * uav.cache_load_mbit * cfg.dt
            uav.energy_j -= tx_energy + store_energy
            metrics.uav_energy_j += tx_energy + store_energy
            metrics.uav_tx_energy_j += tx_energy
            metrics.uav_store_energy_j += store_energy
            metrics.cache_forwarded += 1
            complete_task(task, now + delay - task.created_s, "cache", gw, metrics)
        else:
            remaining.append(item)
    uav.cache = remaining


def cache_candidate(
    task: Task,
    term: Terminal,
    gateways: Sequence[Gateway],
    uav: UAV,
    cfg: Config,
    now: float,
    oracle: bool = False,
) -> Optional[Tuple[int, float, float]]:
    upload_rate = uav_rate_from_terminal(term, uav, cfg)
    if upload_rate < cfg.min_rate_mbps:
        return None
    if uav.cache_load_mbit + task.data_mbit > uav.cache_capacity_mbit:
        return None
    upload_delay = task.data_mbit / upload_rate
    best: Optional[Tuple[int, float, float]] = None
    for gw in gateways:
        wait_slots = 0 if oracle else min(
            cfg.lookahead_slots,
            max(0, int(math.ceil(uav.pos.distance(gw.pos) / max(cfg.uav_speed * cfg.dt, 1e-6)))),
        )
        future_pos = uav.pos.move_towards(gw.pos, cfg.uav_speed * cfg.dt * wait_slots)
        fwd_rate = uav_rate_to_gateway_at(future_pos, uav.altitude_m, gw, cfg)
        if fwd_rate < cfg.min_rate_mbps:
            continue
        wait = wait_slots * cfg.dt
        compute = task.cycles_g / gw.cpu_ghz
        delay = upload_delay + wait + task.data_mbit / fwd_rate + gw.queue_s + compute
        if now + delay <= task.expire_s and (best is None or delay < best[1]):
            best = (gw.idx, delay, fwd_rate)
    return best


def urgency(task: Task, term: Terminal, gateways: Sequence[Gateway], blockers: Sequence[Blocker], cfg: Config, method: str) -> float:
    direct_available = any(direct_rate(term, gw, blockers, cfg) > 0 for gw in gateways)
    theta = blockage_risk(term, gateways, blockers, cfg)
    if method == "no_blockage_risk":
        theta = 0.0
    return (
        0.30 * (task.priority / 5.0)
        + 0.20 * (1.0 / (task.deadline_s + 1e-6))
        + 0.20 * (0.0 if direct_available else 1.0)
        + 0.20 * theta
        + 0.10 * (task.data_mbit / 400.0)
    )


def mark_failure(task: Task, metrics: Metrics) -> None:
    metrics.failed += 1
    metrics.dropped_mbit += task.data_mbit
    if task.affected_by_blockage:
        metrics.blocked_failures += 1


def complete_task(task: Task, delay: float, mode: str, gw: Optional[Gateway], metrics: Metrics) -> None:
    metrics.completed += 1
    metrics.weighted_completed += task.priority
    metrics.success_mbit += task.data_mbit
    if mode == "direct":
        metrics.direct_mbit += task.data_mbit
    elif mode == "local":
        metrics.local_mbit += task.data_mbit
    elif mode == "relay":
        metrics.relay_mbit += task.data_mbit
    elif mode == "cache":
        metrics.cache_mbit += task.data_mbit
    metrics.delay_sum_s += delay
    if gw is not None:
        gw.queue_s += task.cycles_g / gw.cpu_ghz
    if task.affected_by_blockage and mode in {"relay", "cache"}:
        metrics.recovered_blocked += 1
    if task.hard_without_uav and mode in {"relay", "cache"}:
        metrics.hard_blocked_recovered += 1
        metrics.hard_recovered_mbit += task.data_mbit


def schedule_tasks(
    method: str,
    cfg: Config,
    terminals: Sequence[Terminal],
    gateways: Sequence[Gateway],
    blockers: Sequence[Blocker],
    uav: UAV,
    tasks: Sequence[Task],
    now: float,
    metrics: Metrics,
) -> None:
    if method in {"direct_only", "nearest_gateway", "uav_relay_greedy"}:
        ordered = list(tasks)
    elif method == "oracle_lookahead":
        ordered = sorted(tasks, key=lambda t: (t.deadline_s, -t.priority))
    else:
        ordered = sorted(tasks, key=lambda t: urgency(t, terminals[t.terminal], gateways, blockers, cfg, method), reverse=True)

    for task in ordered:
        term = terminals[task.terminal]
        if task.affected_by_blockage:
            metrics.affected_by_blockage += 1
        if task.hard_without_uav:
            metrics.hard_blocked_tasks += 1

        direct_options = [(completion_direct(task, term, gw, blockers, cfg), gw) for gw in gateways]
        direct_options = [(d, gw) for d, gw in direct_options if d is not None]

        if method == "nearest_gateway":
            nearest = sorted(gateways, key=lambda gw: term.pos.distance(gw.pos))
            for gw in nearest:
                delay = completion_direct(task, term, gw, blockers, cfg)
                if delay is not None and delay <= task.deadline_s:
                    complete_task(task, delay, "direct", gw, metrics)
                    break
            else:
                mark_failure(task, metrics)
            continue

        if method == "direct_only":
            best = min(direct_options, default=None, key=lambda item: item[0])
            if best and best[0] <= task.deadline_s:
                complete_task(task, best[0], "direct", best[1], metrics)
            else:
                mark_failure(task, metrics)
            continue

        if method == "oracle_lookahead":
            candidates: List[Tuple[float, str, Optional[Gateway]]] = []
            for delay, gw in direct_options:
                candidates.append((delay, "direct", gw))
            for gw in gateways:
                relay_delay = completion_relay(task, term, uav, gw, cfg)
                if relay_delay is not None:
                    candidates.append((relay_delay, "relay", gw))
            cache = cache_candidate(task, term, gateways, uav, cfg, now, oracle=True)
            if cache is not None:
                candidates.append((cache[1], "cache", gateways[cache[0]]))
            candidates.append((local_delay(task, term), "local", None))
            feasible = [(d, m, gw) for d, m, gw in candidates if d <= task.deadline_s]
            if not feasible:
                mark_failure(task, metrics)
                continue
            delay, mode, gw = min(feasible, key=lambda item: item[0])
            if mode == "cache" and gw is not None:
                uav.cache.append(CachedTask(task, task.data_mbit / uav_rate_from_terminal(term, uav, cfg), gw.idx))
                metrics.cached += 1
            else:
                complete_task(task, delay, mode, gw, metrics)
            continue

        best_direct = min(direct_options, default=None, key=lambda item: item[0])
        if best_direct and best_direct[0] <= task.deadline_s and method != "mbrcs":
            complete_task(task, best_direct[0], "direct", best_direct[1], metrics)
            continue

        if method == "mbrcs":
            candidates: List[Tuple[float, float, float, float, str, Optional[Gateway], Optional[int]]] = []
            for delay, gw in direct_options:
                if delay <= task.deadline_s:
                    cost = task_delay_cost(task, delay, cfg)
                    candidates.append((cfg.lyapunov_v * cost, cost, delay, 0.0, "direct", gw, None))
            for gw in gateways:
                relay_delay = completion_relay(task, term, uav, gw, cfg)
                if relay_delay is None or relay_delay > task.deadline_s:
                    continue
                fwd_rate = max(uav_rate_to_gateway(uav, gw, cfg), 1e-9)
                relay_energy = cfg.uav_power_w * (task.data_mbit / fwd_rate)
                if uav.energy_j - relay_energy <= uav.min_energy_j:
                    continue
                cost = task_delay_cost(task, relay_delay, cfg)
                objective = cfg.lyapunov_v * cost + uav.energy_deficit_z * relay_energy
                candidates.append((objective, cost, relay_delay, relay_energy, "relay", gw, None))
            cache = cache_candidate(task, term, gateways, uav, cfg, now, oracle=False)
            if cache is not None:
                gw_idx, cache_delay, fwd_rate = cache
                gw = gateways[gw_idx]
                fwd_energy = cfg.uav_power_w * (task.data_mbit / fwd_rate)
                store_energy = cfg.uav_store_energy_j_per_mbit_s * (uav.cache_load_mbit + task.data_mbit) * max(cache_delay, cfg.dt)
                cache_energy = fwd_energy + store_energy
                if uav.energy_j - cache_energy > uav.min_energy_j:
                    cost = task_delay_cost(task, cache_delay, cfg)
                    objective = cfg.lyapunov_v * cost + uav.energy_deficit_z * cache_energy
                    candidates.append((objective, cost, cache_delay, cache_energy, "cache", gw, gw_idx))
            local = local_delay(task, term)
            if local <= task.deadline_s:
                cost = task_delay_cost(task, local, cfg)
                candidates.append((cfg.lyapunov_v * cost, cost, local, 0.0, "local", None, None))
            drop_cost = task_drop_cost(task, cfg)
            candidates.append((cfg.lyapunov_v * drop_cost, drop_cost, task.deadline_s, 0.0, "drop", None, None))

            _, chosen_cost, chosen_delay, chosen_energy, mode, gw, gw_idx = min(candidates, key=lambda item: item[0])
            metrics.slot_cost_sum += chosen_cost
            if mode == "drop":
                mark_failure(task, metrics)
            elif mode == "cache" and gw_idx is not None:
                upload_delay = task.data_mbit / uav_rate_from_terminal(term, uav, cfg)
                uav.cache.append(CachedTask(task, upload_delay, gw_idx))
                metrics.cached += 1
            else:
                if mode == "relay":
                    uav.energy_j -= chosen_energy
                    metrics.uav_energy_j += chosen_energy
                    metrics.uav_tx_energy_j += chosen_energy
                complete_task(task, chosen_delay, mode, gw, metrics)
            continue

        relay_allowed = method not in {"deadline_no_uav", "cache_only"}
        cache_allowed = method in {"cache_only", "fixed_uav", "relay_cache_greedy", "no_blockage_risk", "mbrcs"}
        if method in {
            "uav_relay_greedy",
            "static_relay",
            "relay_only",
            "relay_cache_greedy",
            "fixed_uav",
            "no_blockage_risk",
            "mbrcs",
        } and relay_allowed:
            if method == "static_relay":
                relay_options = [(completion_static_relay(task, term, uav, gw, blockers, cfg), gw) for gw in gateways]
            else:
                relay_options = [(completion_relay(task, term, uav, gw, cfg), gw) for gw in gateways]
            relay_options = [(d, gw) for d, gw in relay_options if d is not None]
            best_relay = min(relay_options, default=None, key=lambda item: item[0])
            if best_relay and best_relay[0] <= task.deadline_s and uav.energy_j > uav.min_energy_j:
                tx_energy = cfg.uav_power_w * (task.data_mbit / max(uav_rate_to_gateway(uav, best_relay[1], cfg), 1e-9))
                uav.energy_j -= tx_energy
                metrics.uav_energy_j += tx_energy
                metrics.uav_tx_energy_j += tx_energy
                complete_task(task, best_relay[0], "relay", best_relay[1], metrics)
                continue

        if cache_allowed:
            cache = cache_candidate(task, term, gateways, uav, cfg, now, oracle=False)
            if cache is not None and uav.energy_j > uav.min_energy_j:
                upload_delay = task.data_mbit / uav_rate_from_terminal(term, uav, cfg)
                uav.cache.append(CachedTask(task, upload_delay, cache[0]))
                metrics.cached += 1
                continue

        if method != "uav_relay_greedy":
            delay = local_delay(task, term)
            if delay <= task.deadline_s:
                complete_task(task, delay, "local", None, metrics)
                continue
        mark_failure(task, metrics)


def simulate(method: str, cfg: Config, trace_rows: Optional[List[Dict[str, float | int | str]]] = None) -> Metrics:
    rng = random.Random(cfg.seed + 100003)
    terminals, gateways, blockers, uav = make_world(cfg)
    metrics = Metrics(
        method=method,
        seed=cfg.seed,
        blocker_count=cfg.blockers,
        lyapunov_v=cfg.lyapunov_v if method == "mbrcs" else 0.0,
        energy_avg_j=cfg.energy_avg_j if method == "mbrcs" else 0.0,
    )
    task_idx = 0
    start = time.perf_counter()
    for slot in range(cfg.slots):
        now = slot * cfg.dt
        energy_before = metrics.uav_energy_j
        cost_before = metrics.slot_cost_sum
        completed_before = metrics.completed
        failed_before = metrics.failed
        for gw in gateways:
            gw.queue_s = max(0.0, gw.queue_s - cfg.dt)
        for blocker in blockers:
            blocker.step(cfg.dt, cfg.area_x, cfg.area_y)
        tasks = generate_tasks(rng, cfg, terminals, gateways, blockers, slot, task_idx)
        task_idx += len(tasks)
        for task in tasks:
            metrics.tasks += 1
            metrics.weighted_total += task.priority
            metrics.generated_mbit += task.data_mbit
            if task.hard_without_uav:
                metrics.hard_blocked_mbit += task.data_mbit
        update_uav_position(method, cfg, terminals, gateways, blockers, uav, tasks, metrics)
        if method in {"cache_only", "fixed_uav", "relay_cache_greedy", "no_blockage_risk", "oracle_lookahead", "mbrcs"}:
            forward_cache(cfg, gateways, uav, now, metrics)
        schedule_tasks(method, cfg, terminals, gateways, blockers, uav, tasks, now, metrics)
        if method not in {"direct_only", "nearest_gateway", "deadline_no_uav", "static_relay"}:
            hover_energy = cfg.uav_hover_power_w * cfg.dt
            uav.energy_j -= hover_energy
            metrics.uav_energy_j += hover_energy
            metrics.uav_hover_energy_j += hover_energy
        slot_energy = metrics.uav_energy_j - energy_before
        metrics.slot_energy_sum_j += slot_energy
        metrics.slot_count += 1
        if method == "mbrcs":
            uav.energy_deficit_z = max(uav.energy_deficit_z + slot_energy - cfg.energy_avg_j, 0.0)
            metrics.z_sum += uav.energy_deficit_z
            metrics.z_max = max(metrics.z_max, uav.energy_deficit_z)
            metrics.z_final = uav.energy_deficit_z
        if trace_rows is not None and method == "mbrcs":
            trace_rows.append(
                {
                    "method": method,
                    "seed": cfg.seed,
                    "blocker_count": cfg.blockers,
                    "lyapunov_v": cfg.lyapunov_v,
                    "energy_avg_j": cfg.energy_avg_j,
                    "slot": slot,
                    "time_s": now,
                    "tasks": len(tasks),
                    "completed_delta": metrics.completed - completed_before,
                    "failed_delta": metrics.failed - failed_before,
                    "z": uav.energy_deficit_z,
                    "slot_energy_j": slot_energy,
                    "slot_cost": metrics.slot_cost_sum - cost_before,
                    "cum_energy_j": metrics.uav_energy_j,
                    "cache_load_mbit": uav.cache_load_mbit,
                    "avg_delay_so_far_s": metrics.delay_sum_s / metrics.completed if metrics.completed else 0.0,
                }
            )
    final_time = cfg.slots * cfg.dt
    for item in list(uav.cache):
        if final_time >= item.task.expire_s:
            mark_failure(item.task, metrics)
        else:
            mark_failure(item.task, metrics)
    metrics.runtime_ms = (time.perf_counter() - start) * 1000.0 / cfg.slots
    return metrics


def run_suite(
    args: argparse.Namespace,
    trace_rows: Optional[List[Dict[str, float | int | str]]] = None,
) -> List[Dict[str, float | int | str]]:
    rows: List[Dict[str, float | int | str]] = []
    blocker_counts = [int(x) for x in args.blockers.split(",")]
    methods = METHODS if args.methods == "all" else [m.strip() for m in args.methods.split(",") if m.strip()]
    v_values = [args.lyapunov_v]
    if args.v_values:
        v_values = [float(x) for x in args.v_values.split(",") if x.strip()]
    for lyapunov_v in v_values:
        for blocker_count in blocker_counts:
            for seed in range(args.seed, args.seed + args.seeds):
                for method in methods:
                    cfg = Config(
                        area_x=args.area_x,
                        area_y=args.area_y,
                        slots=args.slots,
                        terminals=args.terminals,
                        gateways=args.gateways,
                        blockers=blocker_count,
                        blocker_speed=args.blocker_speed,
                        blocker_radius=args.blocker_radius,
                        task_prob=args.task_prob,
                        task_data_min_mbit=args.task_data_min,
                        task_data_max_mbit=args.task_data_max,
                        task_cycles_min_g=args.task_cycles_min,
                        task_cycles_max_g=args.task_cycles_max,
                        task_deadline_min_s=args.task_deadline_min,
                        task_deadline_max_s=args.task_deadline_max,
                        local_cpu_min_ghz=args.local_cpu_min,
                        local_cpu_max_ghz=args.local_cpu_max,
                        gateway_cpu_min_ghz=args.gateway_cpu_min,
                        gateway_cpu_max_ghz=args.gateway_cpu_max,
                        hotspot_fraction=args.hotspot_fraction,
                        hotspot_weight=args.hotspot_weight,
                        background_weight=args.background_weight,
                        burst_period=args.burst_period,
                        burst_width=args.burst_width,
                        burst_multiplier=args.burst_multiplier,
                        uav_speed=args.uav_speed,
                        uav_accel=args.uav_accel,
                        uav_altitude=min(max(args.uav_altitude, 3.0), 8.0),
                        uav_cache_mbit=args.uav_cache,
                        uav_hover_power_w=args.uav_hover_power,
                        uav_move_energy_j_per_m=args.uav_move_energy_per_m,
                        uav_store_energy_j_per_mbit_s=args.uav_store_energy_per_mbit_s,
                        min_rate_mbps=args.min_rate,
                        lookahead_slots=args.lookahead,
                        lyapunov_v=lyapunov_v,
                        energy_avg_j=args.energy_avg,
                        drop_penalty=args.drop_penalty,
                        seed=seed,
                    )
                    trace_sink = trace_rows if method == "mbrcs" else None
                    rows.append(simulate(method, cfg, trace_sink).as_row())
    return rows


def write_csv(rows: Sequence[Dict[str, float | int | str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run MBRCS simulation experiments.")
    parser.add_argument("--out", default="experiments/results/mbrcs_results.csv")
    parser.add_argument("--trace-out", default="")
    parser.add_argument("--methods", default="all")
    parser.add_argument("--blockers", default="5")
    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--area-x", type=float, default=50.0)
    parser.add_argument("--area-y", type=float, default=50.0)
    parser.add_argument("--slots", type=int, default=160)
    parser.add_argument("--terminals", type=int, default=40)
    parser.add_argument("--gateways", type=int, default=4)
    parser.add_argument("--blocker-speed", type=float, default=1.2)
    parser.add_argument("--blocker-radius", type=float, default=1.2)
    parser.add_argument("--task-prob", type=float, default=0.28)
    parser.add_argument("--task-data-min", type=float, default=40.0)
    parser.add_argument("--task-data-max", type=float, default=400.0)
    parser.add_argument("--task-cycles-min", type=float, default=0.5)
    parser.add_argument("--task-cycles-max", type=float, default=5.0)
    parser.add_argument("--task-deadline-min", type=float, default=0.5)
    parser.add_argument("--task-deadline-max", type=float, default=3.0)
    parser.add_argument("--local-cpu-min", type=float, default=0.5)
    parser.add_argument("--local-cpu-max", type=float, default=2.0)
    parser.add_argument("--gateway-cpu-min", type=float, default=20.0)
    parser.add_argument("--gateway-cpu-max", type=float, default=60.0)
    parser.add_argument("--hotspot-fraction", type=float, default=0.25)
    parser.add_argument("--hotspot-weight", type=float, default=2.5)
    parser.add_argument("--background-weight", type=float, default=0.7)
    parser.add_argument("--burst-period", type=int, default=40)
    parser.add_argument("--burst-width", type=int, default=6)
    parser.add_argument("--burst-multiplier", type=float, default=2.2)
    parser.add_argument("--uav-speed", type=float, default=10.0)
    parser.add_argument("--uav-accel", type=float, default=2.0)
    parser.add_argument("--uav-altitude", type=float, default=5.0)
    parser.add_argument("--uav-cache", type=float, default=2400.0)
    parser.add_argument("--uav-hover-power", type=float, default=120.0)
    parser.add_argument("--uav-move-energy-per-m", type=float, default=25.0)
    parser.add_argument("--uav-store-energy-per-mbit-s", type=float, default=1e-5)
    parser.add_argument("--min-rate", type=float, default=5.0)
    parser.add_argument("--lookahead", type=int, default=10)
    parser.add_argument("--lyapunov-v", type=float, default=10.0)
    parser.add_argument("--v-values", default="")
    parser.add_argument("--energy-avg", type=float, default=12.5)
    parser.add_argument("--drop-penalty", type=float, default=12.0)
    args = parser.parse_args()

    trace_rows: Optional[List[Dict[str, float | int | str]]] = [] if args.trace_out else None
    rows = run_suite(args, trace_rows)
    write_csv(rows, Path(args.out))
    if args.trace_out and trace_rows is not None:
        write_csv(trace_rows, Path(args.trace_out))
        print(f"Wrote {len(trace_rows)} trace rows to {args.trace_out}")
    print(f"Wrote {len(rows)} rows to {args.out}")


if __name__ == "__main__":
    main()
