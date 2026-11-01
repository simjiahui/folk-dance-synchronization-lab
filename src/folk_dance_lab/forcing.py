"""Smooth musical-cycle envelopes, distinct from phase-difference entrainment."""

from dataclasses import dataclass
from functools import cached_property

import numpy as np

PATTERNS = {"regular": (1, 1, 1, 1), "2+2+3": (2, 2, 3), "2+3+2": (2, 3, 2), "3+2+2": (3, 2, 2)}


@dataclass(frozen=True)
class Music:
    kind: str = "entrainment"
    period: float = 4.0
    pattern: str = "2+2+3"
    width: float = 0.07  # Fraction of a full musical cycle, approximately angular SD / 2pi.
    strengths: tuple = (1.0, 0.7, 0.85, 0.7)
    normalize: bool = True
    phase0: float = 0.0

    def __post_init__(self):
        if self.kind not in ("none", "entrainment", "accent"):
            raise ValueError("Unknown forcing family.")
        if self.pattern not in PATTERNS:
            raise ValueError("Unknown accent pattern.")
        if (
            not np.isfinite([self.period, self.width, self.phase0]).all()
            or self.period <= 0
            or not 0.01 <= self.width <= 0.3
        ):
            raise ValueError("Positive finite period and width in [0.01, 0.3] required.")
        s = np.asarray(self.strengths, dtype=float)
        if (
            len(s) < len(PATTERNS[self.pattern])
            or not np.isfinite(s).all()
            or np.any(s < 0)
            or not np.any(s[: len(PATTERNS[self.pattern])] > 0)
        ):
            raise ValueError("Provide nonnegative accent strengths, at least one positive.")

    @property
    def omega(self):
        return 2 * np.pi / self.period

    @property
    def onsets(self):
        groups = PATTERNS[self.pattern]
        return np.r_[0, np.cumsum(groups)[:-1]] / sum(groups)

    def phase(self, t):
        """Musical CYCLE phase, not seven-unit pulse phase."""
        return self.omega * np.asarray(t) + self.phase0

    def raw_envelope(self, t):
        phase = np.asarray(self.phase(t))[..., None]
        centers = 2 * np.pi * self.onsets
        kappa = 1 / (2 * np.pi * self.width) ** 2
        bumps = np.exp(kappa * (np.cos(phase - centers) - 1))
        return bumps @ np.asarray(self.strengths[: len(centers)])

    @cached_property
    def rms(self):
        # Periodic trapezoidal quadrature (endpoint excluded), converges exponentially here.
        grid = np.arange(8192) * self.period / 8192
        return float(np.sqrt(np.mean(self.raw_envelope(grid) ** 2)))

    def envelope(self, t):
        """g(t); RMS=1 when normalized, so integral_0^T g² dt=T."""
        return self.raw_envelope(t) / (self.rms if self.normalize else 1)

    def drive(self, t, theta):
        if self.kind == "none":
            return np.zeros_like(theta)
        if self.kind == "entrainment":
            return np.sin(self.phase(t) - theta)
        # Z(theta) = -sin(theta). Envelope power normalization does not equal response power.
        return -self.envelope(t) * np.sin(theta)
