#!/usr/bin/env python3
"""Tests for the outcome loop's three scripts (2026-11-12): corrections_rate.py, stale_rules.py, weekly_review.sh.
Written before the scripts; pre-registered in experiments/hypothesis-2026-11-12-qa-loop.md."""
import json, os, subprocess, sys, tempfile, textwrap, unittest, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))


def run(*args, cwd=None):
    return subprocess.run(list(args), capture_output=True, text=True, cwd=cwd)


LOG = textwrap.dedent("""\
    # Corrections log

    | Date | What was said | What the records showed | How it was caught | The check that prevents it |
    |---|---|---|---|---|
    | 2026-11-11 | A | B | `git log -S` on the two scripts, then a replay | c |
    | 2026-11-11 | A | B | Reading the league move ledger | c |
    | 2026-11-11 | A | B | The owner's screenshot | c |
    | 2026-11-12 | A | B | The box-score split, run at the owner's request | c |
    | 2026-11-12 | A | B | Re-running attack A-10 | c |
    | 2026-11-20 | A | B | The session's own run | c |
    | not-a-date | A | B | whatever | c |
    """)


class CorrectionsRate(unittest.TestCase):
    S = os.path.join(HERE, "corrections_rate.py")

    def log(self, text):
        fd, p = tempfile.mkstemp(suffix=".md")
        os.write(fd, text.encode()); os.close(fd)
        self.addCleanup(os.unlink, p)
        return p

    def test_counts_by_iso_week_and_who_caught(self):
        r = run("python3", self.S, self.log(LOG), "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        j = json.loads(r.stdout)
        self.assertEqual(j["rows"], 6)
        self.assertEqual(j["unparsed"], 1)                       # the malformed row is counted, never dropped
        # rewritten 2026-12-14 (Unit 1, D-U1a): five-column rows are now also counted as inferred
        self.assertEqual(j["weeks"]["2026-W46"], {"total": 5, "owner_caught": 2, "session_caught": 3, "auditor_caught": 0, "inferred": 5})
        self.assertEqual(j["weeks"]["2026-W47"], {"total": 1, "owner_caught": 0, "session_caught": 1, "auditor_caught": 0, "inferred": 1})

    def test_missing_or_empty_log_is_zero_not_an_error(self):
        for p in ("/nonexistent/corrections-log.md", self.log("# Corrections log\n")):
            r = run("python3", self.S, p, "--json")
            self.assertEqual(r.returncode, 0)
            self.assertEqual(json.loads(r.stdout)["rows"], 0)

    def test_text_line_names_the_rate(self):
        r = run("python3", self.S, self.log(LOG))
        self.assertRegex(r.stdout, r"CORRECTIONS: 6 rows, 1 unparsed .*2026-W46: 5 \(owner caught 2\)")

    def test_a_pipe_inside_a_cell_does_not_shift_who_caught_it(self):
        # refutation pass 2026-11-12: `a | b` in the second cell moved "The owner saw it" out of column 4
        # header rewritten 2026-12-14 (Unit 1, OS-5): cells are read by header name, so the header must name them
        p = self.log(OLD_HEAD + "| 2026-11-12 | used `a | b` here | x | The owner saw it | y |\n")
        j = json.loads(run("python3", self.S, p, "--json").stdout)
        self.assertEqual(j["weeks"]["2026-W46"]["owner_caught"], 1)

    def test_template_parses_as_empty(self):
        r = run("python3", self.S, os.path.join(HERE, "..", "corrections-log.template.md"), "--json")
        self.assertEqual(json.loads(r.stdout)["rows"], 0)


class StaleRules(unittest.TestCase):
    S = os.path.join(HERE, "stale_rules.py")

    def tree(self, body):
        d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, ".claude", "skills", "x"))
        open(os.path.join(d, ".claude", "skills", "x", "SKILL.md"), "w").write(body)
        return d

    def test_old_marker_listed_fresh_marker_not(self):
        today = datetime.date(2026, 11, 12)
        # blank lines added 2026-12-14 (Unit 1, D-U1b): one paragraph is one rule, so three rules need three paragraphs
        d = self.tree("- Authored 2026-08-03; UNMEASURED — candidate.\n\n- Reworded %s and is **UNMEASURED**.\n\n- Measured 2026-07-11, 4/4.\n" % today)
        r = run("python3", self.S, "--root", d, "--today", str(today), "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        j = json.loads(r.stdout)
        self.assertEqual([(x["date"], x["age_days"]) for x in j["stale"]], [("2026-08-03", 101)])
        self.assertEqual(j["fresh"], 1)

    def test_undated_marker_is_reported_as_undated(self):
        d = self.tree("This wording is UNMEASURED.\n")
        j = json.loads(run("python3", self.S, "--root", d, "--today", "2026-11-12", "--json").stdout)
        self.assertEqual(j["undated"], 1)

    def test_runs_on_this_repository(self):
        r = run("python3", self.S, "--root", REPO, "--today", "2026-11-12")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, r"STALE RULES: \d+ rules \(\d+ marker lines\) older than 60 days")  # 2026-12-14, OS-1


def _tmpfile(case, text, suffix=".md"):
    fd, p = tempfile.mkstemp(suffix=suffix)
    os.write(fd, text.encode()); os.close(fd)
    case.addCleanup(os.unlink, p)
    return p


OLD_HEAD = "| Date | What was said | What the records showed | How it was caught | The check that prevents it |\n|---|---|---|---|---|\n"
NEW_HEAD = ("| Date | What was said | What the records showed | How it was caught | The check that prevents it | Caught by |\n"
            "|---|---|---|---|---|---|\n")


class Unit1CorrectionsRate(unittest.TestCase):
    """Second gate-fix PR, Unit 1 (experiments/hypothesis-2026-12-14-outcome-scripts.md): OS-4, OS-5, OS-7, OS-8, CA-3."""
    S = os.path.join(HERE, "corrections_rate.py")

    def rate(self, text):
        r = run("python3", self.S, _tmpfile(self, text), "--json")
        return r, (json.loads(r.stdout) if r.returncode == 0 else None)

    def test_U1_4a_unreadable_log_is_an_error_not_a_clean_zero(self):          # OS-8
        r = run("python3", self.S, _tmpfile(self, "# Corrections log\n\nSome prose, no table at all.\n"), "--json")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("no table", (r.stdout + r.stderr).lower())

    def test_U1_4c_template_is_still_zero_rows_exit_0(self):                     # M1, unchanged
        r = run("python3", self.S, os.path.join(HERE, "..", "corrections-log.template.md"), "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(json.loads(r.stdout)["rows"], 0)

    def test_U1_5_blank_or_hyphen_date_rows_are_counted_unparsed(self):         # OS-4
        r, j = self.rate(OLD_HEAD + "|  | A | B | The owner | c |\n| - | A | B | The run | c |\n| 2026-11-12 | A | B | The run | c |\n")
        self.assertEqual((j["rows"], j["unparsed"]), (1, 2))

    def test_U1_6_stray_pipe_in_cell_4_or_5_is_unparsed_not_guessed(self):      # OS-5, CA-3
        r, j = self.rate(OLD_HEAD +
                         "| 2026-11-12 | A | B | The owner | saw it | c |\n"        # pipe in cell 4
                         "| 2026-11-12 | A | B | The owner saw it | c | d |\n")    # pipe in cell 5
        self.assertEqual((j["rows"], j["unparsed"]), (0, 2))

    def test_U1_6b_an_added_column_does_not_move_who_caught_it(self):            # OS-5
        head = "| Date | What was said | What the records showed | How it was caught | The check that prevents it | Note |\n|---|---|---|---|---|---|\n"
        r, j = self.rate(head + "| 2026-11-12 | A | B | The owner saw it | c | an owner note |\n"
                                "| 2026-11-12 | A | B | The run | c | an owner note |\n")
        self.assertEqual(j["weeks"]["2026-W46"]["owner_caught"], 1)

    def test_U1_6c_backticked_and_escaped_pipes_are_text(self):                  # M2
        r, j = self.rate(OLD_HEAD + "| 2026-11-12 | `a | b` | x \\| y | The owner saw it | c |\n")
        self.assertEqual((j["rows"], j["unparsed"], j["weeks"]["2026-W46"]["owner_caught"]), (1, 0, 1))

    def test_U1_7_cut_short_dated_row_is_unparsed_not_session_caught(self):      # CA-3
        r, j = self.rate(OLD_HEAD + "| 2026-11-12 | A | B |\n")
        self.assertEqual((j["rows"], j["unparsed"]), (0, 1))

    def test_U1_8_caught_by_column_splits_three_ways_old_rows_inferred(self):    # OS-7, decision D-U1a
        text = (OLD_HEAD + "| 2026-11-10 | A | B | The owner's screenshot | c |\n"
                           "| 2026-11-10 | A | B | Run at the owner's request | c |\n\n" +
                NEW_HEAD + "| 2026-11-11 | A | B | x | c | owner |\n"
                           "| 2026-11-11 | A | B | x | c | session |\n"
                           "| 2026-11-11 | A | B | x | c | outside auditor |\n"
                           "| 2026-11-11 | A | B | x | c | the owner, probably |\n")
        r, j = self.rate(text)
        self.assertEqual((j["rows"], j["unparsed"]), (5, 1))
        self.assertEqual(j["weeks"]["2026-W46"],
                         {"total": 5, "owner_caught": 3, "session_caught": 1, "auditor_caught": 1, "inferred": 2})


class Unit1StaleRules(unittest.TestCase):
    """Second gate-fix PR, Unit 1: OS-1, OS-2, OS-6, OS-8, CA-5, CB-4 (decision D-U1b: one paragraph = one rule)."""
    S = os.path.join(HERE, "stale_rules.py")

    def stale(self, body, today="2026-12-14"):
        d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, ".claude", "skills", "x"))
        open(os.path.join(d, ".claude", "skills", "x", "SKILL.md"), "w").write(body)
        r = run("python3", self.S, "--root", d, "--today", today, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        return r, json.loads(r.stdout)

    def test_U1_1_one_paragraph_is_one_rule(self):                               # OS-1, CB-4
        body = ("Authored 2026-08-03.\n- one UNMEASURED\n- two UNMEASURED\n- three UNMEASURED\n\n"
                "Second, 2026-08-03, UNMEASURED.\n")
        r, j = self.stale(body)
        self.assertEqual((len(j["stale"]), j["marker_lines"]), (2, 4))
        self.assertEqual(sorted(x["marker_lines"] for x in j["stale"]), [1, 3])

    def test_U1_1b_text_line_names_both_counts(self):                            # OS-1, CB-4
        d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, ".claude", "skills", "x"))
        open(os.path.join(d, ".claude", "skills", "x", "SKILL.md"), "w").write(
            "Authored 2026-08-03.\n- one UNMEASURED\n- two UNMEASURED\n")
        r = run("python3", self.S, "--root", d, "--today", "2026-12-14")
        self.assertRegex(r.stdout, r"STALE RULES: 1 rules? \(2 marker lines\) older than 60 days")

    def test_U1_2_date_far_above_in_the_paragraph(self):                          # OS-2
        body = "**Appended 2026-08-01** — a\nb\nc\nd\ne\nStatus: **UNMEASURED**.\n"
        r, j = self.stale(body)
        self.assertEqual([x["date"] for x in j["stale"]], ["2026-08-01"])
        self.assertEqual(j["undated"], 0)

    def test_U1_2b_date_on_the_line_below(self):                                  # OS-2
        body = "Nothing deleted. Status: **UNMEASURED** —\n`experiments/hypothesis-2026-08-11-x.md`.\n"
        r, j = self.stale(body)
        self.assertEqual([x["date"] for x in j["stale"]], ["2026-08-11"])

    def test_U1_3_the_paragraphs_first_date_wins(self):                           # OS-6
        body = "**Appended 2026-10-13** — INC-2026-10-13-01.\nStatus: **UNMEASURED** — `experiments/hypothesis-2026-08-11-x.md`.\n"
        r, j = self.stale(body)
        self.assertEqual([x["date"] for x in j["stale"]], ["2026-10-13"])

    def test_U1_4b_a_root_with_no_files_is_an_error(self):                        # OS-8
        r = run("python3", self.S, "--root", tempfile.mkdtemp(), "--today", "2026-12-14", "--json")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("no files", (r.stdout + r.stderr).lower())

    def test_U1_9_pins_from_the_mutation_run(self):                               # OS-3: S01, S05, S08, S11, S14 survived
        d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, ".claude", "skills", "x")); os.makedirs(os.path.join(d, "instructions"))
        with open(os.path.join(d, ".claude", "skills", "x", "SKILL.md"), "w") as f:
            f.write("Title.\n\nWritten 2026-10-15, a *candidate* idea.\n\nWritten 2026-08-01.\nStatus: UNMEASURED.\n")
        with open(os.path.join(d, "instructions", "block.md"), "w") as f:
            f.write("Written 2026-09-01. UNMEASURED.\n")
        r = run("python3", self.S, "--root", d, "--today", "2026-12-14", "--json")
        j = json.loads(r.stdout)
        # 2026-10-15 is exactly 60 days before 2026-12-14: not stale (S05); *candidate* is still a marker (S01)
        self.assertEqual(j["fresh"], 1)
        self.assertEqual([(x["file"], x["line"], x["date"]) for x in j["stale"]],      # oldest first (S08), line from 1 (S11)
                         [(os.path.join(".claude", "skills", "x", "SKILL.md"), 6, "2026-08-01"),
                          (os.path.join("instructions", "block.md"), 1, "2026-09-01")])    # instructions scanned (S14)

    def test_U1_10_the_description_says_what_is_counted(self):                    # CA-5
        doc = open(self.S, encoding="utf-8").read().split('"""')[1]
        self.assertIn("paragraph", doc)
        self.assertIn("first date", doc)
        self.assertIn("paragraph", open(os.path.join(HERE, "weekly_review.sh"), encoding="utf-8").read())


class WeeklyReview(unittest.TestCase):
    def test_a_missing_project_directory_is_named_not_blank(self):
        r = run("bash", os.path.join(HERE, "weekly_review.sh"), REPO, "/nonexistent/project", cwd=REPO)
        self.assertEqual(r.returncode, 0)
        self.assertIn("/nonexistent/project: project directory not found", r.stdout)
        self.assertNotIn("No such file", r.stdout + r.stderr)

    def test_prints_three_sections_and_changes_nothing(self):
        before = run("git", "status", "--porcelain", cwd=REPO).stdout
        r = run("bash", os.path.join(HERE, "weekly_review.sh"), REPO, cwd=REPO)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for head in ("== 1. Corrections", "== 2. Hook registry", "== 3. Stale rules"):
            self.assertIn(head, r.stdout)
        self.assertEqual(before, run("git", "status", "--porcelain", cwd=REPO).stdout)


if __name__ == "__main__":
    unittest.main(verbosity=1)
