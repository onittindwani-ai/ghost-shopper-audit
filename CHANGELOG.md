# Changelog

## 1.0.0 (2026-11-26)

- 337 customer questions in 12 sections, with the placeholders filled from a store profile.
- `tools/audit.py` with three commands: `build`, `run` (needs the AUDIT_API_BASE and AUDIT_API_KEY environment variables) and `summary`.
- Offline results dashboard (`dashboard/index.html`) that loads a results.csv file in the browser.
- Scorecard template with 337 blank rows, a section guide and a fix map for twelve failure types.
- Synthetic sample store profile, sample prompts and sample results, all labelled SAMPLE.
- Tests with the Python standard library (`python3 -m unittest tests`).
