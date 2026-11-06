#!/usr/bin/env python3
"""What the check-outs promise, each case against a throwaway repository.

    python3 tools/test_checkouts.py
"""
import json
import multiprocessing
import os
import pathlib
import subprocess
import sys
import tempfile
import time

import yaml

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checkouts as co        # noqa: E402

HOOK = HERE / "session_checkout.py"
FAILED = []


def ok(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        FAILED.append(what)


def git(root, *a):
    return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)


def fresh():
    root = pathlib.Path(tempfile.mkdtemp(prefix="co_", dir=os.environ.get("CHECKOUT_TEST_DIR")))
    (root / "comms" / "checkouts").mkdir(parents=True)
    (root / "tools").mkdir()
    (root / "docs").mkdir()
    for f in ("a.txt", "b.txt", "tools/x.py", "docs/system_state.yaml", "docs/system_state.md"):
        (root / f).write_text("0\n")
    (root / ".gitignore").write_text("comms/\n")
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@t")
    git(root, "config", "user.name", "t")
    git(root, "add", ".")
    git(root, "commit", "-qm", "base")
    return root


def queue(root, jobs, age=0):
    f = root / "queue.yaml"
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(time.time() - age))
    f.write_text(yaml.safe_dump({"taken_at": stamp, "jobs": [{"id": j, "name": n} for j, n in jobs]}))
    return str(f)


def as_session(slot, job="100"):
    os.environ["AGENT_SLOT"] = slot
    os.environ["AGENT_SLOT_JOB"] = job
    os.environ["AGENT_SESSION"] = "1"


def test_take_and_conflict():
    root = fresh()
    as_session("Bill")
    ok(co.take([str(root / "a.txt")], "edit a", root=root)[0] == 0, "a free path is taken")
    as_session("Will", "101")
    code, text = co.take([str(root / "b.txt"), str(root / "a.txt")], "edit both", root=root)
    ok(code == 3 and "Bill" in text and "edit a" in text, "a held path is refused, naming holder and reason")
    ok(not (co.load_all(root).get("Will") or {}).get("holds"), "and a refused request takes nothing, even its free path")
    ok(co.take([str(root / "b.txt")], "", root=root)[0] == 2, "a take with no reason is refused")
    as_session("Bill")
    co.release([str(root / "a.txt")], root=root)
    as_session("Will", "101")
    ok(co.take([str(root / "a.txt")], "now mine", root=root)[0] == 0, "a released path can be taken")


def test_overlap():
    root = fresh()
    as_session("Bill")
    ok(co.take([str(root / "tools")], "tool folder", root=root)[0] == 0, "a small folder is taken")
    as_session("Will", "101")
    ok(co.take([str(root / "tools/x.py")], "one file", root=root)[0] == 3, "a file inside a held folder is refused")
    as_session("Bill")
    co.release([], True, root=root)
    as_session("Will", "101")
    co.take([str(root / "tools/x.py")], "one file", root=root)
    as_session("Bill")
    ok(co.take([str(root / "tools")], "tool folder", root=root)[0] == 3, "a folder around a held file is refused")
    ok(co.overlaps("tools/x", "tools/x.py") is False, "a shared name prefix is not an overlap")


def test_limits():
    root = fresh()
    as_session("Bill")
    ok(co.take([str(root)], "everything", root=root)[0] == 2, "the whole folder is refused")
    big = root / "big"
    big.mkdir()
    for i in range(co.MAX_FILES + 1):
        (big / f"f{i}").write_text("x")
    code, text = co.take([str(big)], "too much", root=root)
    ok(code == 2 and "name the files" in text, "a folder over the limit is refused")
    wide = [str(big / f"f{i}") for i in range(co.MAX_FILES)]
    extra = root / "more"
    extra.mkdir()
    for i in range(co.MAX_HELD):
        (extra / f"g{i}").write_text("x")
    co.take(wide, "twenty files", root=root)
    many = [str(extra / f"g{i}") for i in range(co.MAX_HELD - co.MAX_FILES + 1)]
    ok(co.take(many, "one too many", root=root)[0] == 2, "a session over the total limit is refused")
    ok(co.take([str(root / "comms/x")], "free", root=root)[0] == 2, "a path that needs no check-out is refused")
    # A digest is named for the one session it was written from, and the folder passes
    # the per-path limit as an agent accumulates sessions, so it is left alone too.
    digests = root / "digests"
    digests.mkdir()
    for i in range(co.MAX_FILES + 5):
        (digests / f"2026-10-{i:02d}_aaaaaaaa.md").write_text("# a digest\n")
    code, text = co.take([str(digests)], "a sleep", root=root)
    ok(code == 2 and "needs no check-out" in text,
       f"the digests folder needs no check-out, however many it holds: {text}")
    ok(co.take(["/elsewhere/x"], "outside", root=root)[0] == 2, "a path outside the folder is refused")
    (root / "project").mkdir()
    ok(co.take([str(root / "project/contract.lock.yaml")], "pin", root=root)[0] == 2, "a clone cannot take a lock")
    as_session("primary")
    ok(co.take([str(root / "project/contract.lock.yaml")], "pin", root=root)[0] == 0, "the primary can")


def test_departed_holders():
    root = fresh()
    as_session("Bill", "100")
    co.take([str(root / "a.txt")], "edit a", root=root)
    time.sleep(1.1)
    as_session("Will", "101")
    q = queue(root, [("100", "meta-2"), ("101", "meta-3")])
    ok(co.take([str(root / "a.txt")], "mine", root=root, queue_file=q)[0] == 3, "a live session keeps its hold")
    q = queue(root, [("100", "meta-2"), ("101", "meta-3")], age=co.SNAPSHOT_FRESH + 60)
    ok(co.take([str(root / "a.txt")], "mine", root=root, queue_file=q)[0] == 3, "an old snapshot leaves the hold in place")
    q = queue(root, [("101", "meta-3")], age=30)
    ok(co.take([str(root / "a.txt")], "mine", root=root, queue_file=q)[0] == 3, "a snapshot older than the hold cannot end it")
    q = queue(root, [("101", "meta-3")])
    ok(co.take([str(root / "a.txt")], "mine", root=root, queue_file="/no/such/file")[0] == 3, "no snapshot leaves the hold in place")
    ok(co.take([str(root / "a.txt")], "mine", root=root, queue_file=q)[0] == 0, "a session whose job left the queue loses its hold")


def test_hold_with_no_job():
    """A session that recorded no job must not keep a path for ever: nothing can show it
    has left, so its hold ends on its age alone (the user, 2026-11-05)."""
    root = fresh()
    as_session("Bill", "")          # no job: a session started outside the launcher
    co.take([str(root / "a.txt")], "edit a", root=root)
    doc = co.load_all(root)["Bill"]
    ok(not doc.get("job_id"), "the hold records no job")
    time.sleep(1.1)
    as_session("Will", "101")
    q = queue(root, [("101", "meta-3")])
    ok(co.take([str(root / "a.txt")], "mine", root=root, queue_file=q)[0] == 3,
       "a fresh hold with no job is still honoured")
    # the same hold, older than the cap
    doc = co.load_all(root)["Bill"]
    doc["holds"][0]["at"] = time.time() - co.NO_JOB_STALE - 60
    co.save("Bill", doc, root)
    ok(co.take([str(root / "a.txt")], "mine", root=root, queue_file=q)[0] == 0,
       "and one older than the cap no longer blocks another session")


def test_prune_verb():
    """What the broker runs over each agent's folder: the holds of a holder that has gone
    are dropped, and a live holder's are not (the user, 2026-11-05)."""
    root = fresh()
    as_session("Bill", "100")
    co.take([str(root / "a.txt")], "edit a", root=root)
    time.sleep(1.1)
    q = queue(root, [("101", "meta-3")])
    # the verb reads the folder it is given, as the host does, and the queue it is told
    out = co.main(["prune", "--root", str(root)])
    ok(out == 0, "the verb runs over a folder it was given")
    doc = co.load_all(root)["Bill"]
    ok(doc["holds"] == [] or [h["path"] for h in doc["holds"]] == ["a.txt"],
       "it leaves a hold alone where it cannot read a queue snapshot")
    co.prune(root=root, queue_file=q)
    left = [h["path"] for h in (co.load_all(root).get("Bill") or {}).get("holds") or []]
    ok(left == [], "and drops it once the snapshot shows the job has left")


def test_job_hold():
    root = fresh()
    as_session("primary", "100")
    co.take([str(root / "tools/x.py")], "the step this job runs", root=root)
    q = queue(root, [("100", "meta-1")])
    ok(co.take([str(root / "tools/x.py")], "job", job="200", root=root, queue_file=q)[0] == 2, "a job not yet in the queue takes nothing")
    q = queue(root, [("100", "meta-1"), ("200", "dotti-analyst-step")])
    ok(co.take([str(root / "tools/x.py")], "job", job="200", root=root, queue_file=q)[0] == 0, "the primary moves its hold to a running job")
    ok(co.allowed("tools/x.py", root=root) is not None, "and then may not edit it either")
    as_session("Bill", "101")
    ok(co.take([str(root / "tools/x.py")], "edit", root=root, queue_file=q)[0] == 3, "a clone is refused while the job runs")
    ok(co.take([str(root / "a.txt")], "job", job="200", root=root, queue_file=q)[0] == 2, "only the primary holds for a job")
    time.sleep(1.1)
    q = queue(root, [("100", "meta-1"), ("101", "meta-2")])
    ok(co.take([str(root / "tools/x.py")], "edit", root=root, queue_file=q)[0] == 0, "the hold ends when the job leaves the queue")


def test_commit_scope():
    root = fresh()
    as_session("Bill")
    co.take([str(root / "a.txt")], "edit a", root=root)
    (root / "a.txt").write_text("bill\n")
    git(root, "add", "a.txt")
    as_session("Will", "101")
    co.take([str(root / "b.txt"), str(root / "new.txt")], "edit b", root=root)
    (root / "b.txt").write_text("will\n")
    (root / "new.txt").write_text("new\n")
    code, text = co.commit([], "Will's change", root=root)
    ok(code == 0, "a session commits what it holds: " + text)
    show = git(root, "show", "--name-only", "--format=", "HEAD").stdout.split()
    ok(sorted(show) == ["b.txt", "new.txt"], f"the commit holds its own files and not the other's staged one: {show}")
    ok(not co.load_all(root).get("Will", {}).get("holds"), "the commit releases them")
    ok("a.txt" in git(root, "diff", "--cached", "--name-only").stdout, "the other session's file stays staged")
    ok(co.commit([str(root / "a.txt")], "not mine", root=root)[0] == 2, "a session cannot commit a path it does not hold")


def test_state_commit():
    root = fresh()
    (root / "tools" / "system_state.py").write_text(
        "import pathlib\nfor n in ('yaml','md'):\n    pathlib.Path(f'docs/system_state.{n}').write_text('regen\\n')\n")
    git(root, "add", ".")
    git(root, "commit", "-qm", "state tool")
    as_session("Bill")
    co.take([str(root / "a.txt")], "edit a", root=root)
    (root / "a.txt").write_text("x\n")
    code, text = co.commit([], "with state", state=True, root=root)
    show = git(root, "show", "--name-only", "--format=", "HEAD").stdout.split()
    ok(code == 0 and "docs/system_state.yaml" in show and "a.txt" in show, "the commit regenerates and carries the state: " + text)
    ok(not co.load_all(root).get("Bill", {}).get("holds"), "and gives the state files back")


def test_gate():
    root = fresh()
    hook = root / ".git" / "hooks" / "pre-commit"
    hook.write_text(f"#!/bin/sh\nexec python3 {HERE / 'checkouts.py'} gate\n")
    hook.chmod(0o755)
    env = dict(os.environ, AGENT_SHARED_TREE=str(root), AGENT_SLOT="Bill", AGENT_SESSION="1")
    (root / "a.txt").write_text("1\n")
    subprocess.run(["git", "-C", str(root), "add", "a.txt"], env=env)
    r = subprocess.run(["git", "-C", str(root), "commit", "-qm", "plain"], env=env, capture_output=True, text=True)
    ok(r.returncode != 0 and "does not hold" in r.stderr, "a plain commit of an unheld file is refused")
    os.environ.update(AGENT_SLOT="Bill", AGENT_SLOT_JOB="100")
    co.take([str(root / "a.txt")], "edit a", root=root)
    r = subprocess.run(["git", "-C", str(root), "commit", "-qm", "plain"], env=env, capture_output=True, text=True)
    ok(r.returncode == 0, "the same commit passes once it is held " + r.stderr)
    env2 = {k: v for k, v in env.items() if k not in ("AGENT_SLOT", "AGENT_SESSION")}
    (root / "b.txt").write_text("1\n")
    subprocess.run(["git", "-C", str(root), "add", "b.txt"], env=env2)
    r = subprocess.run(["git", "-C", str(root), "commit", "-qm", "person"], env=env2, capture_output=True, text=True)
    ok(r.returncode == 0, "a person on the host is not stopped " + r.stderr)


def worker(args):
    root, slot, n = args
    os.environ.update(AGENT_SHARED_TREE=root, AGENT_SLOT=slot, AGENT_SLOT_JOB=slot, AGENT_SESSION="1")
    co.GIT_TRIES = 200
    bad = 0
    for i in range(n):
        f = pathlib.Path(root) / f"{slot}.txt"
        if co.take([str(f)], "race", root=pathlib.Path(root))[0]:
            bad += 1
            continue
        f.write_text(f"{i}\n")
        if co.commit([], f"{slot} {i}", root=pathlib.Path(root))[0]:
            bad += 1
    return bad


def test_race_commits():
    root = fresh()
    n = 15
    with multiprocessing.Pool(3) as pool:
        bad = pool.map(worker, [(str(root), s, n) for s in ("s1", "s2", "s3")])
    ok(sum(bad) == 0, f"three sessions committing in a tight loop all succeed: {bad} failed")
    made = int(git(root, "rev-list", "--count", "HEAD").stdout)
    ok(made == 1 + 3 * n, f"and every commit is there: {made}")


def racer(args):
    root, slot = args
    os.environ.update(AGENT_SHARED_TREE=root, AGENT_SLOT=slot, AGENT_SLOT_JOB=slot)
    return co.take([str(pathlib.Path(root) / "a.txt")], "race", root=pathlib.Path(root))[0]


def test_race_take():
    root = fresh()
    with multiprocessing.Pool(6) as pool:
        codes = pool.map(racer, [(str(root), f"s{i}") for i in range(6)])
    ok(codes.count(0) == 1 and codes.count(3) == 5, f"of six sessions racing for one path exactly one gets it: {codes}")


def hook(root, event, payload, slot="Bill"):
    env = dict(os.environ, AGENT_SHARED_TREE=str(root), AGENT_SLOT=slot, AGENT_SLOT_JOB="100")
    return subprocess.run([sys.executable, str(HOOK), event], input=json.dumps(payload),
                          capture_output=True, text=True, env=env)


def test_hooks():
    root = fresh()
    sid = f"t{os.getpid()}"
    edit = {"session_id": sid, "tool_input": {"file_path": str(root / "a.txt")}}
    r = hook(root, "edit", edit)
    ok(r.returncode == 2 and "not checked out" in r.stderr, "an edit of an unheld path is refused")
    as_session("Bill")
    os.environ["AGENT_SHARED_TREE"] = str(root)
    co.take([str(root / "a.txt")], "edit a", root=root)
    ok(hook(root, "edit", edit).returncode == 0, "the edit passes once held")
    r = hook(root, "edit", edit, slot="Will")
    ok(r.returncode == 2 and "held by Bill" in r.stderr, "another session is told who holds it")
    free = {"session_id": sid, "tool_input": {"file_path": str(root / "comms/inbox/x.md")}}
    ok(hook(root, "edit", free).returncode == 0, "the inbox needs no check-out")
    out = {"session_id": sid, "tool_input": {"file_path": "/reader/draft.py"}}
    ok(hook(root, "edit", out).returncode == 0, "a clone's own workspace needs no check-out")

    hook(root, "before", {"session_id": sid})
    time.sleep(1.1)
    (root / "a.txt").write_text("held\n")
    ok(hook(root, "after", {"session_id": sid}).returncode == 0, "a shell write to a held file passes")
    hook(root, "before", {"session_id": sid})
    time.sleep(1.1)
    (root / "b.txt").write_text("stray\n")
    r = hook(root, "after", {"session_id": sid})
    ok(r.returncode == 2 and "b.txt" in r.stderr, "a shell write to an unheld file is reported")

    hook(root, "before", {"session_id": sid})
    time.sleep(1.1)
    (root / "a.txt").write_text("install\n")
    co.commit([], "install and commit in one command", root=root)
    ok(hook(root, "after", {"session_id": sid}).returncode == 0, "a file held, written and committed in one command is not reported")

    co.take([str(root / "a.txt")], "edit a", root=root)
    ok(hook(root, "stop", {"session_id": sid}).returncode == 2, "a turn ending with a hold names it")
    ok(hook(root, "stop", {"session_id": sid}).returncode == 0, "once, for that set of paths")
    ok("a.txt" in hook(root, "prompt", {"session_id": sid}).stdout, "and the next message names it again")
    os.environ.pop("AGENT_SHARED_TREE")
    off = pathlib.Path(tempfile.mkdtemp(dir=os.environ.get("CHECKOUT_TEST_DIR")))
    ok(hook(off, "edit", {"tool_input": {"file_path": str(off / "a")}}).returncode == 0, "an agent with no check-outs is left alone")


if __name__ == "__main__":
    for name, fn in sorted(globals().copy().items()):
        if name.startswith("test_"):
            fn()
    print(f"\n{len(FAILED)} failed")
    sys.exit(1 if FAILED else 0)
