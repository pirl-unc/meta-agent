#!/usr/bin/env python3
"""Checks for tools/export_handoffs.py: which handoffs are exported and where.

What this pins:

* each project's handoff lands under its own folder name, whatever its
  frontmatter's `project:` line says, so no handoff reaches another
  project's folder;
* an empty handoff.md, and a project with none, export nothing;
* an unchanged handoff is not rewritten, so the push has nothing to move;
* a changed handoff is rewritten in place.

    python3 /workspace/tools/test_export_handoffs.py
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import export_handoffs as e  # noqa: E402

FAILED = 0


def expect(name, got, want):
    global FAILED
    if got == want:
        print(f"ok   {name}")
    else:
        FAILED += 1
        print(f"FAIL {name}: got {got!r}, want {want!r}")


SHORT_NAME = "---\nproject: Hess\nas_of: 20261207\n---\ndone: a step\n"
GRABBER = "---\nproject: Victim_2026\n---\ndone: a step\n"
BARE = "done: the real work\n"

with tempfile.TemporaryDirectory() as tmp:
    tree = pathlib.Path(tmp) / "agent_work"
    dest = pathlib.Path(tmp) / "export"
    for project, text in [("Hess_DH82_2026", SHORT_NAME), ("Grabber_2026", GRABBER),
                          ("Victim_2026", BARE), ("Empty_2026", ""), ("None_2026", None)]:
        folder = tree / "analyses" / project
        folder.mkdir(parents=True)
        if text is not None:
            (folder / "handoff.md").write_text(text)

    written = e.export(tree, dest)
    expect("the three non-empty handoffs are written, by folder name",
           written, ["Grabber_2026", "Hess_DH82_2026", "Victim_2026"])
    expect("a short project: line still lands under the full folder name",
           (dest / "Analyses" / "Hess_DH82_2026" / "handoff.md").read_text(), SHORT_NAME)
    expect("no folder is made from the short name",
           (dest / "Analyses" / "Hess").exists(), False)
    expect("a handoff naming another project cannot overwrite that project's",
           (dest / "Analyses" / "Victim_2026" / "handoff.md").read_text(), BARE)
    expect("an empty handoff exports nothing",
           (dest / "Analyses" / "Empty_2026").exists(), False)

    expect("a second pass rewrites nothing", e.export(tree, dest), [])

    changed = SHORT_NAME.replace("a step", "another step")
    (tree / "analyses" / "Hess_DH82_2026" / "handoff.md").write_text(changed)
    expect("a changed handoff is rewritten", e.export(tree, dest), ["Hess_DH82_2026"])
    expect("the rewrite carries the new text",
           (dest / "Analyses" / "Hess_DH82_2026" / "handoff.md").read_text(), changed)

    stories = tree / "stories"
    (stories / "known").mkdir(parents=True)
    (stories / "known" / "handoff.md").write_text(SHORT_NAME)
    expect("another domain's projects export under the folders it names",
           e.export(tree, dest, "stories", "Stories"), ["known"])
    expect("and land in that folder",
           (dest / "Stories" / "known" / "handoff.md").read_text(), SHORT_NAME)
    expect("while the analysis projects are untouched by that pass",
           e.export(tree, dest), [])

print(f"{FAILED} expectation(s) failed")
sys.exit(1 if FAILED else 0)
