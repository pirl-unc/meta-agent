#!/usr/bin/env python3
"""Checks for tools/day.py: the parts that read a record and could read it wrong."""
import datetime as dt
import io
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import day  # noqa: E402

FAILED = 0


def expect(name, got, want):
    global FAILED
    if got == want:
        print(f"ok   {name}")
    else:
        FAILED += 1
        print(f"FAIL {name}\n       got  {got!r}\n       want {want!r}")


def test_host_commit_is_recognised():
    """The host's own message is counted apart from an authored one."""
    for subject in ("dotti-pm: 1 file(s) under project_manager",
                    "brudno-transform: 12 file(s) under transformation_fidelity"):
        expect(f"host message: {subject[:22]}",
               bool(day.HOST_COMMIT.match(subject)), True)
    for subject in ("The contract and the R package lose their repo/ level",
                    "A job's time limit is never tuned down",
                    "Report how close each deck column is to the 10 pt floor"):
        expect(f"authored message: {subject[:22]}",
               bool(day.HOST_COMMIT.match(subject)), False)


def test_release_line_gives_the_version_and_the_resource():
    """A release line names what was cut, not the words around it."""
    log = ("2026-11-05T18:53:28+0000 release:   released v0.2.98; "
           "versions/current -> v0.2.98\n"
           "2026-11-05T18:55:30+0000 binds:     something unrelated\n")
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "broker.log"
        p.write_text(log, encoding="utf-8")
        day.BROKER = p
        sessions, releases = day.broker_lines("2026-11-05", "2026-11-05")
    expect("one release found", len(releases), 1)
    expect("the version", releases[0][1], "v0.2.98")
    expect("the resource", releases[0][2], "release")
    expect("no session from a release line", sessions, [])


def test_a_session_line_gives_its_state_and_elapsed():
    log = ("2026-11-05T19:55:17+0000 resources/20261105_195436_session: "
           "COMPLETED exit 0 in 00:19:32, maxrss 1K, cpu 1\n"
           "2026-11-05T21:14:00+0000 brudno-pm/20261105_211321_session: "
           "FAILED exit 1 in 00:00:03, maxrss 1K, cpu 1\n")
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "broker.log"
        p.write_text(log, encoding="utf-8")
        day.BROKER = p
        sessions, _ = day.broker_lines("2026-11-05", "2026-11-05")
    expect("two sessions", len(sessions), 2)
    expect("the completed one", sessions[0][1:], ("resources", "COMPLETED", "00:19:32"))
    expect("the failed one", sessions[1][1:], ("brudno-pm", "FAILED", "00:00:03"))


def test_the_log_is_read_in_eastern():
    """A job at 1 am UTC belongs to the previous Eastern day, not that one."""
    log = ("2026-11-06T01:30:00+0000 resources/20261106_013000_session: "
           "COMPLETED exit 0 in 00:01:00, maxrss 1K, cpu 1\n")
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "broker.log"
        p.write_text(log, encoding="utf-8")
        day.BROKER = p
        same, _ = day.broker_lines("2026-11-05", "2026-11-05")
        next_day, _ = day.broker_lines("2026-11-06", "2026-11-06")
    expect("counted on the Eastern day it happened", len(same), 1)
    expect("not counted on the UTC day", len(next_day), 0)


def test_a_decision_is_found_by_its_date():
    text = """- id: MQ116
  question: Is a job's time limit tuned down from what its runs used?
  state: decided
  decision: >-
    No.
  date: '2026-11-05'

- id: MQ99
  question: Something older
  state: decided
  date: '2026-10-01'
"""
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "QUESTIONS.yaml"
        p.write_text(text, encoding="utf-8")
        day.QUESTIONS = p
        got = day.decisions("2026-11-05", "2026-11-05")
    expect("one decision in the span", len(got), 1)
    expect("its id", got[0][1], "MQ116")
    expect("its question", got[0][2].startswith("Is a job's time limit"), True)


def test_a_span_covers_both_ends():
    text = ("- id: A\n  question: one\n  date: '2026-11-03'\n\n"
            "- id: B\n  question: two\n  date: '2026-11-05'\n")
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "QUESTIONS.yaml"
        p.write_text(text, encoding="utf-8")
        day.QUESTIONS = p
        got = day.decisions("2026-11-03", "2026-11-05")
    expect("both ends of the span", sorted(r[1] for r in got), ["A", "B"])


def test_report_runs_with_nothing_to_report():
    """A quiet day prints every heading and says none, rather than failing."""
    with tempfile.TemporaryDirectory() as tmp:
        empty = pathlib.Path(tmp) / "broker.log"
        empty.write_text("", encoding="utf-8")
        day.BROKER = empty
        q = pathlib.Path(tmp) / "QUESTIONS.yaml"
        q.write_text("", encoding="utf-8")
        day.QUESTIONS = q
        day.ROOT = pathlib.Path(tmp)
        buf = io.StringIO()
        day.report("1999-01-01", "1999-01-01", out=buf)
    text = buf.getvalue()
    for heading in ("Decisions recorded", "Versions cut", "Unattended sessions",
                    "Commits", "Inbox items closed"):
        expect(f"heading present: {heading}", heading in text, True)
    expect("says none", text.count("none") >= 4, True)


if __name__ == "__main__":
    for fn in list(globals().values()):
        if callable(fn) and getattr(fn, "__name__", "").startswith("test_"):
            fn()
    print(f"\n{FAILED} expectation(s) failed")
    sys.exit(1 if FAILED else 0)


def test_a_commit_is_attributed_by_the_folder_it_touched():
    """In a project the folder is the agent; a definition repository is this agent's."""
    expect("an agent's folder",
           day.whose({"project_manager/output/SCHEDULE.yaml"}, "Dotti_B7H3CART_2026"),
           ("project_manager",))
    expect("two agents in one commit",
           day.whose({"analysis/output/scripts/a.R", "presenter/output/d.json"},
                     "Hess_DH82_Neoantigen_2026"),
           ("analysis", "presenter"))
    expect("the project's own configuration",
           day.whose({"meta_data/contract.lock.yaml", "PROJECT_RULES.md"},
                     "Brudno_InVivoCART_2026"),
           ("a project's own configuration",))
    for repo in ("meta", "analysis_agent_def"):
        expect(f"a definition repository is this agent's: {repo}",
               day.whose({"agent_def/loki/rules/AGENT_TYPE_RULES.md"}, repo), ("meta",))
