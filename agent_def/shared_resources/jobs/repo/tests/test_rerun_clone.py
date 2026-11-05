#!/usr/bin/env python3
"""What the broker does with the folder a rerun clone goes in.

A Brudno reproducibility session died at 22:10 UTC on 2026-10-28, four seconds after it
started and before the agent ran, with one line on stderr: "destination path ... already
exists and is not an empty directory", exit 128. The folder held something that was not a
clone, left by an earlier run, and `git clone` will not write into it. Its inbox item went
unread and no subject was audited.

So the shell the broker generates is run here, against a real repository and three states
of that folder, and what it must do is:

* clone into a folder that does not exist;
* bring a folder that is already a clone to production's head, moving nothing;
* move a folder that exists and is not a clone aside, keeping what is in it, and clone.

Nothing is removed in any case: what is in such a folder is unknown to the broker, and the
user clears the leftovers.

    python3 tests/test_rerun_clone.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import broker  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def q(s):
    return "'" + str(s).replace("'", "'\\''") + "'"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def project(at):
    """A project repository with one commit."""
    at.mkdir(parents=True)
    (at / "kept.txt").write_text("one\n")
    git(at, "init", "-q")
    git(at, "config", "user.email", "t@example.invalid")
    git(at, "config", "user.name", "t")
    git(at, "add", "-A")
    git(at, "commit", "-qm", "first")
    return at


def run_update(proj, rerun):
    """The broker's own rerun shell, for a session that may reset the clone."""
    script = broker.RERUN_UPDATE.format(git=q(str(rerun) + "/.git"), project=q(proj),
                                        rerun=q(rerun))
    return subprocess.run(["bash", "-c", script], capture_output=True, text=True)


def main():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        proj = project(tmp / "proj")
        head = git(proj, "rev-parse", "HEAD").stdout.strip()

        rerun = tmp / "reruns" / "P"
        rerun.parent.mkdir(parents=True)
        r = run_update(proj, rerun)
        expect(r.returncode == 0 and (rerun / ".git").is_dir(),
               "a folder that does not exist is cloned")
        expect(git(rerun, "rev-parse", "HEAD").stdout.strip() == head,
               "and the clone is at production's head")

        (proj / "kept.txt").write_text("two\n")
        git(proj, "commit", "-aqm", "second")
        head2 = git(proj, "rev-parse", "HEAD").stdout.strip()
        (rerun / "left_by_the_session.txt").write_text("scratch\n")
        r = run_update(proj, rerun)
        expect(r.returncode == 0 and git(rerun, "rev-parse", "HEAD").stdout.strip() == head2,
               "a folder that is already a clone is brought to production's head")
        aside = sorted(rerun.parent.glob("P.not_a_clone.*"))
        expect(not aside, "and nothing is moved aside for it")

        # The state that killed the session: the folder is there and is not a clone.
        not_a_clone = tmp / "reruns" / "Q"
        (not_a_clone / "half" / "deep").mkdir(parents=True)
        (not_a_clone / "half" / "deep" / "evidence.txt").write_text("do not lose me\n")
        r = run_update(proj, not_a_clone)
        expect(r.returncode == 0, f"a folder that is not a clone no longer fails the job: {r.stderr.strip()[:120]}")
        expect((not_a_clone / ".git").is_dir()
               and git(not_a_clone, "rev-parse", "HEAD").stdout.strip() == head2,
               "the clone is made in its place")
        aside = sorted(not_a_clone.parent.glob("Q.not_a_clone.*"))
        expect(len(aside) == 1, "the folder that was there is moved aside, once")
        expect(aside and (aside[0] / "half" / "deep" / "evidence.txt").read_text() == "do not lose me\n",
               "with everything in it, to the depth it had")

    print(f"\n{failed} expectation(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
