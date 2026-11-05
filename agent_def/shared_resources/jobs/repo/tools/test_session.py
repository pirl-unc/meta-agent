#!/usr/bin/env python3
"""Which open request refuses a new session request, and which does not.
    python3 tools/test_session.py   (ends with '0 expectation(s) failed')

The case this file was written for: a request that waits on other work was turned
away because the open session was itself a chained request, although the broker
holds a waiting request until no session of the agent is live. The work had to be
chained by hand instead (2026-10-20)."""
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def request(spool, name, state=None, after=None, kind="agent_session"):
    """One request in a spool: its job.yaml, and its status.yaml when it has a state."""
    d = spool / name
    d.mkdir(parents=True)
    job = {"job_id": name, "name": "session", "kind": kind}
    if after:
        job["after"] = after
    (d / "job.yaml").write_text(yaml.safe_dump(job))
    if state:
        (d / "status.yaml").write_text(yaml.safe_dump({"state": state}))
    return d


def spool_with(tmp, name, **kw):
    """A fresh spool holding one request, so each case stands on its own."""
    spool = Path(tempfile.mkdtemp(dir=tmp)) / "agent"
    spool.mkdir(parents=True)
    if name:
        request(spool, name, **kw)
    return spool


with tempfile.TemporaryDirectory() as tmp:
    empty = spool_with(tmp, None)
    expect(session.blocking_session(empty) is None,
           "an empty spool refuses nothing")
    expect(session.blocking_session(empty, waits=True) is None,
           "and refuses nothing to a request that waits either")

    running = spool_with(tmp, "20261020_000001_session", state="RUNNING")
    got = session.blocking_session(running)
    expect(got == ("20261020_000001_session", "RUNNING"),
           "a running session refuses a plain request, and is named with its state")
    expect(session.blocking_session(running, waits=True) is None,
           "but accepts a request that waits, which the broker holds until it ends")

    chained_running = spool_with(tmp, "20261020_000002_session", state="RUNNING",
                                 after=["agent/20261020_000001_session"])
    expect(session.blocking_session(chained_running, waits=True) is None,
           "a running session that was itself chained accepts a request that waits")
    expect(session.blocking_session(chained_running) is not None,
           "and still refuses a plain request")

    chained_pending = spool_with(tmp, "20261020_000003_session", state="PENDING",
                                 after=["agent/20261020_000001_session"])
    expect(session.blocking_session(chained_pending, waits=True) is not None,
           "a chained request that has not started refuses another, so chains do not stack")

    waiting = spool_with(tmp, "20261020_000004_session", state="WAITING",
                         after=["agent/20261020_000001_session"])
    expect(session.blocking_session(waiting, waits=True) is not None,
           "nor does one the broker is still holding")

    queued_plain = spool_with(tmp, "20261020_000005_session", state="PENDING")
    expect(session.blocking_session(queued_plain, waits=True) is None,
           "a queued request that waits on nothing accepts one that waits (D-76)")

    unseen = spool_with(tmp, "20261020_000006_session")
    expect(session.blocking_session(unseen) is not None,
           "a request the broker has not seen yet refuses a plain request")

    done = spool_with(tmp, "20261020_000007_session", state="COMPLETED")
    expect(session.blocking_session(done) is None,
           "a finished session refuses nothing")
    failedrun = spool_with(tmp, "20261020_000008_session", state="FAILED")
    expect(session.blocking_session(failedrun) is None,
           "nor does a failed one")

    other = spool_with(tmp, "20261020_000009_02_build_sce.R", state="RUNNING", kind="rerun")
    expect(session.blocking_session(other) is None,
           "work of another kind in the same spool is not a session and refuses nothing")

    # The session that started its pileup in the background, said it would
    # continue when the run completed and ended: Slurm killed the child with
    # the job, the step's output was an empty file and the item stayed in the
    # inbox (the Hess project manager's outbox, 2026-10-20).
    expect("foreground" in session.DEFAULT_PROMPT
           and "killed" in session.DEFAULT_PROMPT,
           "an unattended session is told to run its work in the foreground, "
           "because the job kills what it leaves behind")

print(f"\n{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
