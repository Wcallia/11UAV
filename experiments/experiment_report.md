# Experiment Report

## Current Status

- Simulator: `experiments/mbrcs_sim.py`
- Dependency status: Python standard library only
- Smoke test: passed
- Quick blocker-density sweep: passed
- Full blocker-density sweep: passed
- Lyapunov V-sweep: passed

## Implemented Baselines

- Direct-Offloading Only
- Greedy Nearest Gateway
- Deadline-Aware Offloading without UAV
- UAV Relay Greedy
- UAV Relay Only
- UAV Cache Only
- Proposed without Blockage-Risk Scoring
- Oracle Look-Ahead Scheduler
- Proposed MBRCS

## Commands Run

```powershell
python .\experiments\mbrcs_sim.py --slots 30 --seeds 1 --blockers 5 --terminals 12 --gateways 3 --out .\experiments\results\smoke.csv
python .\experiments\mbrcs_sim.py --slots 80 --seeds 3 --blockers 5,10,20,30 --terminals 30 --gateways 3 --blocker-radius 3 --task-prob 0.35 --out .\experiments\results\blocker_density_quick.csv
python .\experiments\mbrcs_sim.py --slots 160 --seeds 20 --blockers 5,10,20,30 --terminals 40 --gateways 4 --blocker-radius 3 --task-prob 0.35 --out .\experiments\results\blocker_density_20seed.csv
python .\experiments\mbrcs_sim.py --slots 80 --seeds 20 --blockers 5 --terminals 40 --gateways 4 --blocker-radius 2 --task-prob 0.35 --out .\experiments\results\indoor_blockers_5_20seed.csv
python .\experiments\mbrcs_sim.py --slots 80 --seeds 20 --blockers 10 --terminals 40 --gateways 4 --blocker-radius 2 --task-prob 0.35 --out .\experiments\results\indoor_blockers_10_20seed.csv
python .\experiments\mbrcs_sim.py --slots 80 --seeds 20 --blockers 20 --terminals 40 --gateways 4 --blocker-radius 2 --task-prob 0.35 --out .\experiments\results\indoor_blockers_20_20seed.csv
python .\experiments\mbrcs_sim.py --slots 80 --seeds 20 --blockers 30 --terminals 40 --gateways 4 --blocker-radius 2 --task-prob 0.35 --out .\experiments\results\indoor_blockers_30_20seed.csv
python .\experiments\mbrcs_sim.py --methods mbrcs --slots 500 --seeds 10 --blockers 5 --blocker-radius 5 --v-values 0.01,0.03,0.1,0.3 --energy-avg 0.03 --task-prob 0.25 --min-rate 20 --task-data-min 10 --task-data-max 60 --task-cycles-min 1 --task-cycles-max 2 --task-deadline-min 4 --task-deadline-max 8 --local-cpu-min 0.25 --local-cpu-max 0.5 --trace-out .\experiments\results\lyapunov_v_trace.csv --out .\experiments\results\lyapunov_v_sweep.csv
python .\experiments\plot_lyapunov_results.py --summary .\experiments\results\lyapunov_v_sweep_summary.csv --trace .\experiments\results\lyapunov_v_trace.csv --tradeoff-out .\experiments\results\fig5_v_tradeoff.png --stability-out .\experiments\results\fig3_lyapunov_stability.png --stability-v 0.3
```

## Generated Outputs

- `experiments/results/smoke.csv`
- `experiments/results/blocker_density_quick.csv`
- `experiments/results/blocker_density_quick_summary.csv`
- `experiments/results/blocker_density_20seed.csv`
- `experiments/results/blocker_density_20seed_summary.csv`
- `experiments/results/blocker_density_20seed_by_density.csv`
- `experiments/results/indoor_blocker_density_20seed.csv`
- `experiments/results/indoor_blocker_density_20seed_summary.csv`
- `experiments/results/indoor_blocker_density_20seed_by_density.csv`
- `experiments/results/lyapunov_v_sweep.csv`
- `experiments/results/lyapunov_v_trace.csv`
- `experiments/results/lyapunov_v_sweep_summary.csv`
- `experiments/results/fig3_lyapunov_stability.png`
- `experiments/results/fig5_v_tradeoff.png`

## Lyapunov V-Sweep Summary

With \(E_{avg}=0.03\) J/slot, increasing \(V\) from 0.01 to 0.3 reduced
average task delay from 2.791 s to 2.716 s while increasing average
\(Z(t)\) from 0.778 to 10.818. The completed-task ratio remained above
99.9% across the sweep. The \(V=0.3\) trace shows the virtual queue entering
a bounded fluctuation region near the end of the 500-slot run.

## Notes

The indoor 20-seed blocker-density sweep has been written into the manuscript
results section. Earlier outdoor-scale sweeps are retained only as development
records.
