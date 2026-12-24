"""Unwrapped phase integration with an exact-time instantaneous phase kick."""

from dataclasses import asdict, dataclass, field

import numpy as np
from scipy.integrate import solve_ivp

from .forcing import Music
from .networks import coupling_matrix, validate_adjacency


@dataclass(frozen=True)
class Kick:
    time: float
    dancer: int
    amplitude: float


@dataclass
class Simulation:
    h: np.ndarray
    v: np.ndarray
    omega: np.ndarray
    theta0: np.ndarray
    kh: float = 0.8
    kv: float = 0.15
    force: float | np.ndarray = 0.4
    music: Music = field(default_factory=Music)
    duration: float = 24.0
    dt: float = 0.05
    budget: str = "edge"
    kick: Kick | None = None
    rtol: float = 1e-8
    atol: float = 1e-10

    def validate(self):
        self.h, self.v = validate_adjacency(self.h), validate_adjacency(self.v)
        n = len(self.h)
        for name in ("omega", "theta0"):
            a = np.asarray(getattr(self, name), dtype=float)
            if a.shape != (n,) or not np.isfinite(a).all():
                raise ValueError(f"{name} must contain N finite numbers.")
            setattr(self, name, a)
        f = np.asarray(self.force, dtype=float)
        if f.shape not in ((), (n,)) or not np.isfinite(f).all():
            raise ValueError("Force must be finite scalar or length N.")
        if (
            not np.isfinite([self.duration, self.dt, self.rtol, self.atol]).all()
            or self.duration <= 0
            or self.dt <= 0
            or self.dt > self.duration
            or self.rtol <= 0
            or self.atol <= 0
            or self.duration / self.dt > 200_000
        ):
            raise ValueError("Invalid duration, sample interval, solver tolerance or output size.")
        if self.kick is not None:
            k = self.kick
            if (
                not 0 < k.time < self.duration
                or not 0 <= k.dancer < n
                or not isinstance(k.dancer, int)
                or not np.isfinite(k.amplitude)
            ):
                raise ValueError(
                    "Kick must be inside run, with a valid dancer and finite amplitude."
                )
        return coupling_matrix(self.h, self.v, self.kh, self.kv, self.budget)


@dataclass
class Result:
    t: np.ndarray
    theta: np.ndarray  # shape (time, dancer); never reduced modulo 2pi
    config: Simulation
    nfev: int

    def metadata(self):
        d = asdict(self.config)
        for k in ("h", "v", "omega", "theta0", "force"):
            d[k] = np.asarray(d[k]).tolist()
        return {
            "schema_version": 1,
            "model": "attractive-positive-sine",
            "config": d,
            "nfev": self.nfev,
        }


def simulate(config):
    a = config.validate()

    def rhs(t, y):
        differences = y[None, :] - y[:, None]
        return (
            config.omega
            + (a * np.sin(differences)).sum(axis=1)
            + np.asarray(config.force) * config.music.drive(t, y)
        )

    count = int(np.ceil(config.duration / config.dt))
    t = np.linspace(0, config.duration, count + 1)
    if config.kick:
        t = np.unique(np.r_[t, config.kick.time])
    y0 = config.theta0.copy()
    theta = np.empty((len(t), len(y0)))
    boundaries = [0, config.duration] if not config.kick else [0, config.kick.time, config.duration]
    nfev = 0
    # Restrict steps to resolve narrow accent bumps even before adaptive error detection.
    max_step = min(0.25, config.music.period * config.music.width / 3)
    for index, (start, end) in enumerate(zip(boundaries[:-1], boundaries[1:], strict=True)):
        sol = solve_ivp(
            rhs,
            (start, end),
            y0,
            method="DOP853",
            dense_output=True,
            rtol=config.rtol,
            atol=config.atol,
            max_step=max_step,
        )
        if not sol.success:
            raise RuntimeError(sol.message)
        mask = (t >= start) & (t <= end)
        theta[mask] = sol.sol(t[mask]).T
        nfev += sol.nfev
        y0 = sol.y[:, -1].copy()
        if index == 0 and config.kick:
            y0[config.kick.dancer] += config.kick.amplitude
    # Kick sample is right-continuous: the second segment overwrites it.
    return Result(t, theta, config, nfev)
