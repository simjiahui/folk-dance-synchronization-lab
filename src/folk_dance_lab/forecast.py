"""Chronological autonomous forecasting; no external reservoir code or data."""

from dataclasses import dataclass

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from .metrics import circular_rmse, order_parameter


def observables(theta):
    """cos/sin of dancer 0 movement phase plus global order parameter."""
    return np.column_stack([np.cos(theta[:, 0]), np.sin(theta[:, 0]), order_parameter(theta)])


@dataclass
class Forecaster:
    method: str
    seed: int = 42
    units: int = 64
    alpha: float = 0.01
    leak: float = 0.4
    radius: float = 0.85

    def _step(self, x, state):
        return (1 - self.leak) * state + self.leak * np.tanh(
            self.win @ np.r_[1, x] + self.w @ state
        )

    def fit(self, history):
        x = np.asarray(history, float)
        if x.ndim != 2 or len(x) < 30 or not np.isfinite(x).all():
            raise ValueError("Provide at least 30 finite chronological observations.")
        self.n_seen = len(x)
        self.last = x[-1].copy()
        self.scaler = StandardScaler().fit(x)  # Only available pre-forecast data.
        z = self.scaler.transform(x)
        if self.method == "persistence":
            return self
        if self.method == "linear":
            self.model = Ridge(alpha=self.alpha).fit(z[:-1], z[1:])
        elif self.method == "esn":
            rng = np.random.default_rng(self.seed)
            self.win = rng.uniform(-0.4, 0.4, (self.units, x.shape[1] + 1))
            w = rng.normal(size=(self.units, self.units))
            w[rng.random(w.shape) > 0.1] = 0
            rho = np.max(abs(np.linalg.eigvals(w)))
            self.w = w * self.radius / rho
            state = np.zeros(self.units)
            features = []
            for row in z[:-1]:
                state = self._step(row, state)
                features.append(np.r_[row, state])
            washout = min(20, len(x) // 4)
            self.model = Ridge(alpha=self.alpha).fit(np.array(features)[washout:], z[1:][washout:])
            # Store state after the last AVAILABLE observation for the first forecast.
            self.state = self._step(z[-1], state)
        else:
            raise ValueError("Unknown forecaster.")
        return self

    def predict(self, horizon):
        if not 1 <= horizon <= 1000:
            raise ValueError("Forecast horizon must be 1–1000 samples.")
        if self.method == "persistence":
            return np.tile(self.last, (horizon, 1))
        x = self.scaler.transform(self.last[None, :])[0]
        state = self.state.copy() if self.method == "esn" else None
        outputs = []
        for _ in range(horizon):
            feature = np.r_[x, state] if self.method == "esn" else x
            x = self.model.predict(feature[None, :])[0]
            if not np.isfinite(x).all() or np.max(abs(x)) > 1e6:
                raise RuntimeError("Autonomous forecast diverged; shorten the horizon.")
            outputs.append(x.copy())
            if state is not None:
                state = self._step(x, state)
        return self.scaler.inverse_transform(outputs)


def scores(actual, predicted):
    actual_phase = np.arctan2(actual[:, 1], actual[:, 0])
    predicted_phase = np.arctan2(predicted[:, 1], predicted[:, 0])
    return {
        "phase_circular_rmse_rad": circular_rmse(actual_phase, predicted_phase),
        "order_parameter_rmse": float(np.sqrt(np.mean((actual[:, 2] - predicted[:, 2]) ** 2))),
        "out_of_range_R_fraction": float(np.mean((predicted[:, 2] < 0) | (predicted[:, 2] > 1))),
    }


def tempo_forecast(history, horizon, phase_step):
    """Advance the last observed phase at the known musical tempo; hold R constant.

    This baseline is told the tempo, which the fitted models are not. It is exact
    once dancer 1 is locked 1:1 to the music, so it shows how easy a locked run is.
    """
    last = np.asarray(history, float)[-1]
    phase = np.arctan2(last[1], last[0]) + phase_step * np.arange(1, horizon + 1)
    return np.column_stack([np.cos(phase), np.sin(phase), np.full(horizon, last[2])])


def benchmark(data, seed=42, phase_step=None):
    """Fixed hyperparameters, 60/20/20 chronological split, refit on first 80%.

    All fitted models see the same pre-test observations. Entire test window is a
    recursive rollout, no teacher forcing, no future music or test-state input.
    Validation is reported, not used to tune hyperparameters or select a winner.
    With phase_step (musical radians per sample), a known-tempo baseline is added.
    """
    data = np.asarray(data)
    if len(data) < 80:
        raise ValueError("At least 80 samples required.")
    train_end, test_start = int(0.6 * len(data)), int(0.8 * len(data))
    rows, predictions = [], {}
    for method in ("persistence", "linear", "esn"):
        validation_model = Forecaster(method, seed).fit(data[:train_end])
        val = validation_model.predict(test_start - train_end)
        model = Forecaster(method, seed).fit(data[:test_start])
        pred = model.predict(len(data) - test_start)
        rows.append(
            {
                "model": method,
                **scores(data[test_start:], pred),
                "validation_phase_rmse": scores(data[train_end:test_start], val)[
                    "phase_circular_rmse_rad"
                ],
            }
        )
        predictions[method] = pred
    if phase_step is not None:
        pred = tempo_forecast(data[:test_start], len(data) - test_start, phase_step)
        val = tempo_forecast(data[:train_end], test_start - train_end, phase_step)
        rows.append(
            {
                "model": "music tempo",
                **scores(data[test_start:], pred),
                "validation_phase_rmse": scores(data[train_end:test_start], val)[
                    "phase_circular_rmse_rad"
                ],
            }
        )
        predictions["music tempo"] = pred
    return {
        "scores": rows,
        "predictions": predictions,
        "train_end": train_end,
        "test_start": test_start,
        "actual": data[test_start:],
    }
