# Deployment

The app is a Python (Streamlit) program, so it needs a host that runs Python.
A static site such as GitHub Pages can link to it but cannot run it.

## Streamlit Community Cloud

1. Create an app from this repository, choosing the branch and `app.py`.
2. Select Python **3.12** in the advanced settings. `requirements.txt` installs the
   package and its pinned dependencies. No secrets, database or data files are needed.
3. After deploying, check all eight pages, Play/Pause with sound, a download, a sweep and a
   forecast in the deployed app.

## Compute limits

Simulations are limited to 4–24 dancers and 12–60 s, and sweeps to nine 18 s runs for
each of at most 20 seeds. Sweeps run only when requested; simulations and forecasts
run when their page opens or a setting changes. Results are cached, and caches are bounded. These are limits per action, not protection
against many simultaneous users; add hosting-level limits for a large audience.
