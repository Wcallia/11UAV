# MBRCS Simulation Experiments

This folder contains the first reproducible simulator for the manuscript
`modified_mobility_blockage_comcom.tex`.

## Quick Smoke Test

```powershell
python .\experiments\mbrcs_sim.py --slots 30 --seeds 1 --blockers 5 --terminals 12 --gateways 3 --out .\experiments\results\smoke.csv
```

## Main Blocker-Density Sweep

```powershell
python .\experiments\mbrcs_sim.py --slots 80 --seeds 20 --blockers 5,10,20,30 --terminals 40 --gateways 4 --blocker-radius 2 --task-prob 0.35 --out .\experiments\results\indoor_blocker_density_20seed.csv
```

## Lyapunov V Sweep

```powershell
python .\experiments\mbrcs_sim.py --methods mbrcs --slots 500 --seeds 10 --blockers 5 --blocker-radius 5 --v-values 0.01,0.03,0.1,0.3 --energy-avg 0.03 --task-prob 0.25 --min-rate 20 --task-data-min 10 --task-data-max 60 --task-cycles-min 1 --task-cycles-max 2 --task-deadline-min 4 --task-deadline-max 8 --local-cpu-min 0.25 --local-cpu-max 0.5 --trace-out .\experiments\results\lyapunov_v_trace.csv --out .\experiments\results\lyapunov_v_sweep.csv
python .\experiments\plot_lyapunov_results.py --summary .\experiments\results\lyapunov_v_sweep_summary.csv --trace .\experiments\results\lyapunov_v_trace.csv --tradeoff-out .\experiments\results\fig5_v_tradeoff.png --stability-out .\experiments\results\fig3_lyapunov_stability.png --stability-v 0.3
```

## Implemented Methods

- `direct_only`
- `nearest_gateway`
- `deadline_no_uav`
- `uav_relay_greedy`
- `relay_only`
- `cache_only`
- `no_blockage_risk`
- `oracle_lookahead`
- `mbrcs`

The CSV output reports task completion ratio, priority-weighted completion,
average delay, mobility-induced connectivity failure ratio, blockage recovery
ratio, cache forwarding success, UAV energy consumption, Lyapunov queue
statistics, and runtime per slot.
