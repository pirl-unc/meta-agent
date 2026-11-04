#!/usr/bin/env python3
"""Self-test for questions_check.py.

What it pins is the shape of each state, and the one failure the states exist to
prevent: an entry that records no state, so that nothing distinguishes a question
the user is thinking about from one they have declined to decide (D-147).

    python3 /workspace/tools/test_questions_check.py
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import questions_check as qc

FAILED = []


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


OPEN = """## Q07. Which release pairs with the genome

* **State:** Open
* **Blocks:** nothing
* We can settle this by reading the two annotation files.
"""

ASKED = """## Q01. The VetOmics VCF itself has not been delivered

* **State:** Asked
* **Blocks:** the size and breakpoints of the 123 symbolic records
* **Asked of:** Paul Hess, 2026-10-02, for the VCF with its header and INFO intact
* **When it arrives:** inventory it with its checksum before anything reads it
"""

PUNTED = """## Q04. Whether the WES FASTQ files are obtained

* **State:** Punted
* **Blocks:** nothing today
* The user had no view as of 2026-10-06.
* **Meanwhile:** the analysis proceeds on the VetOmics VCF as delivered.
* **Comes back when:** the FASTQs arrive, or read-level work is needed for the nine
  reference-disagreement records.
"""


def main():
    expect(qc.problems(OPEN, "q.md") == [], f"an Open entry passes: {qc.problems(OPEN, 'q.md')}")
    expect(qc.problems(ASKED, "q.md") == [], f"an Asked entry passes: {qc.problems(ASKED, 'q.md')}")
    expect(qc.problems(PUNTED, "q.md") == [], f"a Punted entry passes: {qc.problems(PUNTED, 'q.md')}")

    # The failure the states exist to prevent.
    stateless = PUNTED.replace("* **State:** Punted\n", "")
    expect(any("no state" in x for x in qc.problems(stateless, "q.md")),
           "an entry with no state is refused")

    expect(any("not one of" in x for x in
               qc.problems(PUNTED.replace("Punted", "Undecided", 1), "q.md")),
           "a state outside the four is refused")

    expect(any("blocks" in x for x in
               qc.problems(OPEN.replace("* **Blocks:** nothing\n", ""), "q.md")),
           "an entry with no blocks line is refused")

    # Each state's own fields.
    expect(any("meanwhile" in x.lower() for x in
               qc.problems(PUNTED.replace("* **Meanwhile:** the analysis proceeds on the "
                                          "VetOmics VCF as delivered.\n", ""), "q.md")),
           "a Punted entry with no meanwhile is refused")
    expect(any("bring it back" in x for x in
               qc.problems(PUNTED.replace("* **Comes back when:** the FASTQs arrive, or "
                                          "read-level work is needed for the nine\n"
                                          "  reference-disagreement records.\n", ""), "q.md")),
           "a Punted entry that never comes back is refused")
    expect(any("nobody is named" in x for x in
               qc.problems(ASKED.replace("* **Asked of:** Paul Hess, 2026-10-02, for the VCF "
                                         "with its header and INFO intact\n", ""), "q.md")),
           "an Asked entry naming nobody is refused")

    expect(any("one item is in one" in x or "an item is in one" in x for x in
               qc.problems(PUNTED + "\n* **State:** Open\n", "q.md")),
           "two states in one entry is refused")

    # A file with no entries is a project with no open questions, not a fault.
    expect(qc.problems("# Open questions\n\nNone.\n", "q.md") == [],
           "a file with no entries passes")

    # Projects group their questions differently, and both layouts are well formed.
    grouped = "## Biology\n\n### Q1. A question\n\n" + OPEN.split("\n", 1)[1] + \
              "\n### Q2. Another\n\n" + ASKED.split("\n", 1)[1]
    expect(qc.problems(grouped, "q.md") == [],
           f"questions grouped under a category heading pass: {qc.problems(grouped, 'q.md')}")
    expect(any("Q2" in x for x in qc.problems(
               grouped.replace("* **State:** Asked\n", "", 1), "q.md")),
           "a grouped question missing its state is named by its own heading")
    expect(qc.problems("## Analysis\n\nNone open. Q21 was resolved on 2026-10-05.\n",
                       "q.md") == [],
           "a heading that declares it holds no question passes")
    expect(any("no state" in x for x in
               qc.problems("## Analysis\n\nSomething is unresolved here.\n", "q.md")),
           "a heading with prose but no state and no declaration is refused")

    # ON_HOLD.md is retired.
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        ws = root / "workspace" / "docs"
        ws.mkdir(parents=True)
        (ws / "QUESTIONS.md").write_text(OPEN)
        faults, did = qc.check_project("P", str(root))
        expect(did and faults == [], f"a mounted project with one Open entry passes: {faults}")
        (ws / "ON_HOLD.md").write_text("# On hold\n")
        faults, _ = qc.check_project("P", str(root))
        expect(any("retired" in x for x in faults), "a surviving ON_HOLD.md is refused")

    faults, did = qc.check_project("P", "/nonexistent")
    expect(not did and faults == [], "a project not mounted here is skipped, not failed")

    print(f"\n{len(FAILED)} failure(s)" if FAILED else "\nall checks passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
