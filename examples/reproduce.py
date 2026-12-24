"""Reproduce the documented numerical results; needs no media or data files."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np

from folk_dance_lab.experiments import (
    eigenmode_experiment,
    ensemble_sweep,
    perturbation_comparison,
)
from folk_dance_lab.forcing import Music
from folk_dance_lab.forecast import Forecaster, benchmark, observables, scores
from folk_dance_lab.io import export_csv, export_json, export_npz
from folk_dance_lab.metrics import entrainment, order_parameter
from folk_dance_lab.model import Kick, Simulation, simulate
from folk_dance_lab.networks import contact_graph, visual_graph
from folk_dance_lab.scenes import stuck_ensemble

SEEDS = range(60)
CIRCLE_SEEDS = range(300)
RESERVOIRS = range(10)
STEP = 0.2  # Forecast sampling interval, seconds.


def demo_config(seed):
    n = 8
    rng = np.random.default_rng(seed)
    return Simulation(
        contact_graph(n),
        visual_graph(n),
        2 * np.pi / 4 + rng.normal(0, 0.08, n),
        rng.uniform(-1.7, 1.7, n),
        music=Music(),
        kick=Kick(9.6, 0, 1.2),
    )


def demo_observations(seed):
    # A uniform grid, without the extra perturbation sample.
    result = simulate(demo_config(seed))
    times = np.linspace(0, result.config.duration, int(result.config.duration / STEP) + 1)
    return observables(np.column_stack([np.interp(times, result.t, x) for x in result.theta.T]))


def forecast_run(seed):
    """Phase errors for one run; the ESN is refitted with several random reservoirs."""
    data = demo_observations(seed)
    split = int(0.8 * len(data))
    rows = benchmark(data, phase_step=Music().omega * STEP)["scores"]
    errors = {row["model"]: row["phase_circular_rmse_rad"] for row in rows}
    errors["esn"] = [
        scores(data[split:], Forecaster("esn", s).fit(data[:split]).predict(len(data) - split))[
            "phase_circular_rmse_rad"
        ]
        for s in RESERVOIRS
    ]
    return errors


def forecast_ensemble(map_fn):
    runs = list(map_fn(forecast_run, SEEDS))
    wins = [np.array(run["esn"]) < run["linear"] for run in runs]
    return {
        "seeds": len(SEEDS),
        "reservoirs_per_seed": len(RESERVOIRS),
        "phase_circular_rmse_rad": {
            name: {
                "median": float(np.median([run[name] for run in runs])),
                "min": float(np.min([run[name] for run in runs])),
                "max": float(np.max([run[name] for run in runs])),
            }
            for name in runs[0]
        },
        "fraction_esn_beats_linear": float(np.mean(wins)),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("outputs/demo"))
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=True)
    config = demo_config(42)
    result = simulate(config)
    for name, data in [
        ("simulation.json", export_json(result)),
        ("simulation.npz", export_npz(result)),
        ("trajectory.csv", export_csv(result)),
    ]:
        (output / name).write_bytes(data)
    exp = eigenmode_experiment()
    _, _, recovery = perturbation_comparison(config)
    with ProcessPoolExecutor() as pool:
        report = {
            "single_run": {
                "seed": 42,
                "final_order_parameter": float(order_parameter(result.theta)[-1]),
                "relative_phase_recovery_s": recovery,
                "tail_cycle_plv": entrainment(result.t, result.theta, config.music)["plv"].tolist(),
            },
            "eigenmode_rate_s^-1": float(exp["rate"]),
            "eigenmode_max_error": exp["max_absolute_error"],
            "edge_ensemble": ensemble_sweep(SEEDS, pool.map, budget="edge"),
            "total_ensemble": ensemble_sweep(SEEDS, pool.map, budget="total"),
            "stuck_circles": stuck_ensemble(CIRCLE_SEEDS, partial(pool.map, chunksize=10)),
            "forecast_ensemble": forecast_ensemble(pool.map),
        }
    (output / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
