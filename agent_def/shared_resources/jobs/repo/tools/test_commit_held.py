#!/usr/bin/env python3
"""The host's commit of an agent's folder leaves out what a session has checked out.

    python3 tools/test_commit_held.py   (ends with '0 expectation(s) failed')
"""
import os
import subprocess
import time
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import commit_audits  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def git(root, *a):
    return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)


class Reg:
    # The folder the check-out tool lives in, which is how the host finds it.
    # The job system's own tests run inside the Meta-Agent's container, where its
    # folder is /workspace; the host reads this from site.yaml.
    paths = {"meta_agent": "/workspace"}

    def local(self, path):
        return Path(path)


project = Path(tempfile.mkdtemp(prefix="held_", dir=os.environ.get("CHECKOUT_TEST_DIR")))
own = project / "analysis"
(own / "comms" / "checkouts").mkdir(parents=True)
(own / "scripts").mkdir()
for f in ("finished.R", "scripts/mid_edit.R", "scripts/other.R"):
    (own / f).write_text("0\n")
(project / ".gitignore").write_text("analysis/comms/\n")
git(project, "init", "-q")
git(project, "config", "user.email", "t@t")
git(project, "config", "user.name", "t")
git(project, "add", ".")
git(project, "commit", "-qm", "base")

for f in ("finished.R", "scripts/mid_edit.R", "scripts/other.R"):
    (own / f).write_text("1\n")
(own / "comms" / "checkouts" / "Bill.yaml").write_text(yaml.safe_dump(
    {"job_id": "1", "holds": [{"path": "scripts/mid_edit.R", "why": "editing",
                               "at": time.time()}]}))

subtree = commit_audits.OWN_FOLDER + "analysis"
expect(commit_audits.held_paths(project, "analysis") == ["analysis/scripts/mid_edit.R"],
       "a held path is read as a path in the project")
made = commit_audits.commit_row(Reg(), [("analysis", project, subtree)], "analysis", project, subtree)
files = git(project, "show", "--name-only", "--format=", "HEAD").stdout.split()
expect(made, "the folder is committed while a path in it is held")
expect(sorted(files) == ["analysis/finished.R", "analysis/scripts/other.R"],
       f"with the held file left out: {files}")
expect("mid_edit.R" in git(project, "status", "--porcelain").stdout, "and that file still shows as changed")

(own / "comms" / "checkouts" / "Bill.yaml").write_text("{}\n")
made = commit_audits.commit_row(Reg(), [("analysis", project, subtree)], "analysis", project, subtree)
files = git(project, "show", "--name-only", "--format=", "HEAD").stdout.split()
expect(made and files == ["analysis/scripts/mid_edit.R"], "a later pass commits it once it is released")
expect(commit_audits.held_paths(project / "nothing", "here") == [], "a folder with no check-outs holds nothing")

# A hold left by a session that has gone must not keep a file out of the commit for ever:
# the host prunes before it reads the holds, and the tool's own rule decides (the user,
# 2026-11-05).
(own / "comms" / "checkouts" / "Dead.yaml").write_text(yaml.safe_dump(
    {"holds": [{"path": "scripts/other.R", "why": "a session that has ended", "at": 1.0}],
     "recent": {}, "job_id": "999999"}))
snap = project / "queue.yaml"
# `taken_at` is written as text: YAML would otherwise read the stamp back as a date, and
# the tool reads a string.
snap.write_text('taken_at: "%s"\njobs:\n  - id: "100"\n    name: a job still running\n'
                % time.strftime("%Y-%m-%dT%H:%M:%S%z"))
commit_audits.prune_holds(own, Reg(), log=lambda s: None, queue_file=snap)
dead = own / "comms" / "checkouts" / "Dead.yaml"
left = (yaml.safe_load(dead.read_text()) or {}) if dead.exists() else {}
expect(not left.get("holds"),
       "the host drops the hold of a session whose job is not in the queue")
expect("analysis/scripts/other.R" not in commit_audits.held_paths(project, "analysis"),
       "so the file it held is no longer excluded from the host's commit")

print(f"\n{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
