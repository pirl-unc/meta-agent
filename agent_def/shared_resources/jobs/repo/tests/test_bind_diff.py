#!/usr/bin/env python3
"""Checks for the report that says which agents' writable binds a release changed.

The release's own diff is not read; this report is what replaces reading it, so it has
to be right about the one thing it claims. An agent that comes out able to write
somewhere new is named as a widening, an agent that only loses write access is named as
a narrowing, a release that moves no writable bind says so in a word, and an agent whose
plan cannot be computed is never counted as a change.

    python3 tests/test_bind_diff.py
"""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tests"))
sys.path.insert(0, str(HERE / "tools"))
import test_jobs  # noqa: E402  (its fixture: a job system as it sits on the host)
import bind_diff  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        failed += 1


def snap(agents, unplannable=(), version="vtest"):
    return {"version": version, "agents": agents, "unplannable": list(unplannable)}


def main():
    # -- the comparison itself, on records rather than trees --------------------------
    a = snap({"one": {"/workspace": "/s/one"}, "two": {"/workspace": "/s/two"}})
    expect(bind_diff.compare(a, a)[0] == "SAME",
           "two identical records move no writable bind, and the headline says so in a word")
    expect(bind_diff.widened(a, a) == [],
           "and nothing is reported as gaining access")

    wider = snap({"one": {"/workspace": "/s/one", "/references": "/refs"},
                  "two": {"/workspace": "/s/two"}})
    head, lines = bind_diff.compare(a, wider)
    expect(head == "WIDENED 1", "an agent that gains a writable bind is a widening, counted")
    expect(any("+ writable /references" in l for l in lines),
           "and the destination it gains is named with the source behind it")
    expect(bind_diff.widened(a, wider) == ["one"],
           "and the agent is named for the alert, alone")

    head, lines = bind_diff.compare(wider, a)
    expect(head == "NARROWED 1", "the same change the other way round is a narrowing")
    expect(any("- writable /references" in l for l in lines), "with the bind it loses named")
    expect(bind_diff.widened(wider, a) == [], "and no alert, because nobody gained anything")

    moved = snap({"one": {"/workspace": "/s/elsewhere"}, "two": {"/workspace": "/s/two"}})
    head, lines = bind_diff.compare(a, moved)
    expect(head == "NARROWED 1" and any("becomes" in l for l in lines),
           "a writable destination whose source moved is reported, not passed over")

    gone = snap({"one": {"/workspace": "/s/one"}})
    head, _ = bind_diff.compare(a, gone)
    expect(head == "NARROWED 1", "an agent that is no longer there is a narrowing")
    head, _ = bind_diff.compare(gone, a)
    expect(head == "WIDENED 1" and bind_diff.widened(gone, a) == ["two"],
           "and an agent that appears is a widening, named")

    blind = snap({"one": {"/workspace": "/s/one"}}, ["two: its project is not mounted here"])
    head, lines = bind_diff.compare(a, blind)
    expect("could not be planned" in "\n".join(lines),
           "an agent whose plan could not be computed is listed as that")
    expect(bind_diff.widened(a, blind) == [],
           "and is not counted as having gained anything")

    # -- a snapshot taken from a real tree, by the tool as a command ------------------
    with tempfile.TemporaryDirectory() as td:
        jobs, code, _proj = test_jobs.layout(Path(td))
        out = Path(td) / "snap.yaml"
        r = subprocess.run([sys.executable, str(code / "tools" / "bind_diff.py"),
                            "--snapshot", str(out), "--jobs", str(jobs)],
                           capture_output=True, text=True)
        doc = yaml.safe_load(out.read_text()) if out.exists() else {}
        expect(r.returncode == 0 and doc.get("version") == code.name,
               "a snapshot records the version of the tree that took it")
        expect(doc.get("agents") or doc.get("unplannable"),
               "and either the agents it planned or the reason it could not")
        every_rw = all(d.startswith("/") for a in (doc.get("agents") or {}).values() for d in a)
        expect(every_rw, "every destination it records is a path inside the container")

        # The same tree with one read-only bind turned read-write: the comparison of the
        # two snapshots is what a release would report.
        other = Path(td) / "vnext"
        shutil.copytree(code, other)
        roles = yaml.safe_load((other / "agents.yaml").read_text())
        for role in roles["roles"].values():
            for b in role.get("binds") or []:
                if b.get("mode") == "ro":
                    b["mode"] = "rw"
                    break
        (other / "agents.yaml").write_text(yaml.safe_dump(roles, sort_keys=False))
        out2 = Path(td) / "snap2.yaml"
        subprocess.run([sys.executable, str(other / "tools" / "bind_diff.py"),
                        "--snapshot", str(out2), "--jobs", str(jobs)], capture_output=True)
        r = subprocess.run([sys.executable, str(code / "tools" / "bind_diff.py"),
                            "--old", str(out), "--new", str(out2)],
                           capture_output=True, text=True)
        expect(r.stdout.splitlines()[0].startswith("WIDENED"),
               "a release that turns a read-only bind read-write is reported as a widening")

    print(f"\n{failed} expectation(s) failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
