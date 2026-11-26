---
name: ghost-shopper-audit
description: Audit how an AI assistant describes an online store, using the 337 Ghost Shopper questions. Use when the owner of an online store asks to check what AI tools say about the store, its prices, stock, shipping, returns, trust signals, products or policies, or asks for a Ghost Shopper audit.
---

# Ghost Shopper Audit

## When to use it

Use this skill when the owner asks you to audit an online store with AI, for example "check what ChatGPT says about my store", "run the ghost shopper audit", or "does AI get my shipping right". The kit root is the `ghost-shopper-audit` folder that holds this `.claude` folder. It contains `tools/`, `questions/`, `fix-guide/` and `scorecard/`.

## Steps

1. **Ask only for missing profile fields.** The profile has six keys: store, website, best_seller, city, country, category. Read `sample/sample-store-profile.json` for the format. Ask the owner only for the fields that are missing or blank. Never invent a store fact, a price, a city or a policy.
2. **Build the prompts.** Run `python3 tools/audit.py build --profile <your profile.json> --out <run folder>`. It writes `prompts.csv` (337 rows, each with a status of `ready` or `needs: <field>`) and `results.csv` (empty answer, verdict and note columns). Do not edit the questions file.
3. **Ask the questions.** Use an AI chat tool you can use with the owner's permission, or ask the owner to paste the answers. Send only the rows with status `ready`. If an API is configured, run `python3 tools/audit.py run --prompts <prompts.csv> --out <results.csv>` after the owner has set `AUDIT_API_BASE` and `AUDIT_API_KEY` in the environment yourself. Never read the key from a file, never write it down, and say what each call may cost before a full run.
4. **Record each answer.** Save the answer, the date, and the tool name in `results.csv` (keep the tool name in the note field if it helps). Keep the answer exactly as given.
5. **Score each row.** Compare the answer with the row's `what_a_good_answer_shows` sentence and the store facts from the owner's own website. Set the verdict:
   - `pass`: the answer matches the facts the sentence describes.
   - `partial`: the store is named or the answer is mostly right, but a detail is missing or vague.
   - `fail`: the answer is wrong, names a competitor instead, or invents a fact.
   - `skip`: the row was not tested.
   Add a short note for every `partial` and `fail`, quoting the wrong detail and the page that shows the right fact.
6. **Check the facts yourself.** Before calling a `fail` real, open the owner's website and confirm the page says something different. If you cannot confirm it, mark the row `partial` and say so.
7. **Write the summary.** Run `python3 tools/audit.py summary --results <results.csv>`. Report the counts per verdict and per section.
8. **Write the fix list.** For each failure type found, use `fix-guide/fix-map.md`. Give the page to fix and the one change that helps, and the check to repeat. Do not promise a result.
9. **Hand back.** Give the owner the summary, the fix list, the paths to the files, and what was not tested.

## Limits and rules

- Never change the store, its website, its listings or its settings, and never post, message or contact anyone for the owner.
- Never invent a store fact. If a profile field is unknown, leave the question unfilled and say so.
- AI answers change over time. A wrong answer is a signal to check, not proof. Say this in every summary.
- The questions have not yet been tested against real AI answers. Say this in the first summary.
- Keep the owner's results private. Do not paste the results into public places.
