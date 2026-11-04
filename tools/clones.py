#!/usr/bin/env python3
"""Which session slot an agent's next session takes, and what it may write.

One agent can have several sessions open at once: one that does the work and
others that read, answer and queue. Which one a session is cannot be decided
inside the container, because write access is a bind and binds are fixed when
the container starts. So the launcher asks this tool first, and builds its bind
list from the answer.

    clones.py claim SETUP --home DIR   take the next free slot, print its name
    clones.py next SETUP --home DIR    which slot that would be, claiming nothing
    clones.py list SETUP               every slot, who holds it, when it spoke
    clones.py release SETUP NAME       give a slot back

`SETUP` is the agent's own directory on the host, the one holding `claude_home/`
and the workspace. `--home` is the `claude_home/` the new session will write to,
which is how this tool later tells whether that session is still alive: the same
signal `live_sessions.py` reads, a session file and the transcript it writes on
every tool call.

The first slot is the primary and is the only one with the agent's usual write
access. Whether a slot is taken is read from the Slurm queue, never from how long
a session has been quiet (the user, 2026-10-19). Every session runs in a Slurm
job: a terminal start in the allocation `agent` makes for it, a phone start as a
batch job, and each is renamed `<short>-<slot>` or `<short>-<slot>-job` once it
has its slot (D-288). So a slot is taken while the queue holds the job its claim
records, or any job carrying that slot's name, which is how a session the broker
started, which claims nothing, still holds the first slot as `hess-pm-1-job`.
A claim with no job is asked about by its launcher's pid, on the host it names.
Where the queue cannot be read at all, inside a container, a claim is taken to
hold: a start that cannot see is made a reader rather than a second writer. A
slot that is taken again says which test answered rather than doing it quietly.
Claims are created with an exclusive create, so two launches in the same second
cannot take one slot.

The names come from `clone_names.yaml` beside this file: an ordered list per
theme, a default theme, and an override per agent. Changing what the slots are
called is editing that file, and nothing else reads those words.
"""
import argparse
import getpass
import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import time

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from comms import clones_dir

NAMES = pathlib.Path(__file__).resolve().parent / "clone_names.yaml"
HOSTNAME = socket.gethostname()
# A container keeps the host's name and has a process table of its own, so a pid
# asked about from inside one is answered about the wrong processes.
IN_CONTAINER = bool(os.environ.get("APPTAINER_CONTAINER") or os.environ.get("SINGULARITY_CONTAINER"))


def queue():
    """Every job of this user that Slurm holds, as {job id: job name}, or None.

    None means the queue could not be read: no `squeue` (a container, where
    `--cleanenv` strips Slurm and the image carries none of it) or a controller
    that did not answer. One listing serves every slot, so the id a claim
    records and the names the slots go by are read from the same moment.
    """
    exe = shutil.which("squeue")
    if not exe:
        return None
    user = os.environ.get("USER") or getpass.getuser()
    try:
        r = subprocess.run([exe, "-h", "-u", user, "-o", "%i|%j"],
                           capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    jobs = {}
    for line in r.stdout.splitlines():
        jid, _, name = line.strip().partition("|")
        if jid:
            jobs[jid] = name
    return jobs


def pid_alive(pid):
    """Whether this process is running here: True, False, or None for cannot tell."""
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True           # somebody else's, and running
    except (OSError, ValueError, TypeError):
        return None
    return True


def slot_job_names(short: str, slot: int) -> set:
    """The names a session in this slot goes by in the queue (clone_prelude.sh)."""
    base = f"{short}-{slot}".lower()
    return {base, f"{base}-job"}


def liveness(claim: dict, slot: int, short: str, jobs):
    """Whether this slot is held, and what said so.

    The queue first, by the job the claim records and by the slot's own name;
    the name is what answers for a session the broker started, which claims no
    slot, and for a claim written before claims carried a job id. The asking
    session's own job is left out, because a job submitted under a slot's name
    is still carrying that name when it starts and asks. Then the launcher's
    pid, for a claim made outside Slurm, on the host that made it. Silence is
    never asked: a session waiting for the user writes nothing for as long as
    the user is away (the user, 2026-10-19).
    """
    own = os.environ.get("SLURM_JOB_ID", "")
    job = str(claim.get("job_id") or "").strip()
    if jobs is not None:
        if short:
            names = slot_job_names(short, slot)
            for jid, name in sorted(jobs.items()):
                if jid != own and name.lower() in names:
                    return True, f"job {jid} ({name}) is in the queue"
        if job and job != own:
            if job in jobs:
                return True, f"job {job} is in the queue"
            return False, f"job {job} has left the queue"
    if not claim:
        return False, "free"
    host = str(claim.get("host") or "")
    pid = claim.get("pid")
    if pid and host == HOSTNAME and not IN_CONTAINER:
        answer = pid_alive(pid)
        if answer is True:
            return True, f"pid {pid} is running on this host"
        if answer is False:
            return False, f"pid {pid} is gone from this host"
    if jobs is None:
        return True, "the Slurm queue cannot be read here, so the claim is taken to hold"
    return False, "no job in the queue holds it, and no launcher here answers for it"


def theme_names(setup: pathlib.Path, names_file=None, theme=None) -> list:
    """The ordered slot names for this agent.

    `names_file` is resolved when it is used rather than when this module is
    imported, so the file can be pointed elsewhere by a caller or a test.
    """
    names_file = names_file or NAMES
    try:
        doc = yaml.safe_load(pathlib.Path(names_file).read_text()) or {}
    except (OSError, ValueError, yaml.YAMLError):
        doc = {}
    themes = doc.get("themes") or {}
    want = (theme or (doc.get("agents") or {}).get(setup.name)
            or doc.get("default") or "ordinal")
    out = [str(n) for n in (themes.get(want) or [])]
    if not out:
        sys.exit(f"no names for theme {want!r} in {names_file}")
    return out


def workspace_of(setup: pathlib.Path) -> pathlib.Path:
    """An agent's workspace: its own directory, or `workspace/` inside a project."""
    inner = setup / "workspace"
    return inner if inner.is_dir() else setup


def read_claim(path: pathlib.Path) -> dict:
    try:
        return yaml.safe_load(path.read_text()) or {}
    except (OSError, ValueError, yaml.YAMLError):
        return {}


def slots(setup: pathlib.Path, short=None, names_file=None, theme=None) -> list:
    """Every slot name in order, with the claim on it and whether it is held.

    `short` is the agent's short name, which the queue names its sessions by.
    When it is not given, the one an earlier claim recorded is used.
    """
    root = clones_dir(workspace_of(setup))
    names = theme_names(setup, names_file, theme)
    claims = {}
    for name in names:
        path = root / name / "claim.yaml"
        claims[name] = read_claim(path) if path.exists() else {}
    if not short:
        short = next((str(c["short"]) for c in claims.values() if c.get("short")), "")
    jobs = queue()
    out = []
    for i, name in enumerate(names):
        live, why = liveness(claims[name], i + 1, short, jobs)
        out.append({"slot": i + 1, "name": name, "path": root / name / "claim.yaml",
                    "claim": claims[name], "why": why, "live": live})
    return out


# What a Claude home has to say before Claude Code will start without asking a
# person something. `hasCompletedOnboarding` is the one that matters: without it
# the client draws "Choose the text style that looks best with your terminal"
# and waits.
FIRST_RUN_KEYS = ("hasCompletedOnboarding", "lastOnboardingVersion")


def seed_first_run(agent_home: pathlib.Path, session_home: pathlib.Path) -> None:
    """Tell a new session's Claude home that the first-run screens are answered.

    A session nobody is sitting at cannot answer them. A job of 2026-10-18 took
    a slot whose home had never been used, drew the text-style screen, spent
    three seconds of CPU in twelve minutes and reached no phone; from the
    outside it looked like a session that had started and would not connect
    (D-284).

    The answers are copied from the agent's own Claude home, which is a home the
    user has answered them in, rather than invented here. The login is not
    copied: it is the user's, and moving it is not this tool's to do.
    """
    target = session_home / ".claude.json"
    seed = {}
    try:
        seed = json.loads(target.read_text())
    except (OSError, ValueError):
        pass
    if seed.get("hasCompletedOnboarding"):
        return            # a home that has answered them keeps everything it holds
    # Merged into what is there rather than written over it: a home that was
    # started once and stalled at the first screen already holds the machine and
    # user ids that first start wrote, and they are that home's own.
    seed["hasCompletedOnboarding"] = True
    try:
        from_agent = json.loads((agent_home / ".claude.json").read_text())
        for k in FIRST_RUN_KEYS:
            if k in from_agent:
                seed[k] = from_agent[k]
    except (OSError, ValueError):
        pass          # an agent home that has not been used either: say the one thing
    target.write_text(json.dumps(seed, indent=2) + "\n")
    # The text style itself, so a session that skips the screen does not look
    # different from the one the user answered it in, and the greyed-out prompt
    # suggestions off, which the user asked for in every home (D-340): a new
    # session home is written here, so without the key it would show them. The
    # rest of that file is the model, the effort and this session's own
    # environment, and stays behind.
    try:
        theme = json.loads((agent_home / ".claude" / "settings.json").read_text()).get("theme")
    except (OSError, ValueError):
        theme = None
    seeded = {"theme": theme} if theme else {}
    seeded["promptSuggestionEnabled"] = False
    (session_home / ".claude").mkdir(parents=True, exist_ok=True)
    (session_home / ".claude" / "settings.json").write_text(
        json.dumps(seeded, indent=2) + "\n")


def logged_in(home: pathlib.Path) -> bool:
    """Whether a session starting from this Claude home has a login to use.

    Only whether a file is there. Nothing here opens one: what they hold is the
    user's, and the one thing a launcher needs to know is whether the session will
    come up asking for a login that nobody can give it.

    The home's own credentials file, and nothing else. No session is given a
    credentials file from anywhere else: a shared file bound over the place a
    session looks for its credentials is refused read-write by the image guard and
    goes stale read-only, so a login kept elsewhere answers for no slot (D-292,
    D-312). A slot is signed in once, inside itself, and reports a login from then
    on.
    """
    return (home / ".claude" / ".credentials.json").exists()


def peek(setup: pathlib.Path, home: pathlib.Path, short=None,
         names_file=None, theme=None) -> dict:
    """The slot the next session would take, claiming nothing.

    For a launcher that wants to check something about that session before it
    submits a job. `claim` is still what decides: a session starting in between
    takes the slot, and then this answer was about a slot that is now held.
    """
    for s in slots(setup, short, names_file, theme):
        if s["live"]:
            continue
        primary = s["slot"] == 1
        return {"name": s["name"], "slot": s["slot"],
                "role": "primary" if primary else "reader",
                "home": str(home if primary else reader_home(setup, s["name"]))}
    sys.exit("every slot is live: give one back with `clones.py release`, or add "
             f"more names to {names_file or NAMES}")


def reader_home(setup: pathlib.Path, name: str) -> pathlib.Path:
    return clones_dir(workspace_of(setup)) / name / "claude_home"


def reader_workspace(setup: pathlib.Path, name: str) -> pathlib.Path:
    """A reader session's own workspace: small, writable, and nothing of the
    agent's in it. The agent's repository is bound read-only beside it, so
    nothing a reader does can touch what the primary is working on."""
    return clones_dir(workspace_of(setup)) / name / "workspace"


def claim(setup: pathlib.Path, home: pathlib.Path, short=None,
          names_file=None, theme=None, job_id=None, pid=None, host=None) -> dict:
    """Take the lowest free slot. The first slot is the primary.

    `home` is the agent's own `claude_home/`, which the primary uses. A reader
    gets one of its own inside its slot folder, because two sessions writing
    one Claude home is the race this arrangement exists to avoid.

    `job_id`, `pid` and `host` are how a later launch tells whether this
    session is still running, and `short` is the name the queue knows it by. The pid
    wanted is the launcher's, which lives as long as the session does, and a
    run script passes `$$`. Nothing is recorded when no pid is given: this
    tool's own pid is dead the moment it exits, and a claim carrying it would
    read as a session that had already gone.
    """
    job_id = job_id if job_id is not None else os.environ.get("SLURM_JOB_ID", "")
    host = host if host is not None else HOSTNAME
    root = clones_dir(workspace_of(setup))
    root.mkdir(parents=True, exist_ok=True)
    for s in slots(setup, short, names_file, theme):
        if s["live"]:
            continue
        if s["claim"]:
            # The stale claim is moved aside, not written over: the move is
            # atomic, so of two launches racing for this slot exactly one
            # succeeds, and what it moved aside stays as the record of whose
            # slot it was.
            try:
                os.rename(s["path"], s["path"].with_name("claim.previous.yaml"))
            except OSError:
                continue
            print(f"reclaiming {s['name']}: {s['why']}", file=sys.stderr)
        primary = s["slot"] == 1
        s["path"].parent.mkdir(parents=True, exist_ok=True)
        ws = workspace_of(setup) if primary else reader_workspace(setup, s["name"])
        session_home = home if primary else reader_home(setup, s["name"])
        inbox = ws / "comms" / "inbox"
        if not primary:
            # The slot's own workspace: the sentinel the image's guard demands
            # of any writable mount, and an inbox of its own, which is how the
            # primary answers it.
            (inbox / "done").mkdir(parents=True, exist_ok=True)
            session_home.mkdir(parents=True, exist_ok=True)
            seed_first_run(home, session_home)
            (ws / ".allow_agent_work").touch()
        text = yaml.safe_dump({
            "name": s["name"], "slot": s["slot"],
            "role": "primary" if primary else "reader",
            "home": str(session_home), "workspace": str(ws),
            "taken_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "pid": pid or "", "host": host, "job_id": str(job_id or ""),
            "short": str(short or s["claim"].get("short") or "").lower(),
        }, sort_keys=False)
        try:
            fd = os.open(str(s["path"]), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            continue          # somebody took it between the read and the write
        with os.fdopen(fd, "w") as fh:
            fh.write(text)
        return {"name": s["name"], "slot": s["slot"],
                "role": "primary" if primary else "reader",
                "home": str(session_home), "workspace": str(ws),
                "inbox": str(inbox)}
    sys.exit("every slot is live: give one back with `clones.py release`, or add "
             f"more names to {names_file}")


def release(setup: pathlib.Path, name: str) -> None:
    """Give a slot back. The claim is moved aside rather than deleted, so the
    folder still says who held it last."""
    path = clones_dir(workspace_of(setup)) / name / "claim.yaml"
    if not path.exists():
        sys.exit(f"no claim to give back: {path}")
    os.replace(path, path.with_name("claim.previous.yaml"))
    print(f"released: {name}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("action", choices=["claim", "next", "list", "release"])
    ap.add_argument("setup", type=pathlib.Path)
    ap.add_argument("name", nargs="?", help="the slot, for `release`")
    ap.add_argument("--home", type=pathlib.Path,
                    help="the claude_home/ the new session will write to")
    ap.add_argument("--short", help="the agent's short name, which its sessions "
                                     "are called by in the queue (hess-pm, meta)")
    ap.add_argument("--names", type=pathlib.Path, default=None,
                    help=f"a names file other than {NAMES}")
    ap.add_argument("--theme", help="override the theme for this start")
    ap.add_argument("--pid", type=int, default=None,
                    help="the launcher's pid, which lives as long as the session")
    ap.add_argument("--job-id", default=None,
                    help="the Slurm job id, when the launcher has one "
                         "(the default is $SLURM_JOB_ID)")
    a = ap.parse_args(argv)
    if not a.setup.is_dir():
        sys.exit(f"not a directory: {a.setup}")

    if a.action == "next":
        if not a.home:
            sys.exit("--home is required: it is the home the primary slot uses")
        got = peek(a.setup, a.home, a.short, a.names, a.theme)
        print(f"CLONE_NAME={got['name']}")
        print(f"CLONE_SLOT={got['slot']}")
        print(f"CLONE_ROLE={got['role']}")
        print(f"CLONE_HOME={got['home']}")
        print(f"CLONE_LOGGED_IN={1 if logged_in(pathlib.Path(got['home'])) else 0}")
        return 0
    if a.action == "claim":
        if not a.home:
            sys.exit("--home is required: it is how a later start tells whether "
                     "this session is still alive")
        got = claim(a.setup, a.home, a.short, a.names, a.theme,
                    job_id=a.job_id, pid=a.pid)
        # Lines a shell reads with `eval`, which is what the launcher does.
        print(f"CLONE_NAME={got['name']}")
        # The number, not only the name: a Slurm job name has room for `hess-pm-2`
        # and not for the slot's own name, and a queue listing is read at a glance.
        print(f"CLONE_SLOT={got['slot']}")
        print(f"CLONE_ROLE={got['role']}")
        print(f"CLONE_HOME={got['home']}")
        print(f"CLONE_WORKSPACE={got['workspace']}")
        print(f"CLONE_INBOX={got['inbox']}")
        return 0
    if a.action == "release":
        if not a.name:
            sys.exit("name the slot to give back")
        release(a.setup, a.name)
        return 0
    for s in slots(a.setup, a.short, a.names, a.theme):
        if not s["claim"]:
            print(f"  free  {s['slot']}. {s['name']}")
            continue
        print(f"  {'LIVE' if s['live'] else 'stale'}  {s['slot']}. {s['name']}"
              f"  {s['claim'].get('role', '?')}  taken "
              f"{s['claim'].get('taken_at', '?')}  {s['why']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
