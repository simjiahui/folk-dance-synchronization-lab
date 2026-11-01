# Executed validation report

Validated locally on 2026-11-01 with Python 3.12.14 and the versions pinned in
pyproject.toml. The tested transitive environment is captured in requirements-dev.lock.
No hosted CI run or public deployment has been executed.

## Numerical, forecasting and Streamlit tests

`python -m pytest -q` executed **41 tests: 41 passed**, in **17.86 seconds**
in the final run. There were no skipped, disabled or expected-failure cases.
The first engine/forecast run had 33 passes; the subsequent UI-inclusive run had
36 passes. These are successive suites, not additive counts. Raw final output is
preserved in [test-results.txt](test-results.txt).

| Requested validation | Executed evidence |
| --- | --- |
| Zero-coupling exact solution | Unwrapped theta0+omega*t to 2e-12 absolute tolerance |
| Synchronized-state invariance | Identical phases remain identical; R=1 |
| Two-oscillator analytical solution | Attractive, repulsive-sign, and visual-only cases |
| Graph invariants | Path/cycle/pairs edge counts, symmetry, zero diagonals, Laplacian rows, component nullity, odd pair isolate and budget sums |
| Eigenmode decay | Analytical cycle eigenvalue, nonlinear mode projection and fitted decay rate |
| Music-only entrainment | Stable lag arcsin(detuning/F), high PLV, small drift; unlocked winding case |
| Structured forcing | All four patterns periodic; independent 16384-point RMS check against 8192-point normalization; distinct forcing families |
| Circular metrics and slips | 2π invariance, hysteresis rejection, backward crossings, empty-neighbor NaNs |
| Perturbation recovery | Exact non-grid event sample, post-kick state and matched-control recovery |
| Numerical convergence | Structured narrow accents plus non-grid kick; rtol tightened from 1e-8 to 1e-11, atol 1e-10 to 1e-13 |
| Repeatability | Fixed-seed sweep and ESN repeatability |
| Export/reimport | JSON and NPZ full replay, CSV matrix roundtrip; NPZ uses allow_pickle=False |
| Forecast leakage | Alter all test data while keeping past unchanged: every model's predictions remain identical; scaler moments checked on past only |
| Streamlit interactions | Five page routes, simulation controls, forcing change, kick, light theme, sweep/forecast buttons and download-widget URLs |
| Real browser | Chromium script described below; functional completion recorded after final run |

Additional checks verify mean phase drift under symmetric unforced coupling,
phase-clock vectors, playback frames against actual numerical states, actual
musical drive against plotted time series, and invalid-input rejection.

## Real-browser verification

`python examples/browser_smoke.py --screenshots` uses installed Chromium against
the local Streamlit server. It checks:

- all five pages, no rendered Streamlit exceptions;
- Play changes phase data and the synchronized time cursor;
- Pause stops time advancement;
- actual JSON download and reimport plus CSV/NPZ download routes;
- a nine-run sweep and all three forecasting methods;
- switching to the light appearance;
- absence of unhandled JavaScript errors.

An early browser assertion incorrectly treated Plotly 6 binary-encoded customdata
as a JavaScript Array; phase customdata is now serialized explicitly as a list.
Another run exposed Plotly's undefined Promise rejections when pausing an animation.
The app now disables startup autoplay and advances precomputed frames serially;
Pause stops the controller without interrupting a queued animation. Defined rendering
errors still propagate. The numerical trajectories were not changed to address
these interface issues. Browser screenshots are actual rendered application captures.

The final Chromium run **passed** all listed functional checks, with **zero
unhandled JavaScript errors**. An additional assertion verified that playback stays
at time zero until Play is pressed. Raw structured output is preserved in
[browser-results.json](browser-results.json). Actual dark/light floor, rhythm and
analysis screenshots are in [screenshots/](screenshots/).

## Reproducible demonstrations and packaging

`python examples/reproduce.py` completed, exporting JSON/NPZ/CSV and its measured
report. [DEMONSTRATIONS.md](DEMONSTRATIONS.md) interprets selected values;
[demo-results.json](demo-results.json) preserves the measured report.

`pip wheel --no-deps .` successfully built the standalone Python wheel. Editable
installation also succeeded. Ruff lint and formatting checks have been executed;
both passed after the final source changes (16 Python files already formatted).
`pip check` found no broken requirements, and a fresh numerical-package import
confirmed Streamlit was not imported. Installation from requirements-dev.lock was
repeated successfully. The final wheel was rebuilt successfully after the playback
fix (20,437 bytes). The local health endpoint returned HTTP 200 with `ok`, alongside
the functional browser checks; health alone was not used as readiness evidence.

## Limitations and unrun work

Full-text review of the requested human-dance papers remains blocked by research
network policy. Official AIST++ and AIOZ-GDANCE documentation was inspected, but no
empirical fitting, authentic choreography, or human data validation was attempted.
Research access requirements were saved to the environment draft; that does not
apply them to the running instance or imply a completed review.

No deployment, visibility change, paid service, hosted CI, multiuser load test,
new-task snapshot restoration, or independent-browser-engine comparison was run.
The pipeline is validated against synthetic model data and analytical mathematics.
It is not certified as a model of human behavior or as a production multiuser service.

## Environment persistence and remaining action

The environment draft save confirmed `status: saved` and `requires_publish: true`.
Saved fields: complete `install_script`, `start_skill`, and custom network domains
api.crossref.org, pubmed.ncbi.nlm.nih.gov, www.nature.com, arxiv.org and doi.org.
The existing package-manager preset was preserved. No secrets are required.

Review and save the draft in environment settings, then publish the **environment
snapshot** when desired. This is distinct from publicly deploying the web app.
Draft saving did not apply the research-domain additions, publish a snapshot or
verify restoration in a new task. After network changes are applied, retry the
paper retrieval and complete the full-text review before strengthening the
human-dance research claims. The installed simulator works without those additions.
