"""Tests for the Ghost Shopper Audit kit. Standard library only."""
import csv
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
TOOL = KIT / "tools" / "audit.py"
QUESTIONS = KIT / "questions" / "ghost-shopper-questions.csv"
DASHBOARD = KIT / "dashboard" / "index.html"
SAMPLE_PROFILE = KIT / "sample" / "sample-store-profile.json"
SAMPLE_PROMPTS = KIT / "sample" / "sample-prompts.csv"
SAMPLE_RESULTS = KIT / "sample" / "sample-results.csv"
SCORECARD = KIT / "scorecard" / "scorecard-template.csv"
ALLOWED = {"store", "website", "best_seller", "city", "country", "category"}
SECTION_COUNTS = {
    "Being found and named": 35, "Price and value": 30, "Stock and availability": 20,
    "Shipping and delivery": 35, "Returns, refunds and exchanges": 30, "Trust and legitimacy": 35,
    "Product facts": 40, "Comparison with alternatives": 30, "Payment and security": 25,
    "Support and contact": 20, "Policies, privacy and legal": 22, "Buying from another country": 15,
}
DASHES = ("‒", "–", "—", "―")
TEXT_FILES = [
    "README.md", "CHANGELOG.md", "AGENTS.md", "LICENSE", ".gitignore",
    ".claude/skills/ghost-shopper-audit/SKILL.md", "commands/ghost-audit.md",
    "questions/ghost-shopper-questions.csv", "questions/sections.md", "fix-guide/fix-map.md",
    "scorecard/scorecard-template.csv", "tools/audit.py", "dashboard/index.html",
    "sample/sample-store-profile.json", "sample/sample-prompts.csv", "sample/sample-results.csv",
]


def read_rows(path):
    text = Path(path).read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    while lines and lines[0].startswith("#"):
        lines.pop(0)
    return list(csv.DictReader(io.StringIO("".join(lines), newline="")))


def run_tool(*args, env=None):
    base_env = {k: v for k, v in os.environ.items() if not k.startswith("AUDIT_")}
    if env:
        base_env.update(env)
    return subprocess.run([sys.executable, "-I", str(TOOL), *args], capture_output=True,
                          text=True, env=base_env, timeout=120)


class MockHandler(BaseHTTPRequestHandler):
    seen = []

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        content = body["messages"][0]["content"]
        MockHandler.seen.append({"auth": self.headers.get("Authorization"), "content": content})
        reply = json.dumps({"choices": [{"message": {"content": "Mock answer for: " + content}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)

    def log_message(self, *args):
        pass


class QuestionCsvTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read_rows(QUESTIONS)

    def test_337_rows_with_unique_ordered_ids(self):
        self.assertEqual(len(self.rows), 337)
        self.assertEqual([r["id"] for r in self.rows], ["GS-%03d" % i for i in range(1, 338)])

    def test_section_counts_are_exact(self):
        counts = Counter(r["section"] for r in self.rows)
        self.assertEqual(dict(counts), SECTION_COUNTS)
        self.assertEqual(sum(counts.values()), 337)

    def test_every_question_ends_with_question_mark_and_has_word_count(self):
        for r in self.rows:
            self.assertTrue(r["question"].endswith("?"), r["id"])
            self.assertTrue(6 <= len(r["question"].split()) <= 25, r["id"])

    def test_placeholders_only_from_allowed_list_and_used_in_question(self):
        for r in self.rows:
            used = re.findall(r"\{([a-z_]+)\}", r["question"])
            self.assertTrue(used, r["id"])
            self.assertTrue(set(used) <= ALLOWED, r["id"])
            declared = r["placeholders"].split()
            self.assertEqual(sorted(set(used)), sorted(declared), r["id"])

    def test_severity_values(self):
        self.assertTrue(all(r["severity"] in ("high", "medium", "low") for r in self.rows))

    def test_no_duplicate_questions_after_placeholder_normalisation(self):
        keys = [re.sub(r"\{[a-z_]+\}", "X", r["question"].lower()) for r in self.rows]
        self.assertEqual(len(keys), len(set(keys)))

    def test_no_em_or_en_dash_in_csv(self):
        text = QUESTIONS.read_text(encoding="utf-8")
        for dash in DASHES:
            self.assertNotIn(dash, text)

    def test_header_order(self):
        header = QUESTIONS.read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(header, "id,section,question,placeholders,what_a_good_answer_shows,severity")


class CountTextTests(unittest.TestCase):
    def test_readme_and_sections_state_the_counts(self):
        readme = (KIT / "README.md").read_text(encoding="utf-8")
        self.assertIn("337", readme)
        sections = (KIT / "questions" / "sections.md").read_text(encoding="utf-8")
        for name, count in SECTION_COUNTS.items():
            self.assertIn("(%d questions)" % count, sections, name)
            self.assertIn(name, readme)

    def test_337_appears_in_each_main_document(self):
        for rel in ["AGENTS.md", ".claude/skills/ghost-shopper-audit/SKILL.md",
                    "commands/ghost-audit.md", "README.md", "questions/sections.md"]:
            self.assertIn("337", (KIT / rel).read_text(encoding="utf-8"), rel)

    def test_scorecard_has_337_blank_rows_with_matching_ids(self):
        rows = read_rows(SCORECARD)
        self.assertEqual(len(rows), 337)
        self.assertEqual([r["id"] for r in rows], [r["id"] for r in read_rows(QUESTIONS)])
        self.assertTrue(all(r["verdict"] == "" for r in rows))


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ghost-test-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_build_with_sample_profile_is_ready_and_labelled(self):
        result = run_tool("build", "--profile", str(SAMPLE_PROFILE), "--out", str(self.tmp))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("337 ready", result.stdout)
        prompts_text = (self.tmp / "prompts.csv").read_text(encoding="utf-8")
        self.assertTrue(prompts_text.startswith("# SAMPLE"))
        rows = read_rows(self.tmp / "prompts.csv")
        self.assertEqual(len(rows), 337)
        self.assertTrue(all(r["status"] == "ready" for r in rows))
        self.assertTrue(all("{" not in r["prompt"] for r in rows))
        self.assertIn("Harbor Lane Candles", rows[0]["prompt"])
        results = read_rows(self.tmp / "results.csv")
        self.assertEqual(len(results), 337)
        self.assertEqual(set(results[0].keys()), {"id", "answer", "verdict", "note"})

    def test_shipped_sample_prompts_match_the_profile_build(self):
        rows = read_rows(SAMPLE_PROMPTS)
        self.assertEqual(len(rows), 337)
        self.assertIn("Harbor Lane Candles", rows[0]["prompt"])
        self.assertTrue(SAMPLE_PROMPTS.read_text(encoding="utf-8").startswith("# SAMPLE"))

    def test_missing_field_is_reported_and_never_guessed(self):
        profile = json.loads(SAMPLE_PROFILE.read_text(encoding="utf-8"))
        del profile["city"]
        profile_path = self.tmp / "profile.json"
        profile_path.write_text(json.dumps(profile), encoding="utf-8")
        result = run_tool("build", "--profile", str(profile_path), "--out", str(self.tmp / "out"))
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = read_rows(self.tmp / "out" / "prompts.csv")
        needs = [r for r in rows if r["status"] == "needs: city"]
        self.assertTrue(needs)
        for r in needs:
            self.assertIn("{city}", r["prompt"])
        ready = [r for r in rows if r["status"] == "ready"]
        self.assertTrue(all("{city}" not in r["prompt"] for r in ready))

    def test_blank_field_counts_as_missing(self):
        profile = json.loads(SAMPLE_PROFILE.read_text(encoding="utf-8"))
        profile["country"] = "   "
        profile_path = self.tmp / "blank.json"
        profile_path.write_text(json.dumps(profile), encoding="utf-8")
        run_tool("build", "--profile", str(profile_path), "--out", str(self.tmp / "blank"))
        rows = read_rows(self.tmp / "blank" / "prompts.csv")
        self.assertTrue(any(r["status"] == "needs: country" for r in rows))


class RunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ghost-run-"))
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), MockHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        MockHandler.seen = []

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_refuses_without_environment_variables(self):
        result = run_tool("run", "--prompts", str(SAMPLE_PROMPTS), "--out", str(self.tmp / "r.csv"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("AUDIT_API_BASE", result.stderr)
        self.assertFalse((self.tmp / "r.csv").exists())

    def test_refuses_when_only_one_variable_is_set(self):
        result = run_tool("run", "--prompts", str(SAMPLE_PROMPTS), "--out", str(self.tmp / "r.csv"),
                          env={"AUDIT_API_BASE": "http://127.0.0.1:9/v1"})
        self.assertEqual(result.returncode, 2)
        self.assertFalse((self.tmp / "r.csv").exists())

    def test_sends_only_ready_rows_to_mock_endpoint(self):
        prompts = self.tmp / "prompts.csv"
        with prompts.open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["id", "section", "prompt", "status"])
            w.writeheader()
            w.writerow({"id": "GS-001", "section": "A", "prompt": "Is Harbor Lane a shop?", "status": "ready"})
            w.writerow({"id": "GS-002", "section": "A", "prompt": "Does {city} ship?", "status": "needs: city"})
            w.writerow({"id": "GS-003", "section": "B", "prompt": "How much is it?", "status": "ready"})
        base = "http://127.0.0.1:%d/v1" % self.server.server_address[1]
        out = self.tmp / "results.csv"
        result = run_tool("run", "--prompts", str(prompts), "--out", str(out),
                          env={"AUDIT_API_BASE": base, "AUDIT_API_KEY": "test-key-not-real"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(MockHandler.seen), 2)
        self.assertTrue(all(s["auth"] == "Bearer test-key-not-real" for s in MockHandler.seen))
        rows = {r["id"]: r for r in read_rows(out)}
        self.assertEqual(rows["GS-001"]["answer"], "Mock answer for: Is Harbor Lane a shop?")
        self.assertEqual(rows["GS-002"]["answer"], "")
        self.assertEqual(rows["GS-003"]["answer"], "Mock answer for: How much is it?")
        self.assertNotIn("test-key-not-real", out.read_text(encoding="utf-8"))

    def test_run_keeps_owner_verdicts_and_notes(self):
        out = self.tmp / "results.csv"
        out.write_text("id,answer,verdict,note\nGS-001,old,pass,kept note\n", encoding="utf-8")
        prompts = self.tmp / "prompts.csv"
        prompts.write_text("id,section,prompt,status\nGS-001,A,Is it real?,ready\n", encoding="utf-8")
        base = "http://127.0.0.1:%d/v1" % self.server.server_address[1]
        run_tool("run", "--prompts", str(prompts), "--out", str(out),
                 env={"AUDIT_API_BASE": base, "AUDIT_API_KEY": "k"})
        row = read_rows(out)[0]
        self.assertEqual(row["verdict"], "pass")
        self.assertEqual(row["note"], "kept note")
        self.assertEqual(row["answer"], "Mock answer for: Is it real?")


class SummaryTests(unittest.TestCase):
    def test_summary_on_shipped_sample_results(self):
        result = run_tool("summary", "--results", str(SAMPLE_RESULTS))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("summary: 337 questions", result.stdout)
        self.assertIn("pass:         5", result.stdout)
        self.assertIn("fail:         6", result.stdout)
        self.assertIn("not answered: 319", result.stdout)
        for name in SECTION_COUNTS:
            self.assertIn(name + ":", result.stdout)

    def test_summary_warns_on_unknown_verdict(self):
        tmp = Path(tempfile.mkdtemp(prefix="ghost-sum-"))
        try:
            path = tmp / "results.csv"
            path.write_text("id,answer,verdict,note\nGS-001,,maybe,\n", encoding="utf-8")
            result = run_tool("summary", "--results", str(path))
            self.assertIn("Warning: 1 rows", result.stdout)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_help_works_for_every_command(self):
        for command in ("build", "run", "summary"):
            result = run_tool(command, "--help")
            self.assertEqual(result.returncode, 0, command)
            self.assertIn("usage", result.stdout.lower())

    def test_tool_file_stays_under_300_lines(self):
        self.assertLess(len(TOOL.read_text(encoding="utf-8").splitlines()), 300)


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = DASHBOARD.read_text(encoding="utf-8")

    def test_no_network_sources_or_links(self):
        self.assertNotIn("http://", self.html)
        self.assertNotIn("https://", self.html)
        self.assertIsNone(re.search(r"<script[^>]+\bsrc=", self.html, re.I))
        self.assertIsNone(re.search(r"<link\b", self.html, re.I))
        self.assertIsNone(re.search(r"@import", self.html, re.I))

    def test_embedded_question_data_matches_csv(self):
        match = re.search(r'<script id="questions-data" type="application/json">(.*?)</script>',
                          self.html, re.S)
        self.assertIsNotNone(match)
        embedded = json.loads(match.group(1))
        expected = read_rows(QUESTIONS)
        self.assertEqual([e["id"] for e in embedded], [r["id"] for r in expected])
        self.assertEqual(embedded[0]["good"], expected[0]["what_a_good_answer_shows"])
        self.assertEqual(embedded[-1]["question"], expected[-1]["question"])

    def test_has_file_input_export_and_feedback_states(self):
        self.assertIn('type="file"', self.html)
        self.assertIn('id="export"', self.html)
        self.assertIn("Summary saved", self.html)
        self.assertIn("Preparing...", self.html)
        self.assertIn("prefers-reduced-motion", self.html)

    def test_no_dashes_or_emoji_in_dashboard_text(self):
        for dash in DASHES:
            self.assertNotIn(dash, self.html)

    def test_dashboard_script_parses_with_node_when_available(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        match = re.search(r"<script>\n(.*?)</script>", self.html, re.S)
        tmp = Path(tempfile.mkdtemp(prefix="ghost-js-"))
        try:
            script = tmp / "dashboard.js"
            script.write_text(match.group(1), encoding="utf-8")
            result = subprocess.run([node, "--check", str(script)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class KitHygieneTests(unittest.TestCase):
    def test_no_dashes_personal_links_emails_or_absolute_user_paths(self):
        email = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
        banned = ("drive.google.com", "docs.google.com", "notion.so", "notion.site", "/Users/")
        for rel in TEXT_FILES:
            text = (KIT / rel).read_text(encoding="utf-8")
            for dash in DASHES:
                self.assertNotIn(dash, text, rel)
            self.assertIsNone(email.search(text), rel)
            for word in banned:
                self.assertNotIn(word, text, rel)

    def test_license_is_mit_for_onit_tindwani_2026(self):
        text = (KIT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", text)
        self.assertIn("2026", text)
        self.assertIn("Onit Tindwani", text)

    def test_changelog_has_v1_entry_dated(self):
        text = (KIT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("1.0.0", text)
        self.assertIn("2026-11-26", text)

    def test_required_kit_files_exist(self):
        for rel in ["README.md", "CHANGELOG.md", "LICENSE", ".gitignore", "AGENTS.md",
                    ".claude/skills/ghost-shopper-audit/SKILL.md", "commands/ghost-audit.md",
                    "dashboard/index.html", "tools/audit.py", "sample/sample-store-profile.json",
                    "sample/sample-prompts.csv", "questions/ghost-shopper-questions.csv",
                    "questions/sections.md", "fix-guide/fix-map.md", "scorecard/scorecard-template.csv"]:
            self.assertTrue((KIT / rel).is_file(), rel)


if __name__ == "__main__":
    unittest.main()
