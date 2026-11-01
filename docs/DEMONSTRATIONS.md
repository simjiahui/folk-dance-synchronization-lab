# Reproducible numerical demonstrations

Run `python examples/reproduce.py --output outputs/demo` from the repository root.
The script writes full simulation JSON/NPZ/CSV and a measured report.json. All
results below were obtained by executing that script with seed 42, Python 3.12,
and the pinned runtime. Results refer to this model and these settings only.

| Case | Setup | Measured result |
| --- | --- | --- |
| Laplacian mode | N=8 cycle, K=0.8 per edge, identical ω=1, unforced, initial mode amplitude 0.02 | λ=0.4686291501 s⁻¹; maximum nonlinear vs linear amplitude difference 2.8179×10⁻⁸ rad |
| Perturbation | N=8 cycle, music T=4 s, F=0.4, Kₕ=0.8, Kᵥ=0.15 but V empty, seed42 heterogeneous ω, 1.2-rad kick to dancer0 at 9.6 s | Relative-phase RMS recovery in 1.0 s; final R=0.9988197 |
| Matched edge comparison | N=8, unforced, K=0.8, 18 s, identical seeded data | Tail R: path 0.996128; cycle 0.996645; pairs 0.745350 |
| Matched total comparison | Same inputs, total undirected K budget=0.8 | Tail R: path 0.935186; cycle 0.926626; pairs 0.741517 |

The cycle's larger edge count at fixed edge coupling is an extra total budget.
The fixed-total comparison can change the ordering. These are individual seeded
numerical observations, not a theorem that one topology is always better.
Tail averages use the last 30 output samples at 0.1 s spacing.

The kicked example uses Music's default entrainment and a matched no-kick control.
Recovery removes a common circular phase shift, then requires RMS ≤0.1 rad for
2 s. This is not absolute recovery to musical phase. Empty visual links contribute
zero despite a nonzero visual coefficient.

## Forecast from the kicked run

Uniform 0.2 s observations, targets (cos θ₁, sin θ₁, R), 60/20/20 split, fixed
hyperparameters, refit on first 80%, then autonomous rollout over the final 20%.
No test targets enter training, scaling, washout, readout fitting or recursion.

| Model | Held-out circular phase RMSE · rad | Held-out R RMSE |
| --- | --- | --- |
| Persistence | 1.691633 | 0.000001123 |
| Ridge autoregression | 0.088449 | 0.002837 |
| Echo state network | 0.056237 | 0.003488 |

Here persistence predicts nearly constant R especially well, while its movement
phase forecast is poor. The ESN has lower phase error than ridge in this one case
but worse R error. No model is declared universally best. R predictions are not
clipped; report.json includes out-of-range fractions and validation phase errors.
Forecasts are not validation against people or independently recorded dances.

## Analytical cases in pytest

Zero coupling matches theta0+omega*t. Two identical oscillators match
2*atan(tan(delta0/2)*exp(-2*K*t)); negative K gives the repulsive counterpart.
Music-only locking is checked against asin((omega−Omega)/F), and unlocked cases
must exhibit winding transitions. These are independent analytical checks rather
than comparisons against the same integration code run twice.
