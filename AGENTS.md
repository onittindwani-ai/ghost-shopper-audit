# AGENTS.md: Ghost Shopper Audit (for Codex and other coding agents)

This folder is a free kit with 337 customer questions for checking what an AI assistant tells shoppers about an online store.

## What you do

1. Ask the owner only for the missing store profile fields: store, website, best_seller, city, country, category. Never guess a value.
2. Build the prompts with `python3 tools/audit.py build --profile <profile.json> --out <run folder>`. It writes `prompts.csv` and `results.csv`.
3. Ask the questions with `status` set to `ready`, either in a chat tool the owner allows or from the owner's pasted answers. With an API, the owner sets `AUDIT_API_BASE` and `AUDIT_API_KEY` in the environment, and you run `python3 tools/audit.py run --prompts <prompts.csv> --out <results.csv>`. Never read a key from a file or write one down. Say what the calls may cost before a full run.
4. Save each answer with its date and tool name in `results.csv`.
5. Score each row as pass, partial, fail or skip by comparing the answer with `what_a_good_answer_shows` and the owner's real website. Add a note to every partial and fail.
6. Run `python3 tools/audit.py summary --results <results.csv>`.
7. Write the fix list from `fix-guide/fix-map.md`.

## What you never do

- Change the store, its website, its listings or settings.
- Post, message, comment or contact anyone.
- Invent a store fact, price, policy or city.
- Treat one AI answer as proof. AI answers change over time, and the 337 questions have not yet been tested against real AI answers.

Files: `questions/ghost-shopper-questions.csv` (337 rows), `questions/sections.md`, `scorecard/scorecard-template.csv` (337 rows), `fix-guide/fix-map.md`, `tools/audit.py`, `dashboard/index.html`, `sample/` (SAMPLE files only). Tests: `python3 -m unittest tests`.
