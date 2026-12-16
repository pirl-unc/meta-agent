#!/usr/bin/env python3
"""Why the broker holds a session request, and the one case where it no longer does.

`agent_running()` decides whether a second session of an agent may open. Its last
check is a freshness window on the agent's Claude transcripts, because the broker
cannot tell an open session from one that has just ended. D-130: a session request
that declares a dependency on a session request which has ended has better evidence
than that window, so the window is skipped for the transcripts written before the
dependency ended, and Slurm's own dependency sequences the two. D-223: a dependency
in another agent's spool is not that evidence, so it never skips the window.

Run it with `python3 tests/test_agent_running.py`; it prints a line per case and
exits non-zero on the first failure.
"""
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import broker  # noqa: E402

POLICY = {"session_fresh_seconds": 600}


def check(label, ok):
    print(f"{'ok  ' if ok else 'FAIL'} {label}")
    return 0 if ok else 1


class Reg:
    def __init__(self, setup):
        self._setup = setup

    def setup(self, agent):
        return self._setup


class Short:
    """A registry that answers only `short`, which is all agent_job_running reads."""

    def __init__(self, short):
        self._short = short

    def short(self, agent, project=None):
        return self._short


def stamp(epoch):
    return time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(epoch))


def main():
    bad = 0
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        setup = td / "agent_setup"
        home = setup / "claude_home" / ".claude" / "projects" / "-workspace"
        home.mkdir(parents=True)
        spool = td / "spool" / "agent"
        spool.mkdir(parents=True)
        broker.REG["reg"] = Reg(str(setup))

        transcript = home / "a.jsonl"
        transcript.write_text("{}")
        written = time.time() - 240          # inside the 600 s window
        os.utime(transcript, (written, written))

        bad += check("a fresh transcript holds a session request that declares no dependency",
                     "a.jsonl written" in (broker.agent_running(POLICY, spool, []) or ""))

        dep = spool / "20260101_000001_session"
        dep.mkdir()
        (dep / "status.yaml").write_text(
            "state: COMPLETED\nended_at: '%s'\n" % stamp(written + 10))
        bad += check("a dependency that ended after that transcript's last write releases it",
                     broker.agent_running(POLICY, spool, [], [dep.name]) is None)

        (dep / "status.yaml").write_text(
            "state: COMPLETED\nended_at: '%s'\n" % stamp(written - 10))
        bad += check("a transcript written after the dependency ended still holds it: "
                     "something else is writing",
                     "a.jsonl written" in (broker.agent_running(POLICY, spool, [], [dep.name]) or ""))

        (dep / "status.yaml").write_text("state: RUNNING\n")
        bad += check("a dependency that has not ended holds it",
                     broker.agent_running(POLICY, spool, [], [dep.name]) is not None)

        (dep / "status.yaml").write_text(
            "state: COMPLETED\nended_at: '%s'\n" % stamp(written + 10))
        bad += check("a dependency the spool does not hold holds it, rather than releasing it",
                     broker.agent_running(POLICY, spool, [], [dep.name, "20260101_000009_session"]) is not None)

        elsewhere = spool.parent / "auditor" / "20260101_000003_session"
        elsewhere.mkdir(parents=True)
        (elsewhere / "status.yaml").write_text(
            "state: COMPLETED\nended_at: '%s'\n" % stamp(written + 10))
        bad += check("a dependency in another agent's spool does not skip the window: it says "
                     "that agent's work ended, not that this agent's session did (D-223)",
                     "a.jsonl written" in (broker.agent_running(
                         POLICY, spool, [], ["auditor/" + elsewhere.name]) or ""))

        other = spool / "20260101_000002_session"
        other.mkdir()
        (other / "status.yaml").write_text("state: PENDING\n")
        bad += check("a session this broker already submitted holds it whatever the dependencies say",
                     "already submitted" in (broker.agent_running(POLICY, spool, [], [dep.name]) or ""))

        (other / "status.yaml").write_text("state: COMPLETED\nended_at: '%s'\n" % stamp(written + 10))
        old = time.time() - 3600
        os.utime(transcript, (old, old))
        bad += check("a transcript outside the window needs no dependency",
                     broker.agent_running(POLICY, spool, []) is None)

        # The commit pass asks something else of the queue: a job this agent submitted,
        # still writing its folder after the session that submitted it has ended. A
        # step's output was committed without the manifest that records its checksum
        # for want of this (the Hess manager, 2026-10-30).
        broker.REG["reg"] = Short("hess-analyst")
        running = [{"id": "1", "name": "hess-analyst-20261030_232046_08_lift.R", "state": "RUNNING"}]
        bad += check("a step this agent submitted keeps its folder out of the commit pass",
                     broker.agent_job_running(spool, running) is True)
        bad += check("and so does a session of it, named the same way",
                     broker.agent_job_running(spool, [{"id": "2", "name": "hess-analyst-1",
                                                       "state": "PENDING"}]) is True)
        bad += check("another agent's job does not",
                     broker.agent_job_running(spool, [{"id": "3", "name": "hess-repro-1",
                                                       "state": "RUNNING"}]) is False)
        bad += check("nor does one of this agent's own that has ended",
                     broker.agent_job_running(spool, [{"id": "4", "name": "hess-analyst-1",
                                                       "state": "COMPLETED"}]) is False)

    print()
    print(f"{bad} expectation(s) failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
