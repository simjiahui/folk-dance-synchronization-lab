# Folk Dance Synchronization Lab

**The mathematics of moving together.** An open, interactive Python laboratory for
contact networks, visual interactions, musical entrainment, and collective movement phase.

![Dark-mode laboratory with numerically driven dance-floor playback](docs/screenshots/dance-floor.png)

Explore a fast, deterministic default experiment without data files, music, API keys,
a database, or a GPU. This is an abstract oscillator model inspired by social dance
formations. It does **not** simulate an authentic named dance or human biomechanics.

## Run in a minute

Requires Python **3.12**.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
streamlit run app.py
```

For a runtime-only installation, use `python -m pip install -e .`. Exact direct
runtime versions are in pyproject.toml; requirements-dev.lock records the tested
transitive development environment. To reproduce those versions, install it
alongside the package: `python -m pip install -r requirements-dev.lock -e .`.
Windows users can activate `.venv\Scripts\activate` instead.

## Five connected workspaces

| Page | What you can do |
| --- | --- |
| **Dance Floor** | Run a seeded simulation; play, pause and scrub the computed floor and its shared time cursor; inspect samples; export CSV, JSON or NPZ. |
| **Rhythm and Entrainment** | Compare musical-cycle phase and movement phase; inspect smooth regular or seven-unit accent envelopes and actual drive; measure finite-window locking. |
| **Synchronization Analysis** | Inspect global/contact coherence, pairwise differences, phase slips, perturbation recovery, Laplacian spectra and an independently simulated eigenmode. |
| **Network Experiment Studio** | Run matched coupling sweeps over paths, cycles and pairs; explicitly choose fixed edge coupling or fixed total channel budgets. |
| **Forecasting and Mathematical Background** | Evaluate persistence, ridge autoregression and an original echo state network with chronological holdouts; read equations, assumptions and research limitations. |

Use **Run simulation** to apply sidebar changes. Simulation state persists across
pages. Experiments and forecasting run only when their buttons are pressed.
Select Midnight or Paper appearance. Playback is a qualitative phase glyph,
subsampled to ≤120 frames, while exports retain all solver samples.

![Light-mode application](docs/screenshots/dance-floor-light.png)

## The model, precisely

The independent package integrates **unwrapped** movement-cycle phases using
SciPy `solve_ivp` / DOP853, default `rtol=1e-8`, `atol=1e-10`:

$$
\dot\theta_i=\omega_i+\sum_j(K_hH_{ij}+K_vV_{ij})\sin(\theta_j-\theta_i)+F_iD_i(t,\theta_i).
$$

Positive coupling is **attractive**. To reproduce the request's literal negative
coupling signs with the same phase-difference order, pass negative `kh`/`kv` to the
engine. The public controls use attractive coupling. Graphs are symmetric,
nonnegative and loop-free; edges shared by the two channels contribute additively.
No implicit degree normalization is applied.

Two forcing families are kept separate:

- **Phase-difference entrainment:** $D_i=\sin(\phi_m(t)-\theta_i)$ with
  $\phi_m(t)=2\pi t/T+\phi_0$.
- **Structured accents:** $D_i=g(t)Z(\theta_i)$, $Z=-\sin\theta_i$. The smooth
  envelope sums circular von Mises bumps at cumulative group onsets. Patterns are
  regular (four units), 2+2+3, 2+3+2, and 3+2+2 (seven units). Optional RMS
  normalization fixes $T^{-1}\int_0^T g^2dt=1$, not state-dependent response power.

An instantaneous perturbation splits integration at its exact event time; the
sample at that time is post-kick. Musical cycle, musical unit pulse and movement
cycle are labeled separately. No copyrighted audio is needed.

Under symmetric positive coupling, identical frequencies, no forcing, and small
perturbations about synchrony, $\dot\eta=-L\eta$ and each eigenmode decays as
$e^{-\lambda_k t}$. A common phase shift is neutral. Disconnected components cannot
restore global synchrony through absent links. These local results do not imply
global convergence or apply unchanged to heterogeneous, forced systems.

Read the [mathematical implementation audit](docs/MATHEMATICAL_AUDIT.md) for equations,
signs, budgets, forcing normalization, analytical solutions and diagnostic rules.

## Numerical use without the UI

```python
import numpy as np
from folk_dance_lab.forcing import Music
from folk_dance_lab.model import Simulation, simulate
from folk_dance_lab.networks import contact_graph, visual_graph
from folk_dance_lab.metrics import order_parameter

n = 8
run = simulate(Simulation(
    h=contact_graph(n, "cycle"), v=visual_graph(n, "second-neighbors"),
    omega=np.full(n, 2*np.pi/4), theta0=np.linspace(-0.8, 0.8, n),
    kh=0.8, kv=0.15, music=Music(kind="entrainment", period=4),
))
print(order_parameter(run.theta)[-1])
```

The engine also accepts validated user-defined symmetric weighted adjacency arrays,
per-dancer forcing amplitudes, signed coupling, and explicit solver tolerances.
There is no browser graph importer in this release. The public UI caps N at 24
and duration at 60 s; the engine supports N up to 100 with an output-size limit.

## Validate and reproduce

```sh
ruff check .
ruff format --check .
pytest -q
python examples/reproduce.py --output outputs/demo
# With the app running, optional real-browser checks:
python -m playwright install --with-deps chromium
python examples/browser_smoke.py --screenshots
```

See [executed validation](docs/VALIDATION.md),
[reproducible demonstration cases](docs/DEMONSTRATIONS.md), and
[deployment instructions](docs/DEPLOYMENT.md). CI runs numerical, UI, lint and browser
checks; no hosted CI result or public deployment is implied by its presence.
JSON and NPZ exports preserve complete inputs and can be re-simulated with
`folk_dance_lab.io.import_json` / `import_npz`; NPZ loading disables pickle.
CSV preserves the time/phase matrix; download JSON for complete configuration.

Forecasting uses cos θ₁, sin θ₁ and R with fixed settings and a 60/20/20 chronological
split. Models see the same past observations; the entire test is a recursive
rollout with no future forcing inputs or teacher forcing. Circular phase error and
R error are reported separately. A simple baseline can outperform the reservoir;
no superiority or transfer claim is built into the interface.

## Research status and limits

[Research notes](docs/RESEARCH.md) distinguish theory, assumptions, numerical
observations and hypotheses. Official AIST++ and AIOZ-GDANCE documentation was
inspected; no datasets, media, SMPL models or source implementations are included.
Full-text review of the requested **2019 multisensory group-dancing** and **2024
interpersonal synchrony geometry** papers remains outstanding because research
sites were blocked by the build environment's network policy. Bibliographic
details and empirical findings from those papers are not asserted.

This release validates an abstract simulator, **not an empirically validated model
of human dance**. It has no biomechanics, choreography generation, motion capture,
measured phase-response curves, perception delays, or data-driven parameter fitting.
Single-seed demonstrations are not ensemble uncertainty estimates. Complete the
literature review and empirical validation before making human-dance research claims.

## Project layout and license

```text
app.py                     five-page Streamlit interface
src/folk_dance_lab/         independent simulation, metrics, experiments, forecasts, IO, plots
tests/                     analytical, graph, forcing, convergence, export, leakage and UI tests
examples/                  reproducible numerical and real-browser demonstrations
docs/                      audit, research notes, reports, screenshots, deployment
.github/workflows/ci.yml    local checks reproduced in GitHub Actions
```

[MIT](LICENSE) for this project's code; see [attribution](docs/ATTRIBUTION.md) for
external dependencies and dataset restrictions. [CITATION.cff](CITATION.cff) provides
software citation metadata. No research novelty is claimed. Contributions should
preserve analytical tests and document changes to scientific conventions.
