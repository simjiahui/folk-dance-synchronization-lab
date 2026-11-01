"""Reproduce numerical demonstrations and save measured outputs, without media/data."""

import argparse
import json
from pathlib import Path

import numpy as np

from folk_dance_lab.experiments import eigenmode_experiment, perturbation_comparison, sweep
from folk_dance_lab.forcing import Music
from folk_dance_lab.forecast import benchmark, observables
from folk_dance_lab.io import export_csv, export_json, export_npz
from folk_dance_lab.metrics import entrainment, order_parameter
from folk_dance_lab.model import Kick, Simulation, simulate
from folk_dance_lab.networks import contact_graph, visual_graph


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("outputs/demo"))
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=True)
    n = 8
    rng = np.random.default_rng(42)
    config = Simulation(
        contact_graph(n),
        visual_graph(n),
        2 * np.pi / 4 + rng.normal(0, 0.08, n),
        rng.uniform(-1.7, 1.7, n),
        music=Music(),
        kick=Kick(9.6, 0, 1.2),
    )
    result = simulate(config)
    for name, data in [
        ("simulation.json", export_json(result)),
        ("simulation.npz", export_npz(result)),
        ("trajectory.csv", export_csv(result)),
    ]:
        (output / name).write_bytes(data)
    exp = eigenmode_experiment()
    _, _, recovery = perturbation_comparison(config)
    # Forecast a uniform 0.2-second grid, without the extra perturbation sample.
    times = np.linspace(0, config.duration, int(config.duration / 0.2) + 1)
    sampled = np.column_stack([np.interp(times, result.t, result.theta[:, i]) for i in range(n)])
    f = benchmark(observables(sampled))
    report = {
        "seed": 42,
        "final_order_parameter": float(order_parameter(result.theta)[-1]),
        "eigenmode_rate_s^-1": float(exp["rate"]),
        "eigenmode_max_error": exp["max_absolute_error"],
        "relative_phase_recovery_s": recovery,
        "tail_cycle_plv": entrainment(result.t, result.theta, config.music)["plv"].tolist(),
        "edge_sweep": sweep(budget="edge"),
        "total_sweep": sweep(budget="total"),
        "forecast_scores": f["scores"],
    }
    (output / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
