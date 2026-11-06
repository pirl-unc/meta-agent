#!/usr/bin/env python3
"""Self-test for the broker's digest pass.

The cluster has no user crontab, so this program is the one thing that keeps
running, and a digest that happens only when somebody remembers does not
happen. What this pins is when a request is written and when it is not: a
session old enough and not yet digested gets one, a digested one does not, a
fresh one does not, and an agent already running is left alone.

    python3 tests/test_digests_pass.py
"""
import os
import pathlib
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import broker

FAILED = []


def expect(ok, what, detail=""):
    print(("ok    " if ok else "FAIL  ") + what + (f"  [{detail}]" if not ok and detail else ""))
    if not ok:
        FAILED.append(what)


def agent_setup(root: pathlib.Path, name: str, sessions, digested=()):
    """An agent with `sessions` of (name, age in days), some already digested."""
    setup = root / name
    home = setup / "claude_home" / ".claude" / "projects" / "-workspace"
    (home / "words").mkdir(parents=True)
    (home / "digests").mkdir(parents=True)
    for stem, age in sessions:
        w = home / "words" / f"{stem}.md"
        w.write_text("## user\n\nsomething\n")
        tr = home / f"{stem.split('_')[-1]}-0000.jsonl"
        tr.write_text("{}\n")
        old = time.time() - age * 86400
        os.utime(tr, (old, old))
        os.utime(w, (old, old))
    for stem in digested:
        (home / "digests" / f"{stem}.md").write_text("# a digest\n")
    return setup


def age_the_stamp(root: pathlib.Path):
    """Put the pass's own stamp in the past, so the next call runs again."""
    stamp = root / ".last_digest_check"
    if stamp.exists():
        old = time.time() - 86400
        os.utime(stamp, (old, old))


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp())
    root = tmp / "jobs"
    (root / "spool" / "an_agent").mkdir(parents=True)
    setup = agent_setup(tmp, "an_agent",
                        [("2026-10-01_aaaaaaaa", 16), ("2026-10-14_bbbbbbbb", 3.5),
                         ("2026-10-17_cccccccc", 0.2), ("2026-10-02_dddddddd", 15)],
                        digested=["2026-10-02_dddddddd"])

    due = broker.digests_due(setup, 3)
    names = sorted(p.stem for p in due)
    expect(names == ["2026-10-01_aaaaaaaa", "2026-10-14_bbbbbbbb"],
           f"a session over three days old with no digest is due, and only that: {names}")

    # A digest the agent keeps in its own folder, where its repository tracks it
    # (session-digest SDG-W13), is a digest written: that session is not due again.
    moved_setup = agent_setup(tmp, "a_moved_agent",
                              [("2026-10-01_aaaaaaaa", 16), ("2026-10-14_bbbbbbbb", 3.5)])
    (moved_setup / "digests").mkdir()
    (moved_setup / "digests" / "2026-10-01_aaaaaaaa.md").write_text("# a digest\n")
    moved = sorted(p.stem for p in broker.digests_due(moved_setup, 3))
    expect(moved == ["2026-10-14_bbbbbbbb"],
           f"a digest in the agent's own folder counts as written: {moved}")

    broker.setup_of = lambda agent: str(setup)
    broker.agent_running = lambda policy, spool, queue: False
    broker.REG["reg"] = object()
    broker.digests_pass({}, root, [])
    reqs = sorted(p.name for p in (root / "spool" / "an_agent").glob("*_digests"))
    expect(len(reqs) == 1, f"one request is written for the agent: {reqs}")
    if reqs:
        import yaml
        job = yaml.safe_load(
            (root / "spool" / "an_agent" / reqs[0] / "job.yaml").read_text())
        expect(job.get("kind") == "agent_session"
               and "session-digest" in job.get("command", ""),
               "and it asks that agent to follow the digest skill")
        expect("change no file of the project" in " ".join(
                   job.get("command", "").split()),
               "with the boundary written in, so it does nothing else")

    # Twice inside one window writes nothing more; the stamp is what holds it.
    broker.digests_pass({}, root, [])
    again = sorted(p.name for p in (root / "spool" / "an_agent").glob("*_digests"))
    expect(len(again) == 1, f"the same pass again writes nothing: {again}")

    # An agent with a session running is left alone, however much is due.
    age_the_stamp(root)
    broker.agent_running = lambda policy, spool, queue: True
    broker.digests_pass({}, root, [])
    busy = sorted(p.name for p in (root / "spool" / "an_agent").glob("*_digests"))
    expect(len(busy) == 1, "an agent that is already running gets no request")

    # Nothing due, nothing written.
    (root / "spool" / "quiet").mkdir()
    quiet = agent_setup(tmp, "quiet", [("2026-10-17_eeeeeeee", 0.1)])
    broker.setup_of = lambda agent: str(quiet)
    broker.agent_running = lambda policy, spool, queue: False
    age_the_stamp(root)
    broker.digests_pass({}, root, [])
    expect(not list((root / "spool" / "quiet").glob("*_digests")),
           "an agent whose sessions are all fresh gets no request")

    # The pass asks for the roll-up as well as the digests, so every agent keeps the
    # one page its next session is shown at startup, not only the Meta-Agent (D-319).
    expect("rollup.md" in broker.DIGEST_PROMPT and "--rollup" in broker.DIGEST_PROMPT,
           "the pass asks the agent to rewrite its roll-up and to check it")
    expect("if none are left" in broker.DIGEST_PROMPT,
           "and to rewrite it from a complete set of digests, not a partial one")
    expect("already states" in broker.DIGEST_PROMPT,
           "and to leave out what a skill or its own rule file already holds")

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
