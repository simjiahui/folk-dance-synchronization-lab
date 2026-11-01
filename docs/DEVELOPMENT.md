# Development notes

The initial checkout contained README.md and .gitignore only. The build request
supersedes the earlier onboarding-only restriction on changing source files.
No worktree, external deployment, dataset, or audio download is needed.

Stages: 1 numerical engine and mathematical audit; 2 interactive UI; 3 experiments;
4 forecasting and documentation; 5 executed verification and screenshots.
See VALIDATION.md for observed results, limitations, and remaining tasks.

## Build checkpoints (2026-11-01)

1. Wrote independent phase engine, graph and forcing definitions, sample/event
   conventions, metrics, exports, analytical tests and MATHEMATICAL_AUDIT.md.
   The first executed engine+forecast suite passed 33 tests.
2. Added five-page Streamlit interface, form-based simulation controls, exact-state
   floor glyphs, Plotly frame playback, synchronized diagnostic cursor and downloads.
3. Added matched fixed-edge/fixed-total sweeps, spectral diagnostics, independent
   eigenmode comparison and matched-control relative-phase recovery.
4. Added original ESN, ridge and persistence, chronological autonomous evaluation,
   leakage tests, research notes, license/citation and manual deployment guidance.
5. Expanded to 41 passing local tests. Real-browser verification found and drove
   fixes for binary Plotly customdata inspection, pause Promise cancellation,
   startup autoplay, dark-control contrast and screenshot timing. The final
   Chromium run passed with no unhandled JavaScript errors. Built an installable wheel and
   executed reproducible demos. Final evidence is recorded in VALIDATION.md.

The environment setup/startup and research-domain requirements have been saved as
a draft. Full-text 2019/2024 paper review remains pending policy application; no
research findings from those papers are asserted. Public deployment is intentionally
not performed. Continue with full-text review after research access is available,
then empirical validation only with appropriately licensed data and a separately
approved scope. The application runs without those research-network additions.
