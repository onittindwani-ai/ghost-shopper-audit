#!/usr/bin/env python3
"""Ghost Shopper Audit command line tool. Standard library only.

Commands:
  build    fill the 337 questions from a store profile JSON file and write
           prompts.csv and results.csv into an output folder
  run      send the ready prompts to an OpenAI-compatible chat endpoint and
           write the answers into results.csv (needs two environment variables)
  summary  count verdicts and sections in a results.csv file

Run "python3 tools/audit.py <command> --help" for the options.
"""
import argparse
import csv
import io
import json
import os
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent.parent
QUESTIONS_PATH = KIT_DIR / "questions" / "ghost-shopper-questions.csv"
PROFILE_FIELDS = ("store", "website", "best_seller", "city", "country", "category")
VERDICTS = ("pass", "partial", "fail", "skip")
NOT_ANSWERED = "not answered"
PLACEHOLDER_RE = re.compile(r"\{([a-z_]+)\}")
PROMPT_FIELDS = ["id", "section", "prompt", "status"]
RESULT_FIELDS = ["id", "answer", "verdict", "note"]
SAMPLE_PREFIX = "SAMPLE"
DEFAULT_MODEL = "gpt-4o-mini"
TIMEOUT_SECONDS = 90


def read_table(path):
    """Return (leading label lines, rows). Leading lines that start with '#' are labels."""
    text = Path(path).read_text(encoding="utf-8-sig")
    lines = text.splitlines(keepends=True)
    comments = []
    while lines and lines[0].startswith("#"):
        comments.append(lines.pop(0).rstrip("\r\n"))
    rows = list(csv.DictReader(io.StringIO("".join(lines), newline="")))
    return comments, rows


def write_table(path, fields, rows, comments=()):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        for line in comments:
            handle.write(line + "\n")
        writer = csv.DictWriter(handle, fieldnames=fields, quoting=csv.QUOTE_MINIMAL,
                                extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def load_questions(path=QUESTIONS_PATH):
    _, rows = read_table(path)
    return rows


def fill_prompt(question, profile):
    """Return (status, prompt). Never guesses a value: a missing field leaves the question unfilled."""
    used = []
    for name in PLACEHOLDER_RE.findall(question):
        if name not in used:
            used.append(name)
    missing = [name for name in used if not str(profile.get(name, "")).strip()]
    if missing:
        return "needs: " + ", ".join(missing), question
    prompt = question
    for name in used:
        prompt = prompt.replace("{%s}" % name, str(profile[name]).strip())
    return "ready", prompt


def cmd_build(args):
    profile = json.loads(Path(args.profile).read_text(encoding="utf-8"))
    if not isinstance(profile, dict):
        sys.exit("The profile must be a JSON object with the keys: " + ", ".join(PROFILE_FIELDS))
    note = str(profile.get("_note", ""))
    comments = ["# " + note] if note.startswith(SAMPLE_PREFIX) else []
    out = Path(args.out)
    previous = {}
    if (out / "results.csv").exists():
        _, old_rows = read_table(out / "results.csv")
        previous = {row["id"]: row for row in old_rows}
    prompts, results, ready = [], [], 0
    for question in load_questions():
        status, prompt = fill_prompt(question["question"], profile)
        ready += status == "ready"
        prompts.append({"id": question["id"], "section": question["section"],
                        "prompt": prompt, "status": status})
        kept = previous.get(question["id"], {})
        results.append({"id": question["id"], "answer": kept.get("answer", ""),
                        "verdict": kept.get("verdict", ""), "note": kept.get("note", "")})
    write_table(out / "prompts.csv", PROMPT_FIELDS, prompts, comments)
    write_table(out / "results.csv", RESULT_FIELDS, results, comments)
    print("Built %d prompts: %d ready, %d need profile fields." % (len(prompts), ready, len(prompts) - ready))
    print("Wrote " + str(out / "prompts.csv"))
    print("Wrote " + str(out / "results.csv") + " (existing answers and notes are kept)")
    return 0


def ask_model(base, key, model, prompt):
    body = json.dumps({"model": model, "temperature": 0,
                       "messages": [{"role": "user", "content": prompt}]}).encode("utf-8")
    request = urllib.request.Request(
        base.rstrip("/") + "/chat/completions", data=body, method="POST",
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return str(payload["choices"][0]["message"]["content"]).strip()


def cmd_run(args):
    base = os.environ.get("AUDIT_API_BASE", "").strip()
    key = os.environ.get("AUDIT_API_KEY", "").strip()
    if not base or not key:
        print("Refused: set AUDIT_API_BASE and AUDIT_API_KEY in your environment first. "
              "This tool never reads keys from a file.", file=sys.stderr)
        return 2
    model = os.environ.get("AUDIT_MODEL", "").strip() or DEFAULT_MODEL
    comments, prompts = read_table(args.prompts)
    out = Path(args.out)
    existing = {}
    if out.exists():
        _, old_rows = read_table(out)
        existing = {row["id"]: row for row in old_rows}
    ready = [row for row in prompts if row["status"] == "ready"]
    print("%d ready, %d skipped because they are not ready." % (len(ready), len(prompts) - len(ready)))
    failures = 0
    for number, prompt_row in enumerate(ready, start=1):
        row = existing.get(prompt_row["id"], {})
        try:
            answer = ask_model(base, key, model, prompt_row["prompt"])
        except (OSError, ValueError, KeyError, IndexError) as error:
            failures += 1
            print("[%d/%d] %s failed: %s" % (number, len(ready), prompt_row["id"], type(error).__name__),
                  file=sys.stderr)
            continue
        row = dict(row, answer=answer)
        existing[prompt_row["id"]] = row
        print("[%d/%d] %s answered" % (number, len(ready), prompt_row["id"]))
    results = []
    for prompt_row in prompts:
        row = existing.get(prompt_row["id"], {})
        results.append({"id": prompt_row["id"], "answer": row.get("answer", ""),
                        "verdict": row.get("verdict", ""), "note": row.get("note", "")})
    write_table(out, RESULT_FIELDS, results, comments)
    print("Wrote %s. Failed requests: %d." % (out, failures))
    return 0 if failures == 0 else 1


def cmd_summary(args):
    sections = {q["id"]: q["section"] for q in load_questions()}
    _, rows = read_table(args.results)
    verdict_of = {}
    invalid = 0
    for row in rows:
        verdict = (row.get("verdict") or "").strip().lower()
        if verdict and verdict not in VERDICTS:
            invalid += 1
        verdict_of[row.get("id", "")] = verdict if verdict in VERDICTS else ""
    totals = Counter()
    by_section = {}
    for qid, section in sections.items():
        verdict = verdict_of.get(qid) or NOT_ANSWERED
        totals[verdict] += 1
        by_section.setdefault(section, Counter())[verdict] += 1
    print("Ghost Shopper Audit summary: %d questions" % len(sections))
    for verdict in VERDICTS + (NOT_ANSWERED,):
        print("  %-13s %d" % (verdict + ":", totals[verdict]))
    print("")
    print("By section (pass / partial / fail / skip / not answered, pass rate of rated rows):")
    for section, counts in by_section.items():
        rated = counts["pass"] + counts["partial"] + counts["fail"]
        rate = "n/a" if rated == 0 else "%d%%" % round(100 * counts["pass"] / rated)
        print("  %s: %d / %d / %d / %d / %d, pass rate %s" % (
            section, counts["pass"], counts["partial"], counts["fail"], counts["skip"],
            counts[NOT_ANSWERED], rate))
    if invalid:
        print("")
        print("Warning: %d rows have a verdict other than pass, partial, fail or skip." % invalid)
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description="Ghost Shopper Audit: build, run and summarise the 337 questions.")
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="fill the questions from a store profile JSON file")
    build.add_argument("--profile", required=True, help="store profile JSON (keys: %s)" % ", ".join(PROFILE_FIELDS))
    build.add_argument("--out", required=True, help="output folder for prompts.csv and results.csv")
    build.set_defaults(func=cmd_build)
    run = sub.add_parser("run", help="send ready prompts to an OpenAI-compatible endpoint")
    run.add_argument("--prompts", required=True, help="prompts.csv written by build")
    run.add_argument("--out", required=True, help="results.csv to write (created or updated)")
    run.set_defaults(func=cmd_run)
    summary = sub.add_parser("summary", help="count verdicts and sections in results.csv")
    summary.add_argument("--results", required=True, help="results.csv to read")
    summary.set_defaults(func=cmd_summary)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
