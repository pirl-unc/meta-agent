#!/usr/bin/env python3
"""What the broker does with a job Slurm killed for want of memory or time.

The tuning is set tight from what completed runs used, so a step whose data has grown
dies rather than slows. Until the broker repeated such a job, every one of those deaths
waited for an agent to notice it and ask again with more, and a chain behind it stayed
cancelled. What has to hold:

* a job that ended OUT_OF_MEMORY is asked for again once, with twice the memory;
* one that ended TIMEOUT with twice the time, and neither above the caps;
* a job that merely failed, an agent session, and a job that is itself a retry are left
  alone, as is one that already had the cap;
* the retry's raise beats a tuning entry, which otherwise wins over any request;
* a request cancelled behind the dead job waits on the retry instead;
* the repeat runs in the context the request it repeats was stamped with.

    python3 tests/test_retry_starved.py
"""
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import broker  # noqa: E402

failed = 0
lines = []


def expect(cond, what):
    global failed
    if cond:
        print(f"ok    {what}")
    else:
        print(f"FAIL  {what}")
        failed += 1


POLICY = {"kinds": {"default": {"cpus": 2, "mem": "8G", "time": "01:00:00"},
                    "r_step": {"cpus": 2, "mem": "6G", "time": "00:15:00"},
                    "agent_session": {"cpus": 2, "mem": "8G", "time": "08:00:00"}},
          "caps": {"cpus": 16, "mem": "128G", "time": "24:00:00"}}


def raise_for(state, job, policy=POLICY, settings=None):
    return broker.retry_raise_for(policy, job, {"state": state}, settings or {})


# --- what to ask for ---------------------------------------------------------------
step = {"name": "21_align_wes", "kind": "r_step", "command": "bash 21_align_wes.sh"}
expect(raise_for("OUT_OF_MEMORY", step) == {"mem": "12G"}, "a step killed on memory asks for twice its 6G")
expect(raise_for("TIMEOUT", step) == {"time": "00:30:00"}, "and one killed on time asks for twice its 15 minutes")
expect(raise_for("FAILED", step) is None, "a job that merely failed asks for nothing")
expect(raise_for("COMPLETED", step) is None, "and nor does one that completed")
expect(raise_for("OUT_OF_MEMORY", dict(step, mem="96G")) == {"mem": "128G"},
       "a raise is clamped to the cap rather than passing it")
expect(raise_for("OUT_OF_MEMORY", dict(step, mem="128G")) is None,
       "a job that already asked for the cap is not repeated")
expect(raise_for("TIMEOUT", dict(step, time="24:00:00")) is None,
       "and nor is one that already asked for the longest time")
expect(raise_for("OUT_OF_MEMORY", step, settings={"jobs": {"21_align_wes": {"mem": "32G"}}}) == {"mem": "64G"},
       "the raise doubles what the tuning entry gave, not what the kind gives")

# --- the raise beats the tuning entry ----------------------------------------------
settings = {"jobs": {"21_align_wes": {"cpus": 16, "mem": "32G", "time": "12:00:00"}}}
res, capped, source, key = broker.resources(POLICY, dict(step, retry_raise={"mem": "64G"}), settings)
expect(res["mem"] == "64G" and source["mem"] == "retry",
       "a retry's memory wins over the entry that otherwise wins over every request")
expect(res["cpus"] == 16 and source["cpus"] == "settings", "and leaves the entry's CPUs alone")
res, capped, _, _ = broker.resources(POLICY, dict(step, retry_raise={"mem": "512G"}), settings)
expect(res["mem"] == "128G" and "mem" in capped, "the caps still clamp a retry's raise")


# --- the retry request -------------------------------------------------------------
def fixture(tmp, job, state, status=None):
    """A jobs folder with one request of agent `probe` that has ended."""
    root = Path(tmp)
    spool = root / "spool" / "probe"
    (spool / "20261105_120000_align").mkdir(parents=True)
    jobdir = spool / "20261105_120000_align"
    broker.write(jobdir / "job.yaml", job)
    st = {"state": state, "slurm_job_id": "4242", "max_rss": "6292540K"}
    st.update(status or {})
    broker.write(jobdir / "status.yaml", st)
    sf = root / "state" / "probe" / "20261105_120000_align.yaml"
    sf.parent.mkdir(parents=True, exist_ok=True)
    broker.write(sf, {"kind": job.get("kind"), "context": {"project": "Hess_DH82_Neoantigen_2026",
                                                           "claude_home": "default", "rerun": "default"},
                      "endorsed": True, "stamped_at": broker.now()})
    broker.REG["jobs"] = root
    (root / "tuning" / "settings").mkdir(parents=True, exist_ok=True)
    return root, spool, jobdir, st


def repeats(spool, suffix):
    return sorted(d for d in spool.iterdir() if f"_{suffix}_" in d.name)


old_log = broker.log
broker.log = lambda m: lines.append(m)
try:
    with tempfile.TemporaryDirectory() as tmp:
        root, spool, jobdir, st = fixture(tmp, step, "OUT_OF_MEMORY")
        broker.retry_starved(POLICY, spool, jobdir, step, st)
        made = repeats(spool, "retry")
        expect(len(made) == 1, "a job killed on memory leaves one new request")
        if made:
            new = broker.read(made[0] / "job.yaml")
            expect(new.get("retry_raise") == {"mem": "12G"}, "which asks for twice the memory")
            expect(new.get("retry_of") == jobdir.name, "and says which request it repeats")
            expect(new.get("command") == step["command"], "with the same command")
            expect(broker.read(jobdir / "status.yaml").get("retried_as") == made[0].name,
                   "and the dead request records what repeats it")
            rec = broker.read(root / "state" / "probe" / f"{made[0].name}.yaml")
            expect(rec.get("context", {}).get("project") == "Hess_DH82_Neoantigen_2026",
                   "the repeat is stamped with the context of the request it repeats")
            expect(rec.get("endorsed") is True, "and with its endorsement")
        # a second death does not repeat again
        with tempfile.TemporaryDirectory() as tmp2:
            root2, spool2, jobdir2, st2 = fixture(tmp2, dict(step, retry_of="20261105_110000_align"), "OUT_OF_MEMORY")
            broker.retry_starved(POLICY, spool2, jobdir2, broker.read(jobdir2 / "job.yaml"), st2)
            expect(not repeats(spool2, "retry"), "a retry that dies the same way is not repeated again")

    with tempfile.TemporaryDirectory() as tmp:
        session = {"name": "session", "kind": "agent_session", "command": "do your inbox"}
        root, spool, jobdir, st = fixture(tmp, session, "TIMEOUT")
        broker.retry_starved(POLICY, spool, jobdir, session, st)
        expect(not repeats(spool, "retry"), "an agent session out of time is not given longer")

    with tempfile.TemporaryDirectory() as tmp:
        root, spool, jobdir, st = fixture(tmp, step, "OUT_OF_MEMORY")
        broker.retry_starved({**POLICY, "retry_starved": False}, spool, jobdir, step, st)
        expect(not repeats(spool, "retry"), "and nothing is repeated where the policy turns it off")

    # --- the chain behind it -------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmp:
        root, spool, jobdir, st = fixture(tmp, step, "OUT_OF_MEMORY")
        broker.retry_starved(POLICY, spool, jobdir, step, st)
        retry = repeats(spool, "retry")[0].name
        nxt = spool / "20261105_120500_call"
        nxt.mkdir()
        follower = {"name": "22_call", "kind": "r_step", "command": "bash 22_call.sh", "after": [jobdir.name]}
        broker.write(nxt / "job.yaml", follower)
        cst = {"state": "CANCELLED", "reason": f"dependency {jobdir.name} ended OUT_OF_MEMORY", "exit_code": 1}
        broker.write(nxt / "status.yaml", cst)
        broker.requeue_behind_retry(spool, nxt, follower, cst)
        again = repeats(spool, "again")
        expect(len(again) == 1, "a request cancelled behind the dead job is asked for again")
        if again:
            doc = broker.read(again[0] / "job.yaml")
            expect(doc.get("after") == [retry], "and waits on the retry instead of the job that died")
            expect(doc.get("requeue_of") == nxt.name, "and says which request it repeats")
            expect(broker.read(nxt / "status.yaml").get("requeued_as") == again[0].name,
                   "the cancelled request records what repeats it")
            # the third link follows the second's repeat, one pass later
            third = spool / "20261105_120600_report"
            third.mkdir()
            far = {"name": "23_report", "kind": "r_step", "command": "bash 23_report.sh", "after": [nxt.name]}
            broker.write(third / "job.yaml", far)
            tst = {"state": "CANCELLED", "reason": f"dependency {nxt.name} ended CANCELLED", "exit_code": 1}
            broker.write(third / "status.yaml", tst)
            broker.requeue_behind_retry(spool, third, far, tst)
            made = [d for d in repeats(spool, "again") if d.name != again[0].name]
            expect(len(made) == 1 and broker.read(made[0] / "job.yaml").get("after") == [again[0].name],
                   "the next link along waits on that repeat, one link a pass")
        broker.requeue_behind_retry(spool, nxt, follower, broker.read(nxt / "status.yaml"))
        expect(len(repeats(spool, "again")) == 2, "a request already repeated is not repeated twice")
finally:
    broker.log = old_log

# --- an agent waiting on the job waits on its repeat --------------------------------
# Otherwise the wait ends at the death, the agent raises the memory itself as its rules
# allow, and the same work is asked for twice.
import types                                                       # noqa: E402
import jobs                                                        # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    spool = Path(tmp) / "probe"
    for name, st in (("20261105_120000_align", {"state": "OUT_OF_MEMORY", "exit_code": 1,
                                                "retried_as": "20261105_121000_retry_align"}),
                     ("20261105_121000_retry_align", {"state": "COMPLETED", "exit_code": 0})):
        (spool / name).mkdir(parents=True)
        broker.write(spool / name / "job.yaml", {"job_id": name})
        broker.write(spool / name / "status.yaml", st)
    (spool / ".broker_heartbeat").write_text(f"{__import__('time').time():.0f} host 1\n")
    said = []
    out, jobs_print = [], print
    a = types.SimpleNamespace(spool=spool, job_ids=["20261105_120000_align"], poll=0, timeout=0)
    code = None
    import io, contextlib                                          # noqa: E402
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            jobs.wait(a)
    except SystemExit as e:
        code = e.code
    text = buf.getvalue()
    expect("written again as 20261105_121000_retry_align" in text,
           "a wait says the job was written again, and which request repeats it")
    expect("COMPLETED" in text, "and goes on to the state of that repeat")
    expect(code == 0, "so the wait ends 0 when the repeat completed, not 1 for the death")

print()
print(f"{failed} expectation(s) failed" if failed else "every expectation held")
sys.exit(1 if failed else 0)
