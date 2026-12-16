#!/usr/bin/env python3
"""Self-test of tools/caps.py: a window with too few records says so, and draws no chart (RES-U08).

    python3 tools/test_caps.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def record(jobs, jid):
    d = jobs / "spool" / "live" / jid; d.mkdir(parents=True)
    (d / "job.yaml").write_text(yaml.safe_dump({"job_id": jid, "name": "step.R", "kind": "r_step"}))
    (d / "status.yaml").write_text(yaml.safe_dump({
        "state": "COMPLETED", "name": "step.R", "requested": {"cpus": 2, "mem": "6G", "time": "08:00:00"},
        "max_rss": "1000000K", "elapsed": "00:10:00", "cpu_time": "05:00.000"}))


def caps(jobs, loads, out, *window):
    return subprocess.run([sys.executable, str(HERE / "caps.py"), "--jobs", str(jobs), "--skill-loads", str(loads),
                           "--out", str(out), *window], capture_output=True, text=True)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp); jobs = tmp / "jobs"; out = tmp / "reports"; out.mkdir()
        (jobs / "spool").mkdir(parents=True)
        loads = tmp / "skills.jsonl"; loads.write_text("")
        r = caps(jobs, loads, out, "--since", "2026-01-01", "--until", "2026-01-02")
        expect(r.returncode == 0, "no job record and no skill row in the window ends cleanly")
        for p in ("memory", "cpu", "time", "skills"):
            expect(f"too few records for the {p} chart: 0 mark(s)" in r.stdout, f"the {p} chart is reported as not drawn")
        expect(not list(out.iterdir()), "nothing is written for an empty window")

        record(jobs, "20260101_000000_a")
        loads.write_text("".join(json.dumps(x) + "\n" for x in [
            {"skill": "one", "chars": 100, "agent": "a", "session": "s", "at": "2026-01-01T00:00:00+00:00"},
            {"skill": "two", "chars": 200, "agent": "a", "session": "s", "at": "2026-01-01T00:00:00+00:00"}]))
        r = caps(jobs, loads, out, "--since", "2026-01-01", "--until", "2026-01-01")
        expect(r.returncode == 0, "one run in the window ends cleanly")
        expect("too few records for the memory chart: 1 mark(s)" in r.stdout, "a chart of one mark is not drawn")
        expect(sorted(p.name for p in out.iterdir()) == ["2026-01-01_caps_skills.png", "2026-01-01_caps_skills.svg"],
               "the resource with enough records still gets its SVG and PNG")

        record(jobs, "20260102_000000_a")
        r = caps(jobs, loads, out, "--since", "2026-01-01", "--until", "2026-01-02")
        expect(r.returncode == 0 and "too few" not in r.stdout, "two runs draw every chart")
        expect(len(list(out.glob("2026-01-02_caps_*.png"))) == 4 and len(list(out.glob("2026-01-02_caps_*.svg"))) == 4,
               "four charts, each as SVG and PNG")
    print(f"\n{failed} expectation(s) failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
