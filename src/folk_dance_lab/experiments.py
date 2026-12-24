"""Small, reproducible network experiments and analytical relaxation comparisons."""

from dataclasses import replace
from functools import partial

import numpy as np

from .forcing import Music
from .metrics import order_parameter, recovery_time, wrap
from .model import Simulation, simulate
from .networks import contact_graph, laplacian, visual_graph


def sweep(n=8, couplings=(0.2, 0.8, 1.6), budget="edge", seed=42, duration=18):
    if n > 24 or len(couplings) > 12 or duration > 60:
        raise ValueError("Public experiment budget exceeded.")
    rng = np.random.default_rng(seed)
    theta0 = rng.uniform(-1, 1, n)
    omega = 2 * np.pi / 4 + rng.normal(0, 0.08, n)
    rows = []
    for kind in ("path", "cycle", "pairs"):
        for k in couplings:
            c = Simulation(
                contact_graph(n, kind),
                visual_graph(n),
                omega,
                theta0,
                kh=float(k),
                kv=0,
                force=0,
                music=Music(kind="none"),
                duration=duration,
                dt=0.1,
                budget=budget,
            )
            r = simulate(c)
            rows.append(
                {
                    "formation": kind,
                    "coupling": float(k),
                    "budget": budget,
                    "tail_mean_R": float(order_parameter(r.theta)[-30:].mean()),
                    "seed": seed,
                    "duration_s": duration,
                }
            )
    return rows


def ensemble_sweep(seeds, map_fn=map, **settings):
    """Repeat the matched sweep over seeds; summarize spread and paired comparisons.

    Each seed draws new natural frequencies and initial phases, shared by all
    formations. Pass an executor's map as map_fn to run seeds in parallel.
    """
    seeds = [int(s) for s in seeds]
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("Provide at least one seed, without repeats.")
    runs = list(map_fn(partial(_seeded_sweep, settings), seeds))
    samples = {}
    for rows in runs:
        for row in rows:
            samples.setdefault((row["formation"], row["coupling"]), []).append(row["tail_mean_R"])
    summary = []
    for (formation, coupling), values in samples.items():
        path = np.array(samples["path", coupling])
        summary.append(
            {
                "formation": formation,
                "coupling": coupling,
                "budget": runs[0][0]["budget"],
                "mean_R": float(np.mean(values)),
                "p05_R": float(np.quantile(values, 0.05)),
                "p95_R": float(np.quantile(values, 0.95)),
                "seeds_above_path": int(np.sum(np.array(values) > path)),
                "seeds": len(seeds),
            }
        )
    return summary


def _seeded_sweep(settings, seed):
    return sweep(seed=seed, **settings)


def eigenmode_experiment(n=8, kind="cycle", coupling=0.8, amplitude=0.02, duration=12):
    h = contact_graph(n, kind)
    values, vectors = np.linalg.eigh(coupling * laplacian(h))
    # Select first nonzero mode; disconnected graphs still have other zero modes.
    mode = int(np.flatnonzero(values > 1e-10)[0])
    vector = vectors[:, mode]
    c = Simulation(
        h,
        visual_graph(n),
        np.ones(n),
        amplitude * vector,
        kh=coupling,
        kv=0,
        force=0,
        music=Music(kind="none"),
        duration=duration,
    )
    r = simulate(c)
    observed = (r.theta - r.t[:, None]) @ vector
    predicted = amplitude * np.exp(-values[mode] * r.t)
    return {
        "t": r.t,
        "observed": observed,
        "predicted": predicted,
        "rate": values[mode],
        "eigenvalues": values,
        "max_absolute_error": float(np.max(np.abs(observed - predicted))),
    }


def perturbation_comparison(config, threshold=0.1, dwell=2):
    if config.kick is None:
        raise ValueError("Enable a perturbation first.")
    perturbed = simulate(config)
    control = simulate(replace(config, kick=None))
    # Evaluate control on the perturbed output grid; it contains one extra event time.
    baseline = np.column_stack(
        [
            np.interp(perturbed.t, control.t, control.theta[:, i])
            for i in range(control.theta.shape[1])
        ]
    )
    delta = wrap(perturbed.theta - baseline)
    # Remove the neutral common phase displacement to measure relative-phase recovery.
    center = np.angle(np.mean(np.exp(1j * delta), axis=1))
    error = np.sqrt(np.mean(wrap(delta - center[:, None]) ** 2, axis=1))
    return perturbed.t, error, recovery_time(perturbed.t, error, config.kick.time, threshold, dwell)
