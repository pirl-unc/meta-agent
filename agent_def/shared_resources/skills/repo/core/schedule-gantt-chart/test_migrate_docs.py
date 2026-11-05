#!/usr/bin/env python3
"""Self-test for migrate_docs.py.

What it pins is the way this tool can destroy the document it is converting.
`--write` opened the target, which empties it, and only then wrote; a crash
between the two left no document at all, and one did: a loop variable had
rebound the text to be written, so a live `QUESTIONS.yaml` was emptied and the
process died before anything replaced it (2026-10-16). Every check in the tool
had passed first, which is the point: the proof covered the reading and said
nothing about the writing.

So: the write path is exercised, not only the checks; a conversion that refuses
must leave the existing file exactly as it was; and the Markdown view is never
rendered from a YAML that carries no entries.

    python3 /skills/core/schedule-gantt-chart/test_migrate_docs.py
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import migrate_docs as md
import yaml

FAILED = []


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


QUESTIONS = """# Questions

Open questions for the project.

## Q1. Does the converter write what it proved
* **State: Asked.** Put to the user on 2026-10-16.
* **Asked of:** the user.
* **Blocks:** the conversion.
  * A nested bullet, which is carried whole and not summarised.

## Q2. Is a document ever left empty
* **State: Open.** Open until the write path is exercised by a test.
"""

DECISIONS = """# Decisions

## 2026-10-16. The new text is written beside the document and moved into place
**Question.** Could a failure between emptying a file and filling it leave no
document at all?

**Decision.** It could, and it did. The replacement is atomic now.
"""

# No `State` bullet, so the parser falls back to `Open` while the entry says
# nothing of the kind. That is the disagreement the field check exists to catch.
UNSTATED = """
## Q3. A question whose state no line of it states
* **Asked of:** the user.
"""


# The second shape of each document, which this tool refused to read until
# 2026-10-17: questions grouped under topic headings and written one level
# deeper, and a decision heading whose date is followed by a dash. Both are the
# Brudno project's, found by its manager.
GROUPED = """# Questions

Open questions for the project.

## Transduction

### Q8. Are the detected B cells transduced, or contaminated
* **State: Asked.** Put to the Brudno lab on 2026-09-11.
* **Asked of:** the Brudno lab.

### Q9. Which control the comparison uses
* **State: Open.**

## Depth

### Q10. Whether the shallow library is deep enough to keep
* **State: Open.**
"""

DASHED = """# Decisions

## 2026-09-08 \u2014 Start from the all-cells object using raw RNA counts
**Question.** Which object does the analysis start from?

**Decision.** The all-cells object, with raw RNA counts.
"""


def workspace(tmp, questions=QUESTIONS, decisions=DECISIONS):
    docs = pathlib.Path(tmp) / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "QUESTIONS.md").write_text(questions, encoding="utf-8")
    (docs / "DECISIONS.md").write_text(decisions, encoding="utf-8")
    return str(tmp), docs


def main():
    with tempfile.TemporaryDirectory() as tmp:
        ws, docs = workspace(tmp)
        rc = md.convert(ws, "QUESTIONS", md.questions, md.Q_HEAD, True)
        rc |= md.convert(ws, "DECISIONS", md.decisions, md.D_HEAD, True)
        expect(rc == 0, "--write converts both documents and reports no fault")

        for name, key in (("QUESTIONS", "questions"), ("DECISIONS", "decisions")):
            out = docs / f"{name}.yaml"
            text = out.read_text(encoding="utf-8") if out.exists() else ""
            expect(bool(text.strip()), f"{name}.yaml is written and is not empty")
            rows = (yaml.safe_load(text) or {}).get(key) if text.strip() else None
            expect(bool(rows), f"{name}.yaml parses and carries its entries")
        rows = yaml.safe_load((docs / "QUESTIONS.yaml").read_text())["questions"]
        expect([r["id"] for r in rows] == ["Q1", "Q2"],
               "every question in the source reaches the YAML, in order")
        expect(rows[0]["state"] == "Asked",
               "a state the entry states is the state the YAML carries")
        expect("nested bullet" in rows[0].get("note", ""),
               "the body of an entry is kept whole in its note")
        expect(not list(docs.glob("*.writing")),
               "no temporary file is left behind")

        md.rerender(ws, "QUESTIONS", md.Q_HEAD)
        expect((docs / "QUESTIONS.md").read_text(encoding="utf-8").strip()
               == QUESTIONS.strip(),
               "the Markdown view renders back from the YAML unchanged")

    # Questions grouped under topic headings, and a decision title that
    # follows a dash. Both documents come back out of the YAML in the shape
    # they went in, which is what `GAN-S11` asks for: grouping is kept, not
    # flattened.
    with tempfile.TemporaryDirectory() as tmp:
        ws, docs = workspace(tmp, questions=GROUPED, decisions=DASHED)
        rc = md.convert(ws, "QUESTIONS", md.questions, md.Q_HEAD, True)
        rc |= md.convert(ws, "DECISIONS", md.decisions, md.D_HEAD, True)
        expect(rc == 0, "a grouped document and a dashed date both convert")
        qrows = yaml.safe_load(
            (docs / "QUESTIONS.yaml").read_text())["questions"]
        expect([r["id"] for r in qrows] == ["Q8", "Q9", "Q10"],
               f"every question under a topic heading is read: "
               f"{[r['id'] for r in qrows]}")
        expect([r.get("topic") for r in qrows]
               == ["Transduction", "Transduction", "Depth"],
               "and each one carries the topic it was written under")
        expect(qrows[0]["state"] == "Asked",
               "its state is read as it is for an ungrouped question")
        drows = yaml.safe_load(
            (docs / "DECISIONS.yaml").read_text())["decisions"]
        expect(not drows[0]["title"].startswith("\u2014")
               and drows[0]["title"].startswith("Start from"),
               f"a dash after the date is a separator, not the first word of "
               f"the title: {drows[0]['title']!r}")
        md.rerender(ws, "QUESTIONS", md.Q_HEAD)
        md.rerender(ws, "DECISIONS", md.D_HEAD)
        expect((docs / "QUESTIONS.md").read_text(encoding="utf-8").strip()
               == GROUPED.strip(),
               "the grouped document renders back unchanged, headings and all")
        expect((docs / "DECISIONS.md").read_text(encoding="utf-8").strip()
               == DASHED.strip(),
               "and the dashed heading renders back with its dash")

    with tempfile.TemporaryDirectory() as tmp:
        ws, docs = workspace(tmp, questions=QUESTIONS + UNSTATED)
        kept = "questions:\n- id: Q1\n  question: the live file, which must survive\n"
        (docs / "QUESTIONS.yaml").write_text(kept, encoding="utf-8")
        rc = md.convert(ws, "QUESTIONS", md.questions, md.Q_HEAD, True)
        expect(rc != 0, "a state no line of the entry states is refused")
        expect((docs / "QUESTIONS.yaml").read_text(encoding="utf-8") == kept,
               "a refused conversion leaves the existing YAML exactly as it was")
        expect(not list(docs.glob("*.writing")),
               "a refused conversion leaves no temporary file")

    with tempfile.TemporaryDirectory() as tmp:
        ws, docs = workspace(tmp)
        (docs / "QUESTIONS.yaml").write_text("", encoding="utf-8")
        rc = md.rerender(ws, "QUESTIONS", md.Q_HEAD)
        expect(rc != 0, "rendering from an empty YAML is refused, not attempted")
        expect((docs / "QUESTIONS.md").read_text(encoding="utf-8") == QUESTIONS,
               "a refused render leaves the Markdown as it was")

    with tempfile.TemporaryDirectory() as tmp:
        missing = str(pathlib.Path(tmp) / "not_mounted")
        rc = md.main([missing, "--render"])
        expect(rc != 0, "a workspace path with no docs/ directory is refused, not reported as done")
        rc = md.main([missing])
        expect(rc != 0, "and refused the same way without --render")

    # A field that lives only in the YAML survives the next conversion. The Brudno
    # project lost the `short` of all 86 decisions this way on 2026-10-20 and its agent
    # carried every one back by hand; the round-trip checks cannot see it, because they
    # compare the YAML with the Markdown and the Markdown has no place for the field.
    with tempfile.TemporaryDirectory() as tmp:
        ws, docs = workspace(tmp)
        md.convert(ws, "DECISIONS", md.decisions, md.D_HEAD, True)
        rows = yaml.safe_load((docs / "DECISIONS.yaml").read_text())["decisions"]
        rows[0]["short"] = "the atomic write"
        rows[0]["id"] = "D-204"
        (docs / "DECISIONS.yaml").write_text(
            yaml.safe_dump({"decisions": rows}, sort_keys=False, allow_unicode=True),
            encoding="utf-8")
        rc = md.convert(ws, "DECISIONS", md.decisions, md.D_HEAD, True)
        expect(rc == 0, "a second conversion of the same document still passes")
        again = yaml.safe_load((docs / "DECISIONS.yaml").read_text())["decisions"]
        expect(again[0].get("short") == "the atomic write" and again[0].get("id") == "D-204",
               "a field only the YAML holds is carried through the conversion, by date and title")
        stated = [k for k in ("question", "decision", "title", "date") if k in rows[0]]
        expect(all(str(again[0].get(k, "")).strip() == str(rows[0][k]).strip() for k in stated),
               "and the fields the document does state are the document's")
        rows[0]["title"] = "A title the Markdown does not have"
        (docs / "DECISIONS.yaml").write_text(
            yaml.safe_dump({"decisions": rows}, sort_keys=False, allow_unicode=True),
            encoding="utf-8")
        md.convert(ws, "DECISIONS", md.decisions, md.D_HEAD, True)
        third = yaml.safe_load((docs / "DECISIONS.yaml").read_text())["decisions"]
        expect("short" not in third[0],
               "an entry that matches nothing in the YAML is written as the document has it, "
               "with no field carried from an entry that is not it")

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
