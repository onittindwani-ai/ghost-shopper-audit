# Ghost Shopper Audit

A free kit with **337 customer questions** for checking what an AI assistant tells shoppers about your online store.

Give the kit your store's basic facts (name, website, country, city, best seller and product category). It turns the 337 questions into ready prompts, you or your AI agent ask them in any AI chat tool, and you score the answers. It shows whether an AI names your store at all, quotes your price, stock, shipping and policies correctly, and which competitor it names instead.

It does not guarantee any sales result, and it does not claim any AI tool is accurate.

## What is inside

| Path | What it is | Count |
| --- | --- | --- |
| `questions/ghost-shopper-questions.csv` | The questions, with the placeholders, what a good answer shows and a severity | 337 questions |
| `questions/sections.md` | What each section tests and why a shopper asks | 12 sections |
| `scorecard/scorecard-template.csv` | One row per question for your verdict (pass, partial, fail, skip) | 337 rows |
| `fix-guide/fix-map.md` | What to check and change on your website for 12 failure types | 12 entries |
| `tools/audit.py` | Commands: `build`, `run`, `summary` (standard library only) | 3 commands |
| `dashboard/index.html` | Offline results dashboard. Load your results file in the browser | 1 file |
| `sample/` | A fictional store profile, sample prompts and sample results, all labelled SAMPLE | 3 files |
| `tests/` | Tests for the questions, the tool, the sample files and the dashboard | run with one command |
| `.claude/skills/ghost-shopper-audit/SKILL.md` | Claude Code skill for the audit | 1 skill |
| `commands/ghost-audit.md` | Claude Code command with the steps in short form | 1 command |
| `AGENTS.md` | The same working instructions for Codex | 1 file |

## The 12 sections (337 questions in total)

- Being found and named: 35
- Price and value: 30
- Stock and availability: 20
- Shipping and delivery: 35
- Returns, refunds and exchanges: 30
- Trust and legitimacy: 35
- Product facts: 40
- Comparison with alternatives: 30
- Payment and security: 25
- Support and contact: 20
- Policies, privacy and legal: 22
- Buying from another country: 15

## A 5 minute start

Requirements: Python 3 (no packages to install) and a web browser.

1. Open a terminal in this folder and try the sample:
   `python3 tools/audit.py build --profile sample/sample-store-profile.json --out run/sample`
   This writes `run/sample/prompts.csv` with all 337 questions filled for the fictional store.
2. Open `dashboard/index.html` in your browser and load `sample/sample-results.csv`. It shows example verdicts so you can see the layout. The sample answers are synthetic.
3. For your own store, copy `sample/sample-store-profile.json` to a new file (for example `my-store/profile.json`), replace the values with your real facts, and run `build` with `--out my-store`. If a field is blank, the tool says which field is missing and leaves those questions unfilled. It never guesses a value.
4. Ask the questions. Either paste each prompt from `prompts.csv` into an AI chat tool, or run the `run` command with your AI endpoint (see below). Write each answer and a verdict into `results.csv`.
5. Load `results.csv` into `dashboard/index.html`, or run `python3 tools/audit.py summary --results my-store/results.csv`.

### Running the questions with an API (optional)

The `run` command sends each ready prompt to an OpenAI-compatible chat endpoint. It refuses to start unless two environment variables are set. Keys are never read from a file.

```
export AUDIT_API_BASE="https://your-provider.example/v1"
export AUDIT_API_KEY="your key"
export AUDIT_MODEL="the model name your provider lists"   # optional, defaults to gpt-4o-mini
python3 tools/audit.py run --prompts my-store/prompts.csv --out my-store/results.csv
```

Calls to the endpoint may cost money, depending on your provider. Check the price before a full run of 337 questions.

## How an AI agent uses this kit

Claude Code and Codex can run the audit for you. The agent asks you only for the store facts that are missing, builds the prompts, asks the questions in a chat tool it can use or asks you to paste the answers, records each answer, scores each row against the "what a good answer shows" sentence, and writes a summary and a fix list from `fix-guide/fix-map.md`. The agent never changes your store, never posts anything and never invents a store fact. The full steps are in `.claude/skills/ghost-shopper-audit/SKILL.md`, `commands/ghost-audit.md` and `AGENTS.md`.

## Running the tests

From this folder:

```
python3 -m unittest tests
```

The tests check the 337 questions, the section counts, the placeholder rule, the build with the sample profile, the missing field handling, the refusal without environment variables, a run against a local mock server, the summary, and that the dashboard loads no external scripts or links.

## Honest limits

- The questions were written by Claude and have not yet been tested against real AI answers. Expect some questions to need rewording after your first run.
- AI tools change their answers over time, and the same question can get a different answer on a different day or in a different tool. Record the date and the tool with each answer.
- A wrong answer found is a signal to check the facts on your website. It is not proof of harm, and a right answer is not proof of a sale.
- The verdicts are yours. The kit does not decide them for you.
- The kit does not guarantee sales, rankings or any result from changing your website.
- The dashboard reads the file in your browser and sends nothing anywhere. Keep your results file private, because it can contain your store's details and AI answers.

## License

MIT. See `LICENSE`. Copyright (c) 2026 Onit Tindwani.
