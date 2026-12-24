from dataclasses import replace

import numpy as np
import pytest
from numpy.testing import assert_allclose

from folk_dance_lab.experiments import (
    eigenmode_experiment,
    ensemble_sweep,
    perturbation_comparison,
    sweep,
)
from folk_dance_lab.forcing import PATTERNS, Music
from folk_dance_lab.io import (
    export_csv,
    export_json,
    export_npz,
    import_csv,
    import_json,
    import_npz,
)
from folk_dance_lab.metrics import (
    circular_rmse,
    entrainment,
    neighbor_coherence,
    order_parameter,
    phase_slips,
    recovery_time,
    wrap,
)
from folk_dance_lab.model import Kick, Simulation, simulate
from folk_dance_lab.networks import (
    contact_graph,
    coupling_matrix,
    laplacian,
    spectrum,
    validate_adjacency,
    visual_graph,
)


def config(n=4, **kw):
    base = dict(
        h=contact_graph(n),
        v=visual_graph(n),
        omega=np.ones(n),
        theta0=np.linspace(-0.5, 0.5, n),
        music=Music(kind="none"),
        force=0,
        duration=6,
        dt=0.04,
    )
    return Simulation(**(base | kw))


def test_zero_coupling_exact():
    c = config(kh=0, kv=0, omega=np.arange(4) * 0.4)
    r = simulate(c)
    assert_allclose(r.theta, c.theta0 + r.t[:, None] * c.omega, atol=2e-12)
    assert r.theta[-1, -1] > 2 * np.pi  # Internal phase is unwrapped.


def test_identical_synchrony_invariant():
    c = config(theta0=np.full(4, 0.8), v=visual_graph(4, "all-to-all"))
    r = simulate(c)
    assert_allclose(r.theta, np.broadcast_to(0.8 + r.t[:, None], r.theta.shape), atol=1e-11)
    assert_allclose(order_parameter(r.theta), 1, atol=1e-14)


def test_two_oscillator_analytic():
    c = config(2, theta0=np.array([-0.7, 0.7]), kh=0.6)
    r = simulate(c)
    exact = 2 * np.arctan(np.tan(0.7) * np.exp(-1.2 * r.t))
    assert_allclose(r.theta[:, 1] - r.theta[:, 0], exact, atol=1e-9)


@pytest.mark.parametrize("kind,edges,zeros", [("path", 5, 1), ("cycle", 6, 1), ("pairs", 3, 3)])
def test_graph_invariants(kind, edges, zeros):
    a = contact_graph(6, kind)
    assert a.sum() == 2 * edges
    assert_allclose(a, a.T)
    assert_allclose(np.diag(a), 0)
    assert_allclose(laplacian(a).sum(axis=1), 0)
    vals = spectrum(a)
    assert (abs(vals) < 1e-10).sum() == zeros
    assert vals.min() > -1e-10


def test_odd_pairs_isolate_and_budget():
    a, v = contact_graph(5, "pairs"), visual_graph(5, "all-to-all")
    assert a[4].sum() == 0
    assert_allclose(coupling_matrix(a, v, 2, 3, "total").sum() / 2, 5)
    assert_allclose(coupling_matrix(a, v, 2, 3).sum() / 2, 34)


@pytest.mark.parametrize("bad", [np.ones((2, 2)), [[0, 1], [0, 0]], [[0, -1], [-1, 0]]])
def test_reject_bad_graph(bad):
    with pytest.raises(ValueError):
        validate_adjacency(bad)


def test_eigenmode_decay():
    r = eigenmode_experiment()
    assert r["max_absolute_error"] < 1e-6
    assert_allclose(r["rate"], 0.8 * (2 - 2 * np.cos(2 * np.pi / 8)))
    fit = -np.polyfit(r["t"][:100], np.log(r["observed"][:100]), 1)[0]
    assert_allclose(fit, r["rate"], rtol=5e-5)


def test_music_only_locking():
    m = Music(kind="entrainment", period=4)
    c = config(
        2, kh=0, omega=np.array([m.omega + 0.2, m.omega - 0.3]), music=m, force=0.9, duration=40
    )
    r = simulate(c)
    d = entrainment(r.t, r.theta, m)
    assert np.min(d["plv"]) > 0.9999
    assert np.max(abs(d["frequency_error"])) < 1e-7
    assert_allclose(
        wrap(r.theta[-1] - m.phase(r.t[-1])), np.arcsin((c.omega - m.omega) / c.force), atol=1e-8
    )


def test_music_only_unlocked():
    m = Music()
    r = simulate(config(2, kh=0, omega=np.full(2, m.omega + 1.5), music=m, force=0.2, duration=30))
    assert entrainment(r.t, r.theta, m)["slips"][0]["total"] > 0


@pytest.mark.parametrize("pattern", PATTERNS)
def test_accent_periodicity_energy(pattern):
    m = Music(kind="accent", pattern=pattern, width=0.025)
    t = np.linspace(-2, 8, 131)
    assert_allclose(m.envelope(t), m.envelope(t + m.period), atol=1e-13)
    grid = np.arange(16384) * m.period / 16384
    assert_allclose(np.mean(m.envelope(grid) ** 2), 1, atol=1e-12)
    assert_allclose(m.onsets, np.r_[0, np.cumsum(PATTERNS[pattern])[:-1]] / sum(PATTERNS[pattern]))


def test_distinct_forcing_families():
    m = Music(kind="accent")
    assert_allclose(m.drive(0.7, np.array([0.0])), 0)
    assert abs(replace(m, kind="entrainment").drive(0.7, np.array([0.0]))[0]) > 0.5


def test_slips_and_circular_metrics():
    assert phase_slips(np.linspace(0, 4 * np.pi, 100))["total"] == 2
    assert phase_slips([0, 3.15, 3.1, 3.2, 3.0])["total"] == 0
    assert phase_slips([0, 3.5, 2.5]) == {"total": 2, "signed": 0}
    assert circular_rmse([0], [2 * np.pi + 0.1]) == pytest.approx(0.1)
    assert np.isnan(neighbor_coherence(np.zeros((5, 2)), np.zeros((2, 2)))).all()
    assert_allclose(neighbor_coherence(np.zeros((5, 2)), contact_graph(2)), 1)


def test_kick_and_recovery():
    c = config(theta0=np.zeros(4), kh=1.5, duration=12, kick=Kick(3.017, 0, 0.8))
    r = simulate(c)
    event = np.flatnonzero(r.t == c.kick.time)[0]
    assert_allclose(r.theta[event] - c.kick.time, [0.8, 0, 0, 0], atol=1e-10)
    t, error, recovery = perturbation_comparison(c)
    assert error[np.searchsorted(t, c.kick.time)] > 0.3
    assert recovery is not None and 0 < recovery < 2
    assert recovery_time([0, 1, 2], [1, 1, 0], 1, dwell=2) is None


def test_convergence():
    c = config(
        music=Music(kind="accent", width=0.02), force=0.7, kick=Kick(2.017, 1, 1.2), duration=8
    )
    a = simulate(c)
    b = simulate(replace(c, rtol=1e-11, atol=1e-13))
    assert_allclose(a.theta, b.theta, atol=2e-7, rtol=0)


def test_repeatable_sweep():
    assert sweep(n=4, couplings=(0.3,), duration=4) == sweep(n=4, couplings=(0.3,), duration=4)


@pytest.mark.parametrize("dump,load", [(export_json, import_json), (export_npz, import_npz)])
def test_reproducible_exports(dump, load):
    r = simulate(config(kick=Kick(2.1, 1, 0.5)))
    restored = load(dump(r))
    assert_allclose(restored.theta, r.theta, atol=0)
    assert_allclose(simulate(restored.config).theta, r.theta, atol=0)


def test_csv_roundtrip():
    r = simulate(config())
    t, y = import_csv(export_csv(r))
    assert_allclose(t, r.t)
    assert_allclose(y, r.theta)


@pytest.mark.parametrize(
    "kw",
    [
        {"dt": 0},
        {"omega": [1, 2]},
        {"force": float("nan")},
        {"kick": Kick(0, 0, 1)},
        {"budget": "mystery"},
    ],
)
def test_invalid_inputs(kw):
    with pytest.raises(ValueError):
        simulate(config(**kw))


def test_repulsive_sign_matches_literal_negative_equation():
    c = config(2, theta0=np.array([-0.1, 0.1]), kh=-0.4, duration=3)
    r = simulate(c)
    exact = 2 * np.arctan(np.tan(0.1) * np.exp(0.8 * r.t))
    assert_allclose(r.theta[:, 1] - r.theta[:, 0], exact, atol=1e-9)


def test_unforced_symmetric_coupling_preserves_mean_drift():
    c = config(omega=np.array([0.7, 0.9, 1.1, 1.2]), v=visual_graph(4, "all-to-all"), kv=0.4)
    r = simulate(c)
    assert_allclose(r.theta.mean(axis=1), c.theta0.mean() + c.omega.mean() * r.t, atol=1e-11)


def test_visual_only_two_oscillator_solution():
    c = config(
        2, h=np.zeros((2, 2)), v=contact_graph(2), kh=0, kv=0.6, theta0=np.array([-0.7, 0.7])
    )
    r = simulate(c)
    expected = 2 * np.arctan(np.tan(0.7) * np.exp(-1.2 * r.t))
    assert_allclose(r.theta[:, 1] - r.theta[:, 0], expected, atol=1e-9)


def test_ensemble_summarizes_individual_sweeps():
    settings = dict(n=4, couplings=(0.3,), duration=4)
    summary = ensemble_sweep(range(3), **settings)
    runs = [sweep(seed=s, **settings) for s in range(3)]
    for row in summary:
        values = [
            r["tail_mean_R"] for run in runs for r in run if r["formation"] == row["formation"]
        ]
        path = [r["tail_mean_R"] for run in runs for r in run if r["formation"] == "path"]
        assert_allclose(row["mean_R"], np.mean(values))
        assert row["seeds_above_path"] == sum(a > b for a, b in zip(values, path, strict=True))
        assert row["p05_R"] <= row["mean_R"] <= row["p95_R"]
    with pytest.raises(ValueError):
        ensemble_sweep([1, 1], **settings)
