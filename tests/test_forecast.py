import numpy as np
from numpy.testing import assert_allclose

from folk_dance_lab.forecast import Forecaster, benchmark, observables, tempo_forecast


def data():
    t = np.arange(240) * 0.1
    return observables(np.column_stack([t, t + 0.1 * np.sin(t)]))


def test_chronological_split_and_no_test_leakage():
    a = data()
    first = benchmark(a)
    b = a.copy()
    b[first["test_start"] :] = 1234
    second = benchmark(b)
    for key in first["predictions"]:
        assert_allclose(first["predictions"][key], second["predictions"][key], atol=0)
    assert first["train_end"] == 144
    assert first["test_start"] == 192


def test_scaler_fit_and_repeatability():
    x = data()
    a = Forecaster("esn").fit(x[:160])
    b = Forecaster("esn").fit(x[:160])
    assert_allclose(a.scaler.mean_, x[:160].mean(axis=0))
    assert a.n_seen == 160
    assert_allclose(a.predict(30), b.predict(30), atol=0)


def test_linear_periodic_signal_and_persistence():
    x = data()
    a = Forecaster("linear", alpha=1e-6).fit(x[:160]).predict(30)
    assert_allclose(a[:, :2], x[160:190, :2], atol=1e-5)
    p = Forecaster("persistence").fit(x[:160]).predict(30)
    assert_allclose(p, np.tile(x[159], (30, 1)))


def test_music_tempo_baseline():
    t = np.arange(240) * 0.1
    locked = observables(np.column_stack([t, t + 0.1]))
    assert_allclose(tempo_forecast(locked[:160], 80, 0.1), locked[160:], atol=1e-12)
    result = benchmark(data(), phase_step=0.1)
    assert [row["model"] for row in result["scores"]][-1] == "music tempo"
    assert len(benchmark(data())["scores"]) == 3
