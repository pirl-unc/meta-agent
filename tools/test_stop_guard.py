#!/usr/bin/env python3
"""The Stop hook that catches work a session would abandon by ending.

Each case runs the installed hook against a background process of this test's
own making: a sleep whose stdout is a `tasks/*.output` file, which is what a
Claude Code background task looks like from /proc.

    python3 tools/test_stop_guard.py
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import inbox  # noqa: E402

FAILED = []


def expect(ok: bool, what: str, detail: str = "") -> None:
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)
        if detail:
            print("      got: " + detail.strip().replace("\n", " | ")[:300])


def pids_in(out: str) -> set:
    return set(re.findall(r"^\s*pid (\d+),", out, re.M))


def run(script: pathlib.Path, ws: pathlib.Path, unattended: bool, sid: str):
    env = dict(os.environ)
    env.pop("SLURM_JOB_ID", None)
    if unattended:
        env["SLURM_JOB_ID"] = "999999"
    env["CLAUDE_PROJECT_DIR"] = str(ws)
    env["TMPDIR"] = str(ws.parent)      # its own marker directory
    return subprocess.run([sys.executable, str(script)],
                          input=json.dumps({"session_id": sid}),
                          capture_output=True, text=True, env=env)


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        ws = pathlib.Path(tmp) / "workspace"
        (ws / "meta_comms" / "outbox").mkdir(parents=True)
        script = ws / "session_stop.py"
        script.write_text(inbox.STOP_SCRIPT)

        # Whatever else this session is doing has its own background tasks —
        # a pipe into `tee`, an editor — and they are real. The test measures
        # against that baseline rather than against silence, so it reads the
        # same whether or not the developer piped its output.
        base = run(script, ws, True, "baseline-" + str(os.getpid()))
        ambient = pids_in(base.stderr)
        expect(base.returncode in (0, 2) and (not ambient) == (not base.stderr.strip()),
               "with nothing of its own running, the guard reports only what is",
               f"rc={base.returncode} {base.stderr}")

        # a background task: a process whose stdout is a tasks/*.output file
        tasks = pathlib.Path(tmp) / "claude-1" / "-workspace" / "s1" / "tasks"
        tasks.mkdir(parents=True)
        out = (tasks / "babc123.output").open("w")
        proc = subprocess.Popen(["sleep", "90"], stdout=out, stderr=subprocess.DEVNULL)
        time.sleep(0.3)
        try:
            r = run(script, ws, True, "batch-" + str(os.getpid()))
            expect(r.returncode == 2,
                   "an unattended session is stopped from ending the first time",
                   f"rc={r.returncode} {r.stderr}")
            expect(str(proc.pid) in pids_in(r.stderr),
                   "the task this test started is one of the processes found")
            expect("sleep 90" in r.stderr and str(proc.pid) in r.stderr,
                   "the message names the process that would be killed")
            expect("job system" in r.stderr and "do not wait" in r.stderr.lower(),
                   "the message says where the work belongs instead")
            expect(not list((ws / "meta_comms" / "outbox").glob("*.md")),
                   "nothing is reported upward while the session can still fix it")

            r = run(script, ws, True, "batch-" + str(os.getpid()))
            expect(r.returncode == 0,
                   "the second stop lets the session end, so it cannot loop")
            items = list((ws / "meta_comms" / "outbox").glob("*.md"))
            expect(len(items) == 1 and "sleep 90" in items[0].read_text(),
                   "a session that ends anyway leaves the Meta-Agent a record")

            r = run(script, ws, False, "interactive-" + str(os.getpid()))
            expect(r.returncode == 0 and "sleep 90" in r.stderr,
                   "an interactive session is told but never blocked")

            # the hook's own children are not mistaken for abandoned work
            expect("session_stop" not in r.stderr and "python3 -" not in r.stderr,
                   "the guard does not report itself")
        finally:
            proc.kill()
            proc.wait()
            out.close()

        r = run(script, ws, True, "quiet2-" + str(os.getpid()))
        expect(str(proc.pid) not in pids_in(r.stderr),
               "once the work is gone the guard stops naming it",
               r.stderr)

    if FAILED:
        print(f"\n{len(FAILED)} failed")
        return 1
    print("\nall passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
