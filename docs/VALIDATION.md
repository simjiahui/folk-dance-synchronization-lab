# Validation

The automated checks run in GitHub Actions on every push and pull request
([workflow](../.github/workflows/ci.yml)). To run them locally:

```sh
ruff check . && ruff format --check .
pytest -q
python examples/reproduce.py --output outputs/demo
# With the app running in another terminal:
python -m playwright install --with-deps chromium
python examples/browser_smoke.py
```

| What is checked | How |
| --- | --- |
| Uncoupled dancers | Exact solution, to 2×10⁻¹² |
| Two coupled dancers | Exact solution, attractive and repulsive |
| Synchronized state | Stays synchronized |
| Small disturbances | Decay at the rate predicted by the graph Laplacian |
| Music only | Theoretical lag when locked; phase slips when not |
| Accent patterns | Periodic, correct onsets and normalization |
| Networks | Edge counts, symmetry, connected components, coupling budgets |
| Phase measures | Unaffected by full turns; slip counting ignores jitter |
| Kicks | Applied at the exact time; recovery compared with an unkicked run |
| Solver accuracy | Stable when tolerances are tightened 1000-fold |
| Many-seed summaries | Match the individual sweeps they summarize |
| Forecasting | Changing the test data never changes a prediction; the tempo baseline is exact for a locked signal |
| Exports | JSON and NPZ re-run to the same result; CSV round trip |
| Start-page scenes | Each does what its caption says |
| Animation and sound | Player receives the simulated phases; stamps fall on completed cycles; drum beats match the model's accents |
| Join the circle | Limit for leading others checked in the package and in the browser code; taps and sound in a real browser |
| Game | Every dance can be won and none by doing nothing; the wave needs letting go; keys and sound in a real browser |
| App | All nine pages and main actions, in a simulated and a real browser |

These checks show that the software solves its equations correctly. They do not show
that the equations describe human dancers; see [research context](RESEARCH.md).
