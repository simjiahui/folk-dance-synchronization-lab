# Development and deployment

## Local development (Python 3.12)

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
ruff check .
ruff format --check .
pytest -q
python examples/reproduce.py
streamlit run app.py
```

For a runtime-only install, `python -m pip install -e .` suffices. No API key,
account, database, music file, dataset or GPU is required. Numerical modules can be
imported without Streamlit. Browser smoke testing is a separate check:

```sh
python -m playwright install --with-deps chromium
# Start the app in another terminal, then:
python examples/browser_smoke.py --screenshots
```

If Chromium is installed in a custom location, set CHROMIUM_PATH to its executable.
The browser script uses only the local app; do not expose ports publicly to run it.
Playwright's managed browser is used when no system Chromium is found.

## Streamlit Community Cloud (manual, requires owner approval)

1. Review the repository and license. Push the reviewed code to GitHub yourself.
   Do not change repository visibility merely to deploy.
2. In Community Cloud select this repository, the reviewed branch, and `app.py`.
3. Select Python **3.12** in advanced settings. Root requirements.txt installs the
   local package; pyproject.toml pins runtime dependencies. The Streamlit config
   disables telemetry and sets a 2 MB upload limit. No secrets are required.
4. Deploy only after checking the service's current account and resource terms.
5. Verify all five pages, Play/Pause, a JSON download, a sweep and a forecast in the
   deployed browser. Local validation is not evidence of deployed behavior.

No public deployment was performed and no public application URL is asserted.
CI is provided but a hosted GitHub Actions run is not claimed until actually run.

## Public compute limits

Sidebar runs: 4–24 dancers, 12–60 seconds, 0.05-second output spacing; solver steps
also resolve narrow accent bumps. Playback uses at most 120 frames. Nine-run
sweeps are button-triggered and limited to 24 dancers and 18 seconds in the UI.
Forecasts use three observables and a 64-unit reservoir on approximately 0.2-second
samples; there is no background training or hyperparameter search. Caches are
bounded (8 simulations, 6 sweeps, 4 forecasts). The engine is usable offline.

These per-action caps are not global rate limits or a multiuser security boundary.
For a large public audience, add hosting-level concurrency and rate controls and
profile memory under expected concurrent load before publication. The inline
Plotly player embeds its own JS to avoid external CDN dependence.

## Managed cloud session

Use the existing checkout under /workspace; tasks are already isolated. Do not
create a worktree unless explicitly requested. Dependencies reside in
/workspace/.venvs/folk-dance. Processes do not survive snapshots: restart Streamlit
from the repository directory and validate with an HTTP request plus the browser
smoke script. The saved environment startup instructions contain these steps.
Network requests must use the inherited proxy and CA trust. Restricted research
sites require environment policy changes; application startup does not require them.

The captured development environment can also be restored from
`requirements-dev.lock` with `python -m pip install -r requirements-dev.lock -e .`.
This command was repeated successfully during onboarding. The saved managed-cloud
installation script uses this lock and runs dependency, Ruff and pytest checks.
