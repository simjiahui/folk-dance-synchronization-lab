"""Sampled diagnostics. Thresholds and sampling limitations are explicit."""

import numpy as np


def wrap(x):
    """Principal angle in [-pi, pi)."""
    return (np.asarray(x) + np.pi) % (2 * np.pi) - np.pi


def circular_rmse(actual, predicted):
    return float(np.sqrt(np.mean(wrap(np.asarray(actual) - predicted) ** 2)))


def order_parameter(theta):
    return np.abs(np.mean(np.exp(1j * theta), axis=-1))


def pair_difference(theta, i, j, wrapped=False):
    delta = np.asarray(theta)[..., j] - np.asarray(theta)[..., i]
    return wrap(delta) if wrapped else delta


def neighbor_coherence(theta, adjacency):
    """Weighted mean cos(delta) on undirected edges; NaN when no edges exist."""
    i, j = np.nonzero(np.triu(adjacency, 1))
    if not len(i):
        return np.full(len(theta), np.nan)
    return np.average(np.cos(theta[:, j] - theta[:, i]), axis=1, weights=adjacency[i, j])


def phase_slips(delta, hysteresis=0.15):
    """Count accepted transitions between 2pi winding cells centered at 2pi*k.

    A new cell is accepted only past its odd-pi boundary by hysteresis radians.
    Returns total and signed cell changes. Backtracking counts again. Exact-time kicks
    can count as crossings: split the trajectory to exclude imposed jumps. Sampled
    data cannot detect missed crossings between observations.
    """
    x = np.asarray(delta, dtype=float)
    if x.ndim != 1 or not len(x) or not np.isfinite(x).all() or not 0 <= hysteresis < np.pi:
        raise ValueError("Finite 1D unwrapped differences and hysteresis in [0, pi) required.")
    cell = int(np.floor((x[0] + np.pi) / (2 * np.pi)))
    total, signed = 0, 0
    for value in x[1:]:
        while value > (2 * cell + 1) * np.pi + hysteresis:
            cell += 1
            total += 1
            signed += 1
        while value < (2 * cell - 1) * np.pi - hysteresis:
            cell -= 1
            total += 1
            signed -= 1
    return {"total": total, "signed": signed}


def recovery_time(t, error, event_time, threshold=0.1, dwell=2.0):
    """First sampled entry below threshold sustained for dwell seconds.

    Error should compare a kicked trajectory with its matched unperturbed control.
    Returns None if recovery is not observed within the recording.
    """
    t, e = np.asarray(t), np.asarray(error)
    for i in np.flatnonzero((t >= event_time) & (e <= threshold)):
        j = np.searchsorted(t, t[i] + dwell)
        if j < len(t) and np.all(e[i : j + 1] <= threshold):
            return float(t[i] - event_time)
    return None


def entrainment(t, theta, music, tail_fraction=0.3):
    """Finite-window 1:1 musical-cycle diagnostics, not proof of asymptotic locking."""
    start = max(0, int(len(t) * (1 - tail_fraction)) - 1)
    tt, yy = t[start:], theta[start:]
    lag = yy - music.phase(tt)[:, None]
    slopes = np.polyfit(tt - tt[0], lag, 1)[0]
    return {
        "plv": np.abs(np.mean(np.exp(1j * lag), axis=0)),
        "frequency_error": slopes,
        "lag": wrap(lag),
        "slips": [phase_slips(lag[:, i]) for i in range(theta.shape[1])],
    }
