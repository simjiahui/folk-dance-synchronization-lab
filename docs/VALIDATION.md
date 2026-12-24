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
| App | All five pages and main actions, in a simulated and a real browser |

These checks show that the software solves its equations correctly. They do not show
that the equations describe human dancers; see [research context](RESEARCH.md).
