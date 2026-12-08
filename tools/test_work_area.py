#!/usr/bin/env python3
"""Checks for work_area.py: '{root}' is filled from system/config.yaml."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import work_area  # noqa: E402

FAILED = 0


def expect(name, got, want):
    global FAILED
    ok = got == want
    FAILED += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f": got {got!r}, wanted {want!r}"))


with tempfile.TemporaryDirectory() as tmp:
    tree = Path(tmp) / "agent_work"
    (tree / "system").mkdir(parents=True)
    (tree / "system" / "config.yaml").write_text(f"root: {tree}/\n")
    os.environ.pop("AGENT_WORK_TREE", None)
    os.environ["AGENT_TREE"] = str(tree)
    listing = Path(tmp) / "projects.yaml"
    listing.write_text("# a comment may name {root}\nprojects:\n"
                       "  - name: P1\n    mount: '{root}/analyses/P1'\n"
                       "    host: '{root}/../archive/P1'\n  - name: P2\n    mount: /abs/P2\n")
    doc = work_area.read_yaml(listing)
    expect("root is read from config.yaml, without a trailing slash", work_area.root(), str(tree))
    expect("a path inside the work area is filled", doc["projects"][0]["mount"], f"{tree}/analyses/P1")
    expect("a path beside the work area is filled and normalized",
           doc["projects"][0]["host"], f"{tmp}/archive/P1")
    expect("an absolute path is kept", doc["projects"][1]["mount"], "/abs/P2")
    (tree / "system" / "config.yaml").write_text("root: /moved\n")
    expect("moving root moves the path",
           work_area.read_yaml(listing)["projects"][0]["mount"], "/moved/analyses/P1")
    os.environ.pop("AGENT_TREE")
    os.environ["AGENT_WORK_TREE"] = str(tree)
    expect("a container finds config.yaml through AGENT_WORK_TREE", work_area.root(), "/moved")

print(f"{FAILED} expectation(s) failed")
sys.exit(1 if FAILED else 0)
