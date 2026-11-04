#!/usr/bin/env python3
"""Self-test for clones.py.

What it pins is the one decision this tool makes: which session may write. A
session that wrongly reads itself as the primary gets the agent's full write
access while another session already holds it, which is the race the whole
arrangement exists to stop. So: the first slot is the primary, a slot whose job
is in the Slurm queue is never reused, one whose job has left is reclaimed and
said out loud, how long a session has been quiet decides nothing, and two
launches in the same second cannot take one slot. The queue is a stub: a test
may not ask the real Slurm anything.

    python3 /workspace/tools/test_clones.py
"""
import json
import os
import pathlib
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import clones

FAILED = []

# The Slurm queue every check reads: {job id: job name}. None is a queue that
# cannot be read, as inside a container.
JOBS = {}
QUEUE = {"readable": True}
clones.queue = lambda: dict(JOBS) if QUEUE["readable"] else None
os.environ.pop("SLURM_JOB_ID", None)
_next = [1000]


def start(setup, home, **kw):
    """Claim a slot as a session in a job of its own, which stays in the queue."""
    _next[0] += 1
    jid = str(_next[0])
    JOBS[jid] = "session"
    kw.setdefault("job_id", jid)
    return clones.claim(setup, home, **kw)


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


def setup_dir(name="meta_agent"):
    root = pathlib.Path(tempfile.mkdtemp()) / name
    (root / "comms" / "clones").mkdir(parents=True)
    return root


def home_with_activity(root: pathlib.Path, when: float) -> pathlib.Path:
    """A Claude home whose session last spoke at `when`."""
    home = root / "claude_home"
    (home / ".claude" / "sessions").mkdir(parents=True, exist_ok=True)
    (home / ".claude" / "sessions" / "1.json").write_text(
        json.dumps({"sessionId": "abc", "pid": 1, "status": "busy",
                    "updatedAt": int(when * 1000)}))
    return home


def main():
    # The slot names belong to the reader, who renames them whenever he likes
    # (clone_names.yaml). This test writes its own and makes it the default for
    # the module, so what it measures is which session may write rather than
    # what that session is called.
    ordinal = pathlib.Path(tempfile.mkdtemp()) / "ordinal.yaml"
    ordinal.write_text("default: ordinal\nagents: {}\nthemes:\n"
                       "  ordinal: [primary, secondary, tertiary, quaternary]\n")
    clones.NAMES = ordinal

    # 1. The first session is the primary; the second is not.
    s = setup_dir()
    h1 = home_with_activity(s / "one", time.time())
    first = start(s, h1)
    expect(first["name"] == "primary" and first["role"] == "primary",
           f"the first session takes the first slot and is the primary: {first}")
    h2 = home_with_activity(s / "two", time.time())
    second = start(s, h2)
    expect(second["name"] == "secondary" and second["role"] == "reader",
           f"the second takes the next slot and reads: {second}")
    expect(pathlib.Path(second["inbox"]).is_dir(),
           "and it is given an inbox of its own")
    expect(pathlib.Path(second["workspace"]).name == "workspace"
           and "clones/secondary" in second["workspace"],
           f"a reader works in a workspace of its own, not the agent's: "
           f"{second['workspace']}")
    expect((pathlib.Path(second["workspace"]) / ".allow_agent_work").exists(),
           "which carries the sentinel the image's guard demands")
    expect(second["home"] != first["home"]
           and first["home"] == str(h1),
           "the primary keeps the agent's Claude home and a reader gets its own")

    # 2. A slot whose job is in the queue is never handed out again.
    third = start(s, home_with_activity(s / "three", time.time()))
    expect(third["name"] == "tertiary",
           f"a slot is not reused while its job is in the queue: {third}")

    # 3. Quiet decides nothing, either way (the user, 2026-10-19).
    quiet = setup_dir()
    start(quiet, home_with_activity(quiet / "idle", time.time() - 60 * 60 * 5),
          host="elsewhere")
    nxt = start(quiet, home_with_activity(quiet / "new", time.time()))
    expect(nxt["name"] == "secondary",
           "a session silent for five hours holds its slot while its job is queued")
    ended = setup_dir()
    clones.claim(ended, home_with_activity(ended / "a", time.time()),
                 job_id="77", host="elsewhere")          # 77 is not in the queue
    back = start(ended, home_with_activity(ended / "b", time.time()))
    expect(back["name"] == "primary" and back["role"] == "primary",
           "a session that spoke a moment ago gives its slot up once its job has "
           "left the queue, and the slot is taken back as the primary")

    # 4. The broker's session claims no slot, and holds the first one by its name.
    named = setup_dir()
    JOBS["5641528"] = "hess-pm-1-job"
    got = start(named, home_with_activity(named / "a", time.time()), short="hess-pm")
    expect(got["name"] == "secondary",
           f"a job called hess-pm-1-job holds the first slot with no claim on it: {got}")
    expect(clones.peek(named, named / "x", short="Hess-PM")["name"] == "tertiary",
           "the short name is read without regard to case")
    del JOBS["5641528"]

    # 5. An old claim with no job id is held by a job carrying its slot's name,
    #    and free once there is none: the Hess manager's claim of 2026-10-17.
    old = setup_dir()
    (clones.clones_dir(old) / "primary").mkdir(parents=True)
    (clones.clones_dir(old) / "primary" / "claim.yaml").write_text(
        "name: primary\nslot: 1\nrole: primary\ntaken_at: 2026-10-17T17:00:42-0400\n"
        "pid: 1851153\n")
    JOBS["5641528"] = "hess-pm-1-job"
    expect(clones.peek(old, old / "h", short="hess-pm")["role"] == "reader",
           "while the broker's session runs, the old claim's slot is held")
    del JOBS["5641528"]
    expect(clones.peek(old, old / "h", short="hess-pm")["role"] == "primary",
           "and when it has ended, the slot is free, however recently anything was written")

    # 5b. A job asks with its own id left out: a job submitted under a slot's name
    #     still carries that name when it starts and claims.
    own = setup_dir()
    JOBS["5650000"] = "hess-pm-2-job"
    os.environ["SLURM_JOB_ID"] = "5650000"
    start(own, home_with_activity(own / "a", time.time()), short="hess-pm")
    mine = clones.claim(own, home_with_activity(own / "b", time.time()), short="hess-pm")
    os.environ.pop("SLURM_JOB_ID")
    del JOBS["5650000"]
    expect(mine["name"] == "secondary",
           f"a job named for slot 2 is not pushed off slot 2 by its own name: {mine}")

    # 5c. A queue that cannot be read holds every claim: a start that cannot see
    #     is made a reader rather than a second writer.
    blind = setup_dir()
    clones.claim(blind, home_with_activity(blind / "a", time.time() - 60 * 60 * 24),
                 job_id="77", host="elsewhere")
    QUEUE["readable"] = False
    nxt8 = clones.claim(blind, home_with_activity(blind / "b", time.time()))
    QUEUE["readable"] = True
    expect(nxt8["name"] == "secondary",
           "with no queue to read, an existing claim holds its slot")

    # 6. Giving a slot back frees it, and only it.
    clones.release(s, "primary")
    after = start(s, home_with_activity(s / "four", time.time()))
    expect(after["name"] == "primary",
           "a released slot is the next one handed out")

    # 6. The names come from the file, and an agent can have its own theme.
    names = pathlib.Path(tempfile.mkdtemp()) / "names.yaml"
    names.write_text(
        "default: ordinal\nagents:\n  meta_agent: bobiverse\n"
        "themes:\n  ordinal: [primary, secondary]\n  bobiverse: [Bob, Riker]\n")
    themed = setup_dir("meta_agent")
    got = start(themed, home_with_activity(themed / "x", time.time()),
                       names_file=names)
    expect(got["name"] == "Bob",
           f"an agent named in the file takes its own theme: {got}")
    other = setup_dir("presenter_agent")
    got2 = start(other, home_with_activity(other / "x", time.time()),
                        names_file=names)
    expect(got2["name"] == "primary",
           f"and an agent that is not named takes the default: {got2}")
    expect(clones.theme_names(themed, names, theme="ordinal")[0] == "primary",
           "a theme named at the start overrides both")

    # 7. Running out of names is said, not wrapped around.
    small = setup_dir("presenter_agent")
    start(small, home_with_activity(small / "a", time.time()), names_file=names)
    start(small, home_with_activity(small / "b", time.time()), names_file=names)
    try:
        start(small, home_with_activity(small / "c", time.time()),
                     names_file=names)
        expect(False, "a third session with two names refuses rather than reusing one")
    except SystemExit as exc:
        expect("every slot is live" in str(exc),
               "a third session with two names refuses rather than reusing one")

    # 8. A new session's Claude home is told the first-run screens are answered.
    #    Without this a job took a slot whose home had never been used, drew
    #    Claude Code's text-style screen and waited for an answer nobody could
    #    give: it looked like a session that had started and would not connect.
    firstrun = setup_dir()
    agent_home = home_with_activity(firstrun / "agent", time.time())
    (agent_home / ".claude.json").write_text(json.dumps(
        {"hasCompletedOnboarding": True, "lastOnboardingVersion": "2.1.285",
         "oauthAccount": {"emailAddress": "someone@example.com"}}))
    (agent_home / ".claude" / "settings.json").write_text(
        json.dumps({"theme": "dark", "model": "claude-opus-5"}))
    start(firstrun, agent_home)
    # The agent's own home every time, as every run script passes it: the slot a
    # session takes is decided from the claim it finds, not from this argument.
    reader = start(firstrun, agent_home)
    seeded = json.loads((pathlib.Path(reader["home"]) / ".claude.json").read_text())
    expect(seeded.get("hasCompletedOnboarding") is True,
           f"a reader's new Claude home says the first-run screens are answered: {seeded}")
    expect(seeded.get("lastOnboardingVersion") == "2.1.285",
           "and says which version answered them, copied from the agent's own home")
    expect("oauthAccount" not in seeded,
           "and carries nothing of the login, which is the user's to give")
    settings = json.loads((pathlib.Path(reader["home"]) / ".claude"
                           / "settings.json").read_text())
    expect(settings == {"theme": "dark", "promptSuggestionEnabled": False},
           f"the text style is copied, the prompt suggestions are off, and "
           f"nothing else of that file comes with them: {settings}")
    expect(not clones.logged_in(pathlib.Path(reader["home"])),
           "and the home reports no login, which is what a launcher checks")
    (pathlib.Path(reader["home"]) / ".claude" / ".credentials.json").write_text("{}")
    expect(clones.logged_in(pathlib.Path(reader["home"])),
           "a home holding credentials reports a login")

    # 8b. A slot holds its own login, because every session a launcher starts is
    #     remote-controlled and Claude Code opens Remote Control only for a browser
    #     sign-in (D-292), and no credentials file is bound into a session at all
    #     (D-312). So a brand-new slot reports none and a launcher refuses to submit
    #     for it (D-284).
    never = setup_dir()
    never_agent = home_with_activity(never / "agent", time.time())
    (never_agent / ".claude.json").write_text(json.dumps({"hasCompletedOnboarding": True}))
    start(never, never_agent)
    fresh_slot = pathlib.Path(start(never, never_agent)["home"])
    expect(not clones.logged_in(fresh_slot),
           "a brand-new slot's home has no login of its own")
    # A login kept anywhere else answers for no slot, because no session is given a
    # credentials file from anywhere else: bound read-write the image guard refuses
    # it and bound read-only it cannot take a refreshed token (D-312). One shared
    # file answered here for part of 2026-10-19 (D-290, D-293) and no longer does.
    elsewhere = never / "a_login_kept_elsewhere" / ".credentials.json"
    elsewhere.parent.mkdir(parents=True, exist_ok=True)
    elsewhere.write_text('{"claudeAiOauth": {"refreshToken": "x"}}')
    for var in ("CLONE_LOGIN", "AGENT_RESOURCES_DIR"):
        os.environ[var] = str(elsewhere if var == "CLONE_LOGIN" else elsewhere.parent)
    try:
        expect(not clones.logged_in(fresh_slot),
               "a login kept elsewhere answers for no slot, however a launcher names it")
    finally:
        for var in ("CLONE_LOGIN", "AGENT_RESOURCES_DIR"):
            os.environ.pop(var, None)
    (fresh_slot / ".claude").mkdir(parents=True, exist_ok=True)
    (fresh_slot / ".claude" / ".credentials.json").write_text("{}")
    expect(clones.logged_in(fresh_slot),
           "a slot signed in once reports a login from then on")

    # 9. A home that has been used already is left exactly as it is.
    kept = setup_dir()
    kept_agent = home_with_activity(kept / "agent", time.time())
    (kept_agent / ".claude.json").write_text(json.dumps({"hasCompletedOnboarding": True}))
    start(kept, kept_agent)
    r2 = start(kept, kept_agent)
    (pathlib.Path(r2["home"]) / ".claude.json").write_text(
        json.dumps({"mine": 1, "hasCompletedOnboarding": True}))
    clones.release(kept, "secondary")
    r3 = start(kept, kept_agent)
    expect(r3["home"] == r2["home"], "the slot's home is the slot's, every start")
    expect(json.loads((pathlib.Path(r3["home"]) / ".claude.json").read_text())
           == {"mine": 1, "hasCompletedOnboarding": True},
           "and a home that has answered the screens is left as it is at the next start")

    # 11. A home that was started once and stalled at the first screen keeps what
    #     that start wrote and is given the answer it is missing.
    stalled = setup_dir()
    stalled_agent = home_with_activity(stalled / "agent", time.time())
    (stalled_agent / ".claude.json").write_text(json.dumps({"hasCompletedOnboarding": True}))
    start(stalled, stalled_agent)
    r4 = start(stalled, stalled_agent)
    (pathlib.Path(r4["home"]) / ".claude.json").write_text(
        json.dumps({"machineID": "abc", "firstStartVersion": "2.1.285"}))
    clones.release(stalled, "secondary")
    r5 = start(stalled, stalled_agent)
    again = json.loads((pathlib.Path(r5["home"]) / ".claude.json").read_text())
    expect(again.get("machineID") == "abc" and again.get("hasCompletedOnboarding") is True,
           f"the ids that first start wrote are kept and the answer is added: {again}")

    # 10. `next` says which slot a session would take and takes nothing.
    ahead = setup_dir()
    ahead_home = home_with_activity(ahead / "agent", time.time())
    first_peek = clones.peek(ahead, ahead_home)
    expect(first_peek["name"] == "primary" and first_peek["home"] == str(ahead_home),
           f"with nothing running, the next session is the primary: {first_peek}")
    expect(clones.peek(ahead, ahead_home) == first_peek,
           "asking twice gives the same answer, so nothing was claimed")
    start(ahead, ahead_home)
    second_peek = clones.peek(ahead, ahead_home)
    expect(second_peek["role"] == "reader"
           and second_peek["home"] == str(clones.reader_home(ahead, second_peek["name"])),
           f"with the primary live, the next session is a reader in its own home: {second_peek}")

    # 12. A claim carries no pid unless the launcher gave one: this tool's own
    #     is dead the moment it exits, and a claim holding it would read as a
    #     session that had already gone the instant it was written.
    quietpid = setup_dir()
    clones.claim(quietpid, home_with_activity(quietpid / "a", time.time()))
    import yaml as _yaml
    wrote = _yaml.safe_load(
        (clones.clones_dir(quietpid) / "primary" / "claim.yaml").read_text())
    expect(wrote.get("pid") == "" and wrote.get("host") == clones.HOSTNAME,
           f"a claim with no pid given records none, and still records the host: {wrote}")

    # 13. The pid, for a claim made outside Slurm, on the host that made it.
    pids = {4242}
    clones.pid_alive = lambda pid: int(pid) in pids
    clones.IN_CONTAINER = False       # this test may itself be running in one
    here = setup_dir()
    clones.claim(here, home_with_activity(here / "a", time.time() - 60 * 60),
                 pid=4242, host=clones.HOSTNAME, job_id="")
    nxt5 = start(here, home_with_activity(here / "b", time.time()))
    expect(nxt5["name"] == "secondary",
           "a claim from this host whose launcher is still running holds its slot")
    clones.release(here, "secondary")
    pids.clear()
    nxt6 = start(here, home_with_activity(here / "c", time.time()))
    expect(nxt6["name"] == "primary",
           "and is taken back the moment that launcher is gone")
    inside = setup_dir()
    pids.add(4242)
    clones.IN_CONTAINER = True
    clones.claim(inside, home_with_activity(inside / "a", time.time()),
                 pid=4242, host=clones.HOSTNAME, job_id="")
    expect(clones.peek(inside, inside / "x")["role"] == "primary",
           "inside a container the pid is not asked, because its process table is not the host's")
    clones.IN_CONTAINER = False

    # What a launcher reads with `eval`: the slot's number as well as its name, so a
    # run script can call a Slurm job `hess-pm-2` rather than by the slot's own name,
    # which a queue listing has no room for.
    printed = setup_dir()
    import contextlib, io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        clones.main(["claim", str(printed), "--home", str(printed / "claude_home"),
                     "--job-id", "4999"])
    JOBS["4999"] = "session"
    lines = buf.getvalue().splitlines()
    expect("CLONE_SLOT=1" in lines, "`claim` prints the slot number of the slot it took")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        clones.main(["next", str(printed), "--home", str(printed / "claude_home")])
    expect("CLONE_SLOT=2" in buf.getvalue().splitlines(),
           "`next` prints the number of the slot the following session would take")

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
