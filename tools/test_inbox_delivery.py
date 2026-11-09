#!/usr/bin/env python3
"""An item that arrives while a session runs reaches that session.

Nothing can prompt a running Claude Code session from outside, and no hook fires on a
timer, so an inbox item written after a session started is read at one of two moments:
the next prompt the user types, or the moment the session would stop. Both are hooks
this installer writes, and both are checked here against the real scripts.

    python3 /workspace/tools/test_inbox_delivery.py
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import inbox  # noqa: E402

FAILED = []


def expect(ok, what, detail=""):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)
        if detail:
            print("      " + detail.strip().replace("\n", " | ")[:300])


def agent_folder(tmp, name):
    """An agent's folder with its channels and the two hooks written into it."""
    ws = tmp / name
    (ws / "comms" / "inbox" / "done").mkdir(parents=True)
    (ws / ".claude" / "hooks").mkdir(parents=True)
    (ws / ".claude" / "hooks" / "session_prompt.sh").write_text(inbox.PROMPT_SCRIPT)
    (ws / ".claude" / "hooks" / "session_start.sh").write_text(inbox.HOOK_SCRIPT)
    (ws / ".claude" / "hooks" / "session_stop.py").write_text(inbox.STOP_SCRIPT)
    return ws


def item(ws, name, title, when=None, machine=None, body="the body"):
    path = ws / "comms" / "inbox" / name
    addressed = f"machine: {machine}\n" if machine else ""
    path.write_text(f"---\ntitle: {title}\nfrom: meta-agent\n{addressed}---\n\n{body}\n")
    if when is not None:
        os.utime(path, (when, when))
    return path


def run_prompt(ws, sid, comms=None, machine=None):
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(ws))
    if comms:
        env["AGENT_COMMS"] = str(comms)
    env.pop("AGENT_MACHINE", None)
    if machine:
        env["AGENT_MACHINE"] = machine
    return subprocess.run(["bash", str(ws / ".claude" / "hooks" / "session_prompt.sh")],
                          input=json.dumps({"session_id": sid}),
                          capture_output=True, text=True, env=env)


def run_start(ws, sid, sessions_dir, marks, registry=None, machine=None):
    """The SessionStart hook, with the session files and the project markers where it
    looks for them. Returns its output."""
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(ws),
               CLAUDE_SESSIONS_DIR=str(sessions_dir), AGENT_PROJECT_MARKS=str(marks))
    env.pop("AGENT_MACHINE", None)
    if machine:
        env["AGENT_MACHINE"] = machine
    if registry:
        env["AGENT_PROJECT_REGISTRY"] = str(registry)
    else:
        env.pop("AGENT_PROJECT_REGISTRY", None)
    r = subprocess.run(["bash", str(ws / ".claude" / "hooks" / "session_start.sh")],
                       input=json.dumps({"session_id": sid}),
                       capture_output=True, text=True, env=env)
    return r.stdout + r.stderr


def session_file(sessions_dir, sid, pid, age_min=1):
    sessions_dir.mkdir(parents=True, exist_ok=True)
    now = time.time()
    (sessions_dir / f"{pid}.json").write_text(json.dumps(
        {"sessionId": sid, "pid": pid, "status": "busy",
         "startedAt": int((now - age_min * 60) * 1000),
         "updatedAt": int((now - age_min * 60) * 1000)}))


def registry_for(tmp, short):
    f = tmp / f"registry_{short}.yaml"
    f.write_text(f"short: {short}\njob_system: true\nagents:\n- name: transformation_fidelity\n  short: transform\n")
    return f


def run_stop(ws, sid, sessions_dir, started, marker_dir, machine=None):
    """The Stop hook, with this session's start time where it looks for it."""
    (sessions_dir).mkdir(parents=True, exist_ok=True)
    (sessions_dir / "13.json").write_text(json.dumps(
        {"sessionId": sid, "pid": 13, "status": "idle",
         "startedAt": int(started * 1000), "updatedAt": int(time.time() * 1000)}))
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(ws),
               CLAUDE_SESSIONS_DIR=str(sessions_dir), TMPDIR=str(marker_dir))
    env.pop("SLURM_JOB_ID", None)
    env.pop("AGENT_MACHINE", None)
    if machine:
        env["AGENT_MACHINE"] = machine
    return subprocess.run([sys.executable, str(ws / ".claude" / "hooks" / "session_stop.py")],
                          input=json.dumps({"session_id": sid}),
                          capture_output=True, text=True, env=env)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)

        print("the next prompt names what arrived")
        ws = agent_folder(tmp, "prompt_agent")
        item(ws, "2026-10-27_a_new_item.md", "Repin the lock and say so")
        got = run_prompt(ws, "sid-one")
        expect("Repin the lock and say so" in got.stdout,
               "an item is named with the next prompt, by title", got.stdout)
        expect("2026-10-27_a_new_item.md" in got.stdout,
               "and by its path, so it can be read in full", got.stdout)
        again = run_prompt(ws, "sid-one")
        expect(again.stdout.strip() == "",
               "the same session is not told twice", again.stdout)
        other = run_prompt(ws, "sid-two")
        expect("Repin the lock" in other.stdout,
               "another session of the same agent is told", other.stdout)

        print("\nthe channels the run command names")
        ws2 = agent_folder(tmp, "domain_agent")
        elsewhere = tmp / "its_own_folder"
        (elsewhere / "inbox").mkdir(parents=True)
        item_path = elsewhere / "inbox" / "2026-10-27_in_the_one_inbox.md"
        item_path.write_text("---\ntitle: An item in the one inbox\n---\n\nbody\n")
        item(ws2, "2026-10-27_beside_the_work.md", "An item beside the work")
        got = run_prompt(ws2, "sid-three", comms=elsewhere)
        expect("An item in the one inbox" in got.stdout,
               "an agent with one inbox elsewhere is told about that one", got.stdout)
        expect("An item beside the work" not in got.stdout,
               "and not about the folder beside its work", got.stdout)

        print("\nthe moment the session would stop")
        ws3 = agent_folder(tmp, "stopping_agent")
        started = time.time() - 600
        sessions = tmp / "sessions3"
        markers = tmp / "markers3"
        markers.mkdir()
        old_item = item(ws3, "2026-10-27_read_at_the_start.md", "An item the session began with",
                        when=started - 60)
        got = run_stop(ws3, "sid-four", sessions, started, markers)
        expect("AN INBOX ITEM ARRIVED" not in (got.stdout + got.stderr),
               "an item the session started with is not handed back",
               got.stdout + got.stderr)
        item(ws3, "2026-10-27_arrived_midway.md", "Repin the lock to v0.1.8",
             when=time.time())
        got = run_stop(ws3, "sid-four", sessions, started, markers)
        blocked = got.returncode == 2 or "AN INBOX ITEM ARRIVED" in (got.stdout + got.stderr)
        expect(blocked, "an item that arrived mid-session is handed over before the end",
               got.stdout + got.stderr)
        expect("Repin the lock to v0.1.8" in (got.stdout + got.stderr),
               "with its title", got.stdout + got.stderr)
        expect("2026-10-27_read_at_the_start.md" not in (got.stdout + got.stderr),
               "and only it, not the one the session already had",
               got.stdout + got.stderr)
        again = run_stop(ws3, "sid-four", sessions, started, markers)
        expect("AN INBOX ITEM ARRIVED" not in (again.stdout + again.stderr),
               "and the session is let go the second time, so nothing loops",
               again.stdout + again.stderr)
        expect(old_item.exists(), "no hook moves or deletes an item")

        # The session-start collision check: one Claude home serves the same evaluator in
        # every project, so a session of it on another project is not a second writer.
        print("\nanother session of this agent, and of this agent on another project")
        ws4 = agent_folder(tmp, "transform")
        starts = tmp / "sessions_start"
        marks = tmp / "project_marks"
        brudno = registry_for(tmp, "brudno")
        dotti = registry_for(tmp, "dotti")
        got = run_start(ws4, "sid-one", starts, marks, registry=dotti)
        expect("ANOTHER SESSION" not in got,
               "a session with no other session running is told nothing", got)
        expect(any(f.read_text() == "dotti" for f in marks.iterdir()),
               "and it records the project it is bound to",
               str(sorted(f.name for f in marks.iterdir())))
        # Another session of the same agent: its own start wrote a marker under its
        # process, which is what this session reads to tell which project it serves.
        session_file(starts, "sid-dotti", 99991)
        (marks / "pid-99991").write_text("dotti")
        got = run_start(ws4, "sid-two", starts, marks, registry=brudno)
        expect("ANOTHER SESSION" not in got,
               "a session of the same agent on another project is passed over", got)
        (marks / "pid-99991").write_text("brudno")
        got = run_start(ws4, "sid-three", starts, marks, registry=brudno)
        expect("ANOTHER SESSION" in got and "project brudno" in got,
               "a session of this agent on this project is reported, with its project", got)
        (marks / "pid-99991").write_text("")
        got = run_start(ws4, "sid-four", starts, marks, registry=brudno)
        expect("ANOTHER SESSION" in got and "project not recorded" in got,
               "a session that recorded no project is reported, as before", got)
        got = run_start(ws4, "sid-five", starts, marks, registry=None)
        expect("ANOTHER SESSION" in got,
               "and an agent with no project of its own reads every recent session", got)

        # One inbox is shared between machines: this agent's own is tracked in a
        # repository every machine clones, so an item names the machine that can do it,
        # and an item for another machine is named and not printed in full.
        print("\nan item addressed to one machine, in an inbox every machine reads")
        ws5 = agent_folder(tmp, "machine_agent")
        starts5 = tmp / "sessions_machine"
        marks5 = tmp / "marks_machine"
        item(ws5, "2026-11-08_the_story_commit_page.md", "Draw the story commit page",
             machine="mac", body="work for the Mac")
        item(ws5, "2026-11-08_the_filesystem_map_rows.md", "Clear the machine-folder rows",
             machine="longleaf", body="work for the cluster")
        item(ws5, "2026-11-08_the_machine_names_record.md", "Record the machine names",
             body="work for either")
        got = run_start(ws5, "sid-mac", starts5, marks5, machine="mac")
        expect("work for the Mac" in got,
               "an item for this machine is printed in full", got)
        expect("work for either" in got,
               "and so is one that names no machine", got)
        expect("work for the cluster" not in got,
               "while an item for another machine is not", got)
        expect("ADDRESSED TO ANOTHER MACHINE" in got and "[for longleaf]" in got,
               "which is named instead, with the machine it is for", got)
        expect("2 item(s) pending for this machine" in got,
               "and the count is of what this machine has to do", got)
        got = run_start(ws5, "sid-longleaf", starts5, marks5, machine="longleaf")
        expect("work for the cluster" in got and "work for the Mac" not in got,
               "the other machine reads the other item", got)
        got = run_start(ws5, "sid-nameless", starts5, marks5)
        expect("work for the Mac" in got and "work for the cluster" in got,
               "a machine with no name reads every item", got)
        expect("THIS MACHINE HAS NO NAME" in got,
               "and is told that its name did not reach it", got)

        ws6 = agent_folder(tmp, "machine_prompt_agent")
        item(ws6, "2026-11-08_a_cluster_only_pass.md", "Run the rule-file pass",
             machine="longleaf")
        got = run_prompt(ws6, "sid-p-mac", machine="mac")
        expect("AN INBOX ITEM HAS ARRIVED" not in got.stdout,
               "an item for another machine is not handed to the next prompt",
               got.stdout + got.stderr)
        expect("addressed to another machine" in got.stdout,
               "and is named once so that it is not invisible",
               got.stdout + got.stderr)

        ws7 = agent_folder(tmp, "machine_stop_agent")
        started7 = time.time() - 600
        sessions7 = tmp / "sessions_machine_stop"
        markers7 = tmp / "markers_machine_stop"
        markers7.mkdir()
        item(ws7, "2026-11-08_a_cluster_only_release.md", "Cut the job system release",
             machine="longleaf", when=time.time())
        got = run_stop(ws7, "sid-s-mac", sessions7, started7, markers7, machine="mac")
        expect("AN INBOX ITEM ARRIVED" not in (got.stdout + got.stderr),
               "an item for another machine does not hold this session open",
               got.stdout + got.stderr)
        markers8 = tmp / "markers_machine_stop_two"
        markers8.mkdir()
        got = run_stop(ws7, "sid-s-longleaf", sessions7, started7, markers8,
                       machine="longleaf")
        expect("AN INBOX ITEM ARRIVED" in (got.stdout + got.stderr) or got.returncode == 2,
               "and does hold open the session on the machine it names",
               got.stdout + got.stderr)

        # The address an answer goes back to: an item carries the machine it was
        # written on, because the item an answer closes is moved into done/ by the
        # machine that did it and nobody reads a closed item.
        ws8 = tmp / "ws_from_machine"
        (ws8 / "comms" / "inbox").mkdir(parents=True)
        os.environ["AGENT_MACHINE"] = "mac"
        inbox.add(ws8, "An item written on the Mac", "the body", "when-convenient",
                  machine="longleaf")
        wrote = sorted((ws8 / "comms" / "inbox").glob("*.md"))[-1].read_text()
        expect("from_machine: mac" in wrote,
               "an item records the machine it was written on, as the reply address",
               wrote.split("---")[1] if "---" in wrote else wrote)
        expect("machine: longleaf" in wrote,
               "and still records the machine it is addressed to", wrote)
        os.environ["AGENT_MACHINE"] = "Not A Name"
        inbox.add(ws8, "An item written where the name is malformed", "the body",
                  "when-convenient")
        wrote = sorted((ws8 / "comms" / "inbox").glob("*.md"))[-1].read_text()
        expect("from_machine:" not in wrote,
               "a malformed machine name writes no reply address rather than refusing "
               "to write the item", wrote)
        os.environ.pop("AGENT_MACHINE", None)
        inbox.add(ws8, "An item written on a machine with no name", "the body",
                  "when-convenient")
        wrote = sorted((ws8 / "comms" / "inbox").glob("*.md"))[-1].read_text()
        expect("from_machine:" not in wrote,
               "and a machine with no name writes none either", wrote)

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("all passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
