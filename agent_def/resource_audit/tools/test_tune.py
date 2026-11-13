#!/usr/bin/env python3
"""Self-test of tools/tune.py and tools/sessions.py on synthetic folders. Ends with `N expectation(s) failed`."""
import json
import os
from datetime import datetime, timezone
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def record(spool, jid, name, state, mem="8G", time_="01:00:00", rss="1000000K", elapsed="00:10:00", cpu_time=None, kind="r_step", job_yaml=True, cpus=4):
    d = spool / jid; d.mkdir(parents=True)
    if job_yaml:
        (d / "job.yaml").write_text(yaml.safe_dump({"job_id": jid, "name": name, "command": "x", "kind": kind}))
    status = {"state": state, "name": name, "requested": {"cpus": cpus, "mem": mem, "time": time_},
              "max_rss": rss, "elapsed": elapsed, "ended_at": jid}
    if cpu_time is not None:
        status["cpu_time"] = cpu_time
    (d / "status.yaml").write_text(yaml.safe_dump(status))


def policy(tuning):
    """Kinds at one hour, so a run of 15 minutes or less fits and a longer one needs an entry."""
    (tuning / "policy.yaml").write_text(yaml.safe_dump({"kinds": {"default": {"cpus": 2, "mem": "8G", "time": "01:00:00"}, "agent_session": {"time": "01:00:00"}},
                                                        "caps": {"time": "24:00:00"}}))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        jobs = Path(tmp); spool = jobs / "spool" / "brudno"; settings = jobs / "tuning" / "settings"; settings.mkdir(parents=True)
        policy(jobs / "tuning")
        for i in range(3):
            record(spool, f"2026-09-2{i}_a", "08_structure.R", "COMPLETED", mem="32G", rss=f"{(20 + i) * 1024 * 1024}K", elapsed=f"00:{40 + i}:00")
        record(spool, "2026-09-23_b", "06_qc.R", "COMPLETED", rss="500000K", elapsed="00:03:00")
        record(spool, "2026-09-24_c", "20_de.R", "OUT_OF_MEMORY", mem="16G")
        record(spool, "2026-09-25_d", "21_pathways.R", "TIMEOUT", time_="00:30:00")
        record(spool, "2026-09-25_d2", "22_killed.R", "TIMEOUT", time_="02:00:00")
        for i, ct in enumerate(["05:00.000", "12:30.000", "11:59.999"]):
            record(spool, f"2026-09-2{i}_e", "16_tcell.R", "COMPLETED", cpu_time=ct)
        for i in range(3):
            record(spool, f"2026-09-2{i}_f", "13_detect.R", "COMPLETED", elapsed="00:00:08", cpu_time="00:03.100")
        for i in range(3):
            record(spool, f"2026-09-2{i}_g", "17_multi.R", "COMPLETED", elapsed="00:30:00", cpu_time="01:30:00")
        # a run out of memory at 16G, then one at the 32G it was given: the base stays 16G, not the latest 32G
        record(spool, "2026-09-24_i", "30_ratchet.R", "OUT_OF_MEMORY", mem="16G")
        record(spool, "2026-09-25_i", "30_ratchet.R", "COMPLETED", mem="32G", rss="20000000K")
        # a timeout at 01:00:00, then a run that asked for 02:00:00 (transformation_fidelity A25, 2026-09-25)
        record(spool, "2026-09-24_j", "31_a25.R", "TIMEOUT", time_="01:00:00")
        record(spool, "2026-09-25_j", "31_a25.R", "COMPLETED", time_="02:00:00", elapsed="00:02:00")
        # out of memory at 2G, then three runs whose max RSS (3G) calls for more than the doubled 4G
        record(spool, "2026-09-20_k", "32_grow.R", "OUT_OF_MEMORY", mem="2G")
        for i in range(3):
            record(spool, f"2026-09-2{i + 1}_k", "32_grow.R", "COMPLETED", mem="4G", rss=f"{3 * 1024 * 1024}K")
        record(spool, "2026-09-22_l", "33_nojob.R", "COMPLETED", job_yaml=False)
        # RES-C14: one completed run at 1 core of 4 is enough to propose CPUs, and only CPUs
        record(spool, "2026-09-22_m", "34_once.R", "COMPLETED", cpu_time="10:00.000")
        # RES-C15: 1.5 cores over three runs: +25% gives 2, where +50% gave 3
        for i in range(3):
            record(spool, f"2026-09-2{i}_n", "35_headroom.R", "COMPLETED", cpu_time="15:00.000")
        # RES-C16: 3.4 cores of 4 (85%) is not lowered
        for i in range(3):
            record(spool, f"2026-09-2{i}_o", "36_threads.R", "COMPLETED", cpu_time="34:00.000")
        # RES-C17: 20 min at 8 CPUs, 0.1 core used; at 1 CPU that is 160 min, past the 45 min proposed
        for i in range(3):
            record(spool, f"2026-09-2{i}_p", "37_slower.R", "COMPLETED", cpus=8, elapsed="00:20:00", cpu_time="02:00.000")
        # RES-C18: a completed run at 6,291,296K of its 6G (Hess step 01, 2026-10-02) was bound by the limit
        # RES-C17: 5 min at 8 CPUs is 40 min at 1, past the 15 minutes its old request held and inside the kind's hour
        for i in range(3):
            record(spool, f"2026-09-2{i}_t", "43_fits.R", "COMPLETED", cpus=8, time_="00:15:00", elapsed="00:05:00", cpu_time="00:30.000")
        # RES-C19: one run past the kind is enough for a time; four times it would pass the cap
        record(spool, "2026-09-22_u", "44_once_long.R", "COMPLETED", elapsed="00:40:00")
        for i in range(3):
            record(spool, f"2026-09-2{i}_v", "45_capped.R", "COMPLETED", time_="12:00:00", elapsed="10:00:00")
        record(spool, "2026-09-22_q", "38_ceiling.R", "COMPLETED", mem="6G", rss="6291296K")
        # three runs at 98% of 6G were not bound, so they get the ordinary 50% headroom
        for i in range(3):
            record(spool, f"2026-09-2{i}_r", "39_below.R", "COMPLETED", mem="6G", rss="6186598K")
        for i in range(3):
            record(spool, f"2026-09-2{i}_h", "session", "COMPLETED", elapsed="00:20:00", cpu_time="01:00.000", kind="agent_session")
        r = subprocess.run([sys.executable, str(HERE / "tools" / "tune.py"), "--jobs", str(jobs), "--tuning", str(jobs / "tuning")], capture_output=True, text=True)
        out = r.stdout
        expect(r.returncode == 0, "tune.py runs")
        expect("brudno/08_structure.R: propose cpus 4, mem 33G, time 03:00:00" in out and "longest 42 min over 3 run(s); x4" in out, "three runs (max RSS 22G, longest 42 min) propose 33G, and 3 hours as four times the run is past the kind")
        expect("brudno/06_qc.R: 1 completed run(s), fewer than 3; no proposal" in out, "one run is too few")
        expect("brudno/20_de.R: propose cpus 4, mem 32G" in out and "out of memory at 16G; doubled" in out, "an out-of-memory run doubles the memory at once")
        expect("brudno/22_killed.R: propose" in out and "time 04:00:00" in out and "timed out at 02:00:00; doubled" in out, "a timed-out run doubles the time at once")
        expect("brudno/21_pathways.R: 0 completed run(s)" in out and "timed out" not in out.split("brudno/21_pathways.R")[1].split("\n")[0],
               "RES-C19: a timed-out run whose double is not above the kind proposes no time")
        expect("time as before" in out.split("brudno/13_detect.R")[1].split("\n")[0] and "longest" not in out.split("brudno/13_detect.R")[1].split("\n")[0],
               "RES-C19: a job that fits inside its kind gets no time, and its basis says nothing of one")
        expect("brudno/43_fits.R: propose cpus 1, mem 2G, time as before" in out,
               "RES-C17: lowering CPUs is measured against the kind's limit, not a shorter limit a record asked for")
        expect("brudno/44_once_long.R: propose cpus 4, mem as before, time 02:45:00" in out, "RES-C19: one completed run past the kind proposes a time")
        expect("brudno/45_capped.R: propose cpus 4, mem 2G, time 24:00:00" in out, "a time is never proposed above the cap")
        expect("brudno/16_tcell.R: propose cpus 2," in out and "CPU use up to 1.25 core(s) over 3 run(s); +25%" in out,
               "three runs with cpu_time (up to 12 min 30 s of CPU over 10 min, 1.25 cores) propose 2 CPUs of the 4 requested")
        expect("brudno/13_detect.R: propose cpus 1," in out and "CPU use up to 0.39 core(s)" in out, "a run at 0.39 cores proposes 1 CPU, never fewer")
        expect("brudno/17_multi.R: propose cpus 4," in out and "CPU use up to 3.00 core(s)" in out, "cpu_time as HH:MM:SS is read; 3 cores of 4 propose 4")
        expect("brudno/session: kind agent_session is not tuned per job; no proposal" in out, "an agent_session job gets no proposal")
        expect("brudno/30_ratchet.R: propose cpus 4, mem 32G" in out and "out of memory at 16G; doubled" in out,
               "memory is doubled from the failed run's request, not from a later run's larger one")
        expect("brudno/31_a25.R: propose cpus 4, mem as before, time 02:00:00" in out and "timed out at 01:00:00; doubled" in out,
               "time is doubled from the timed-out run's request; an unproposed resource prints as before, not None")
        expect("brudno/32_grow.R: propose cpus 4, mem 5G" in out and "max RSS 3.0G over 3 run(s)" in out,
               "completed runs that need more than the doubled memory raise it")
        expect("brudno/33_nojob.R: 1 completed run(s)" in out, "a spool folder without job.yaml is read from status.yaml alone")
        expect("brudno/34_once.R: propose cpus 2, mem as before, time as before" in out and "over 1 run(s); +25%" in out,
               "RES-C14: one completed run proposes CPUs, and leaves memory and time as before")
        expect("brudno/35_headroom.R: propose cpus 2," in out and "CPU use up to 1.50 core(s) over 3 run(s); +25%" in out,
               "RES-C15: 1.5 cores +25% rounds up to 2 CPUs")
        expect("brudno/36_threads.R: propose cpus 5," in out, "RES-C16: a job using 85% of its 4 CPUs is not lowered")
        expect("brudno/37_slower.R: propose cpus 1, mem 2G, time 02:45:00" in out and "time raised to 02:45:00 for 8 -> 1 CPUs" in out,
               "RES-C17: lowering 8 CPUs to 1 raises the time to fit 20 min x 8 / 1")
        expect("brudno/38_ceiling.R: propose cpus 4, mem 12G, time as before" in out and "1 completed run(s) at their memory ceiling at 6G; doubled" in out,
               "RES-C18: one completed run whose max RSS equals its 6G request doubles the memory, as a kill would")
        expect("brudno/39_below.R: propose cpus 4, mem 9G" in out and "memory ceiling" not in out.split("brudno/39_below.R")[1].split("\n")[0],
               "runs at 98% of the request are not at the ceiling and get 50% headroom")
        r = subprocess.run([sys.executable, str(HERE / "tools" / "tune.py"), "--jobs", str(jobs), "--tuning", str(jobs / "tuning"), "--skip-kind", ""], capture_output=True, text=True)
        expect("brudno/session: propose cpus 1, mem 2G, time 01:30:00" in r.stdout, "--skip-kind '' tunes sessions too")
        expect(not (settings / "brudno.yaml").exists(), "nothing is written without --write")
        expect(not (HERE / "output" / "tuning" / "settings" / "brudno.yaml").exists(), "no fixture reaches the real settings folder")
        r = subprocess.run([sys.executable, str(HERE / "tools" / "tune.py"), "--jobs", str(jobs), "--tuning", str(jobs / "tuning"), "--write"], capture_output=True, text=True)
        doc = yaml.safe_load((settings / "brudno.yaml").read_text())
        expect(doc["jobs"]["08_structure.R"]["mem"] == "33G" and doc["jobs"]["08_structure.R"]["basis"].startswith("max RSS 22.0G") and "updated" in doc["jobs"]["08_structure.R"], "--write records the entry with its basis and date")
        expect(doc["jobs"]["16_tcell.R"]["cpus"] == 2 and "CPU use" in doc["jobs"]["16_tcell.R"]["basis"], "--write records the CPUs with their basis")
        expect("session" not in doc["jobs"] and len(doc["jobs"]) == int(r.stdout.rsplit(" entr", 1)[0].rsplit("\n", 1)[1]), "one entry per proposal, none for the session")
        expect(not any("longest" in e["basis"] for n, e in doc["jobs"].items() if "time" not in e),
               "RES-C05: no entry without a time has a basis that speaks of one")
        expect("time" not in doc["jobs"]["30_ratchet.R"] and "mem" not in doc["jobs"]["31_a25.R"],
               "a resource with no proposal is left out of the entry, so the kind's default applies")
        r = subprocess.run([sys.executable, str(HERE / "tools" / "tune.py"), "--jobs", str(jobs), "--tuning", str(jobs / "tuning"), "--write"], capture_output=True, text=True)
        expect("keep cpus 4, mem 33G" in r.stdout and "keep cpus 2," in r.stdout and "0 entr" in r.stdout, "a second pass keeps the entries and writes nothing")
        record(spool, "2026-09-26_i", "30_ratchet.R", "COMPLETED", mem="32G", rss="20000000K")
        r = subprocess.run([sys.executable, str(HERE / "tools" / "tune.py"), "--jobs", str(jobs), "--tuning", str(jobs / "tuning"), "--write"], capture_output=True, text=True)
        expect("brudno/30_ratchet.R: keep cpus 4, mem 32G" in r.stdout and "0 entr" in r.stdout,
               "another run at the doubled memory does not double it again")
    with tempfile.TemporaryDirectory() as tmp:
        jobs = Path(tmp); spool = jobs / "spool" / "brudno"; settings = jobs / "tuning" / "settings"; settings.mkdir(parents=True)
        policy(jobs / "tuning")
        for i in range(3):
            record(spool, f"2026-09-2{i}_w", "50_short.R", "COMPLETED", cpu_time="05:00.000")
            record(spool, f"2026-09-2{i}_x", "51_raised.R", "COMPLETED", cpu_time="05:00.000")
        (settings / "brudno.yaml").write_text(yaml.safe_dump({"jobs": {
            "50_short.R": {"cpus": 1, "mem": "2G", "time": "00:15:00", "basis": "old"},
            "51_raised.R": {"cpus": 1, "mem": "2G", "time": "12:00:00", "basis": "old"}}}))
        r = subprocess.run([sys.executable, str(HERE / "tools" / "tune.py"), "--jobs", str(jobs), "--tuning", str(jobs / "tuning"), "--write"], capture_output=True, text=True)
        doc = yaml.safe_load((settings / "brudno.yaml").read_text())["jobs"]
        expect("time" not in doc["50_short.R"] and "00:15:00 dropped; the kind's 01:00:00 applies" in doc["50_short.R"]["basis"],
               "RES-C19: --write drops a time below the kind, which an entry would otherwise hold the job to")
        expect(doc["51_raised.R"]["time"] == "12:00:00" and "time 12:00:00 kept from the entry" in r.stdout,
               "time is never tuned down: a time above the kind stays though the runs need less")
        r = subprocess.run([sys.executable, str(HERE / "tools" / "tune.py"), "--jobs", str(jobs), "--tuning", str(jobs / "tuning"), "--write"], capture_output=True, text=True)
        expect("0 entr" in r.stdout, "the entry with its time dropped stays as it is on a second pass")
        nopolicy = jobs / "no_policy"; (nopolicy / "settings").mkdir(parents=True)
        r = subprocess.run([sys.executable, str(HERE / "tools" / "tune.py"), "--jobs", str(jobs), "--tuning", str(nopolicy), "--write"], capture_output=True, text=True)
        expect(r.returncode != 0 and "no policy.yaml" in r.stderr and not list((nopolicy / "settings").iterdir()),
               "with no policy.yaml nothing is proposed or written")
    with tempfile.TemporaryDirectory() as tmp:
        jobs = Path(tmp); (jobs / "tuning" / "settings").mkdir(parents=True)
        policy(jobs / "tuning")
        record(jobs / "spool" / "live", "2026-09-22_s", "40_new.R", "COMPLETED", cpu_time="10:00.000")
        record(jobs / "spool" / "frozen", "2026-09-22_s", "40_old.R", "COMPLETED", cpu_time="10:00.000")
        r = subprocess.run([sys.executable, str(HERE / "tools" / "tune.py"), "--jobs", str(jobs), "--tuning", str(jobs / "tuning"), "--agent", "live", "--write"], capture_output=True, text=True)
        expect("live/40_new.R: propose" in r.stdout and "frozen/" not in r.stdout and not (jobs / "tuning" / "settings" / "frozen.yaml").exists(),
               "--agent tunes and writes only the spools it names")
    test_sessions()
    print(f"\n{failed} expectation(s) failed")
    sys.exit(1 if failed else 0)


def test_sessions():
    now = time.time() * 1000
    with tempfile.TemporaryDirectory() as tmp:
        agent = Path(tmp) / "brudno"; sess = agent / "sessions"; sess.mkdir(parents=True)
        (agent / "DSB_README.md").write_text("# x\n\nsrun --pty -p interact -t 8:00:00 --job-name=brudno_Agent \\\n    --cpus-per-task=4 \\\n    --mem=16g \\\n    bash\n\nPROJECT_DIR=/x\n")
        (sess / "13.json").write_text(json.dumps({"pid": 13, "startedAt": now - 30 * 60000, "kind": "interactive", "entrypoint": "sdk-cli"}))
        (sess / "14.json").write_text(json.dumps({"pid": 14, "startedAt": now - 10 * 60000, "updatedAt": now - 5 * 60000, "status": "busy"}))
        old = sess / "9.json"; old.write_text(json.dumps({"pid": 9, "startedAt": now - 9 * 86400000}))
        stale = time.time() - 8 * 86400; os.utime(old, (stale, stale))
        (sess / "bad.json").write_text("{not json")
        queue = Path(tmp) / "queue.yaml"
        queue.write_text(yaml.safe_dump({"taken_at": "2026-09-18T17:14:09+0000", "jobs": [
            {"id": "1572798", "name": "bash", "state": "RUNNING", "node": "c0303", "elapsed": "5:18:57", "cpus": "2", "mem": "16G", "time_limit": "8:00:00", "started_at": "2026-09-18T11:55:12+0000"},
            {"id": "1593373", "name": "brudno", "state": "RUNNING", "node": "c0310", "elapsed": "0:24", "cpus": "4", "mem": "16G", "time_limit": "8:00:00", "started_at": "2026-09-18T17:13:45+0000"},
            {"id": "1593400", "name": "brudno_Agent", "state": "RUNNING", "node": "c0311", "elapsed": "1:00", "cpus": "2", "mem": "16G", "time_limit": "8:00:00", "started_at": "2026-09-18T17:13:00+0000"},
            {"id": "1591044", "name": "broker", "state": "PENDING", "node": "", "elapsed": "0:00", "cpus": "1", "mem": "1000M", "time_limit": "1-00:00:00", "started_at": None}]}))
        iso = lambda ms: datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")
        alloc = Path(tmp) / "allocations.yaml"
        alloc.write_text(yaml.safe_dump({"allocations": [
            {"id": "1570474", "name": "bash", "state": "TIMEOUT", "node": "c0409", "cpus": "4", "mem": "8G", "time_limit": "8:00:00",
             "started_at": "2026-09-18T10:51:38+0000", "ended_at": "2026-09-18T18:51:56+0000", "elapsed": "08:00:18", "max_rss": "6735592K", "cpu_time": "37:40.475"},
            {"id": "1580000", "name": "brudno", "state": "COMPLETED", "node": "c0310", "cpus": "4", "mem": "16G", "time_limit": "8:00:00",
             "started_at": "2026-09-18T12:00:00+0000", "ended_at": "2026-09-18T14:00:00+0000", "elapsed": "02:00:00", "max_rss": "4194304K", "cpu_time": "01:00:00"},
            {"id": "1590000", "name": "bash", "state": "COMPLETED", "node": "c0311", "cpus": "2", "mem": "8G", "time_limit": "8:00:00",
             "started_at": iso(now - 40 * 60000), "ended_at": iso(now - 20 * 60000), "elapsed": "00:20:00", "max_rss": "1048576K", "cpu_time": "02:00.000"}]}))
        r = subprocess.run([sys.executable, str(HERE / "tools" / "sessions.py"), "--agents", tmp, "--queue", str(queue), "--allocations", str(alloc)], capture_output=True, text=True)
        out = r.stdout
        expect(r.returncode == 0, "sessions.py runs")
        expect("  ended 1580000: COMPLETED on c0310, 4 CPU(s), 16G, limit 8:00:00, started 2026-09-18T12:00:00+0000, elapsed 02:00:00; max RSS 4.0G of 16G (25%), CPU 0.50 core(s) of 4" in out,
               "an ended allocation named after the agent's --job-name is listed under it with max RSS and cores against the request")
        expect("  ended 1590000: COMPLETED on c0311, 2 CPU(s), 8G" in out and "max RSS 1.0G of 8G (12%), CPU 0.10 core(s) of 2" in out,
               "a `bash` allocation that ran while a session of the agent started is that agent's")
        expect(f"{alloc}: 3 ended allocation(s), 1 matched to no agent" in out
               and "  bash 1570474: TIMEOUT on c0409, 4 CPU(s), 8G, limit 8:00:00, started 2026-09-18T10:51:38+0000, elapsed 08:00:18; max RSS 6.4G of 8G (80%), CPU 0.08 core(s) of 4" in out,
               "an ended allocation that no name and no session claims is listed at the end")
        expect("  allocation 1593373: RUNNING on c0310, 4 CPU(s), 16G, limit 8:00:00, started 2026-09-18T17:13:45+0000, elapsed 0:24" in out,
               "an allocation named after the agent is listed under it with its size, limit, start and elapsed")
        expect("queue at 2026-09-18T17:14:09+0000: 2 allocation(s) named after no agent" in out and "  bash 1572798: RUNNING on c0303, 2 CPU(s), 16G" in out
               and "  broker 1591044: PENDING on -, 1 CPU(s), 1000M, limit 1-00:00:00, started -, elapsed 0:00" in out,
               "allocations named after no agent are listed at the end")
        expect("  allocation 1593400: RUNNING on c0311" in out and "brudno_Agent 1593400" not in out,
               "a queued allocation named after the agent's srun --job-name, not its folder name, is listed under the agent")
        r2 = subprocess.run([sys.executable, str(HERE / "tools" / "sessions.py"), "--agents", tmp, "--queue", str(Path(tmp) / "none.yaml")], capture_output=True, text=True)
        expect(r2.returncode == 0 and "allocation 1593373" not in r2.stdout and "queue at" not in r2.stdout, "a missing queue file prints no queue")
        r3 = subprocess.run([sys.executable, str(HERE / "tools" / "sessions.py"), "--agents", tmp, "--queue", str(queue), "--allocations", str(Path(tmp) / "none.yaml")], capture_output=True, text=True)
        expect(r3.returncode == 0 and "ended" not in r3.stdout, "a missing allocations file prints no ended allocations")
        expect("brudno: 2 session(s) in 7 day(s); srun --pty -p interact -t 8:00:00 --job-name=brudno_Agent --cpus-per-task=4 --mem=16g bash" in out,
               "a continued srun line is joined and two sessions are in the window")
        expect("  13: interactive, 30 min" in out, "a file without updatedAt is timed by its modification time and labelled by kind")
        expect("  14: busy, 5 min" in out, "a file with updatedAt and status uses them")
        expect("  9:" not in out, "a file last written 8 days ago is outside the window")
        expect("unreadable: bad.json (JSONDecodeError)" in out, "a file that is not JSON is named")
        # the one-folder-per-agent tree: one home per agent, or per project for an agent that serves one
        tree = Path(tmp) / "tree"; homes = tree / "homes"
        (homes / "analysis_Brudno_InVivoCART_2026" / "sessions").mkdir(parents=True)
        (homes / "analysis_Brudno_InVivoCART_2026" / "sessions" / "21.json").write_text(json.dumps(
            {"pid": 21, "startedAt": now - 50 * 60000, "updatedAt": now - 10 * 60000, "status": "busy"}))
        (homes / "brudno" / "sessions").mkdir(parents=True)
        (homes / "brudno" / "sessions" / "22.json").write_text(json.dumps(
            {"pid": 22, "startedAt": now - 25 * 60000, "updatedAt": now - 5 * 60000, "status": "idle"}))
        (homes / "heimdall").mkdir()
        cfg = tree / "config.yaml"
        cfg.write_text(yaml.safe_dump({"projects": {"Brudno_InVivoCART_2026": {"data": "/x"}}}))
        agents = Path(tmp) / "older"; agents.mkdir()
        os.rename(agent, agents / "brudno")
        (agents / "Brudno_InVivoCART_2026" / "sessions").mkdir(parents=True)
        (agents / "Brudno_InVivoCART_2026" / "sessions" / "31.json").write_text(json.dumps(
            {"pid": 31, "startedAt": now - 15 * 60000, "updatedAt": now - 5 * 60000, "status": "busy"}))
        run = lambda *extra: subprocess.run([sys.executable, str(HERE / "tools" / "sessions.py"), "--agents", str(agents),
                                             "--queue", str(Path(tmp) / "none.yaml"), "--allocations", str(Path(tmp) / "none.yaml"), *extra],
                                            capture_output=True, text=True)
        r4 = run("--tree", str(homes), "--tree-config", str(cfg))
        t = r4.stdout
        expect(r4.returncode == 0 and "tree homes in" in t and "brudno: 2 session(s) in 7 day(s)" in t, "sessions.py reports both layouts in one run")
        expect("tree/analysis_Brudno_InVivoCART_2026: role analysis, project Brudno_InVivoCART_2026; 1 session(s) in 7 day(s)" in t
               and "  21: busy, 40 min" in t, "a home whose name ends in a project in config.yaml is read as role and project, with its sessions")
        expect("tree/brudno: role brudno, every project; 1 session(s)" in t, "a home whose name carries no project serves every project")
        expect("tree/heimdall: role heimdall, every project; no sessions folder bound" in t, "a home with no sessions folder is named as such")
        expect("in both layouts: 2 agent(s)" in t
               and "  Brudno_InVivoCART_2026 (older layout) 10 min; tree/analysis_Brudno_InVivoCART_2026 (tree) 40 min" in t
               and "  brudno (older layout) 35 min; tree/brudno (tree) 20 min" in t,
               "an agent in both layouts has its minutes under each, not one total")
        r5 = run("--tree", str(Path(tmp) / "no_tree"), "--tree-config", str(Path(tmp) / "no_tree.yaml"))
        expect(r5.returncode == 0 and "is not mounted; the tree's homes are not reported" in r5.stdout
               and "brudno: 2 session(s)" in r5.stdout and "in both layouts" not in r5.stdout,
               "without the tree the older layout is still reported")
        r6 = subprocess.run([sys.executable, str(HERE / "tools" / "sessions.py"), "--agents", str(Path(tmp) / "no_agents"),
                             "--tree", str(homes), "--tree-config", str(cfg), "--queue", str(Path(tmp) / "none.yaml")], capture_output=True, text=True)
        expect(r6.returncode == 0 and "the older layout is not reported" in r6.stdout and "tree/heimdall" in r6.stdout,
               "without the older layout the tree is still reported")


if __name__ == "__main__":
    main()
