# /ghost-audit

Run the Ghost Shopper Audit for an online store. The kit has 337 customer questions.

1. Ask the owner only for the profile fields that are missing: store, website, best_seller, city, country, category.
2. Build the prompts: `python3 tools/audit.py build --profile <profile.json> --out <run folder>`.
3. Ask each `ready` question in an AI chat tool, or ask the owner to paste the answers. With an API, set `AUDIT_API_BASE` and `AUDIT_API_KEY` in the environment yourself, then run `python3 tools/audit.py run --prompts <prompts.csv> --out <results.csv>`.
4. Save each answer in `results.csv` with the date and the tool name.
5. Score each row against its `what_a_good_answer_shows` sentence and the owner's real website: pass, partial, fail or skip. Note every partial and fail.
6. Run `python3 tools/audit.py summary --results <results.csv>` and report the counts.
7. Write the fix list from `fix-guide/fix-map.md`: the page, the one change, and the check to repeat.

Rules: never change the store or post anything, never invent a store fact, say that AI answers change and a wrong answer is a signal to check, and keep the results private.
