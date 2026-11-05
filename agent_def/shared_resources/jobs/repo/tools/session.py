#!/usr/bin/env python3
"""Ask for an unattended session of an agent: it does its inbox and stops.

    python3 tools/session.py <agent> [--prompt "..."] [--time HH:MM:SS]
    python3 tools/session.py <agent> --remote-control <name>   # a session the user drives from a phone
    python3 tools/session.py <agent> --project loki:<run> --claude-home trust:<run> [--rerun trust:<run>]
    python3 tools/session.py <agent> --project project:<name>   # that project, not the agent's own
    python3 tools/session.py <agent> --project layout:<name>    # that project's copy, one folder per agent
    python3 tools/session.py <agent> --after 20260922_173519_02_build_sce.R ...   # a session that starts when those jobs end
    python3 tools/session.py <agent> --after rationale/20261014_015621_session ...  # ... or when another agent's work ends

Writes an agent_session request into spool/<agent>/. The program on the host
(broker.py) starts the agent as a Slurm job named <agent>, in the agent's image with
the binds the registry gives it (agents.yaml, site.yaml), running Claude Code in print
mode; Claude Code prints the inbox through the agent's SessionStart hook, does the
items, checks that its .gitignore still fits, commits, reports, and exits when the
turn ends (the default prompt says so; --prompt replaces it).

A second request for one agent is refused outright while a session of it is queued or
running: this tool exits and writes nothing, so the next one is asked for after the
first ends. The exception is a request that waits on other work (--after): that one is
accepted and the broker holds it until no session of this agent is live, which is also
what happens when the agent's session file was written in the last
session_fresh_seconds (tuning/policy.yaml), so nothing overlaps a session someone is
running by hand (D-76). Run it from the Meta-Agent container
or the host; the Meta-Agent usually runs it right after writing an inbox item.

A context other than the agent's usual one is named by key, never by path: a Loki
copy as `--project loki:<run id>`, another project this location lists as `--project
project:<name>`, the copy of a project built in the one-folder-per-agent layout as
`--project layout:<name>`, which gives the session the role's layout bind list and a
working tree in its own folder inside that copy, a fresh Claude home as `--claude-home trust:<run id>`, a clone of the
copy as `--rerun trust:<run id>`. Naming a project is how one auditor audits every
project: the role's registry entry names the project it runs against by default, and
only a role allowed another project (agents.yaml: copies) may be pointed at one. The broker honours
a key only when this tool also wrote an endorsement under control/<agent>/, which it
can do only where control/ is writable: the Meta-Agent's container and the host,
never an agent's (D-103). Run by an agent, it asks for its own session with its usual
context, which is what a follow-up needs.

`--after` names requests the session waits for: a job id in this agent's own spool,
or `<agent>/<request id>` for one in another agent's. The session's Slurm job carries
`--dependency=afterany`, so it starts whether they succeeded or failed: reading a
failure is usually why it was asked for. An agent that submits an hours-long chain
asks for its own follow-up session this way and then ends, instead of holding a
session open while nothing happens (D-76). The cross-agent form is how one agent's
session is made to follow another's: the Scientific Context Review after the audit
round that precedes it, rather than someone watching for the round to end (D-223).
Writing the request still needs write access to that agent's spool, which only the
Meta-Agent's container and the host have, so this reads another spool and widens
nothing (D-103).
"""
import argparse
import os
import re
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import registry  # noqa: E402

DEFAULT_PROMPT = ("This is an unattended session started as a batch job. Do the pending Meta-Agent "
                  "inbox items printed above, those marked before-other-work first. Then check that this "
                  "repository's .gitignore still fits what the session wrote: runtime state ignored, code, "
                  "rule files and results that belong in Git tracked; fix it if not. Commit. Where the "
                  "repository is not yours to write, which is every project whose agents each own a "
                  "folder in it, do not hand anyone a Git command: write your commit message into "
                  "/jobs/spool/<your own agent name>/commit_now.md and the host program commits your "
                  "folder, and untracks what your ignore rules now cover, on its next pass. End with your "
                  "report as your rules say (your final message is kept as this job's stdout.log). When "
                  "that is done, stop; do not start other work, and do not wait for a reply. Run every "
                  "command this session needs in the foreground and wait for it: the job ends when you "
                  "stop, and anything you left in the background is killed with it, output half "
                  "written. Where the work is too long for one session, say in your report what is "
                  "unfinished and leave the item open.")


def blocking_session(spool, waits=False):
    """The open session request that refuses a new one, as (name, state), or None.

    One session of an agent runs at a time, so a request is refused while another is
    queued or running. A request that waits on other work (`--after`) is held by the
    broker until no session of this agent is live, so it may be accepted behind an
    open one: behind a session that is running, which will end, and behind one that is
    merely queued and was not itself chained, which is usually the session that
    submitted the jobs the new request waits for (D-76). What it may not be stacked
    behind is a chained request that has not started, or a queue of chains would grow
    with nobody deciding it. Comparing against the open request's own `after` alone
    turned away "run after the session that is running", which then had to be chained
    by hand (2026-10-20).
    """
    for d in sorted(spool.iterdir()):
        if not (d.is_dir() and (d / "job.yaml").exists()):
            continue
        j = yaml.safe_load((d / "job.yaml").read_text()) or {}
        st = (yaml.safe_load((d / "status.yaml").read_text())
              if (d / "status.yaml").exists() else {}) or {}
        state = st.get("state")
        if j.get("kind") != "agent_session":
            continue
        if state not in (None, "WAITING", "PENDING", "RUNNING"):
            continue
        if waits and (state == "RUNNING" or not j.get("after")):
            continue
        return d.name, state
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("agent")
    ap.add_argument("--prompt", default=DEFAULT_PROMPT)
    ap.add_argument("--time")
    ap.add_argument("--project", help="loki:<run id> for that Loki copy, project:<name> for "
                                      "another project site.yaml lists, or layout:<name> for that "
                                      "project's copy in the one-folder-per-agent layout, instead "
                                      "of the agent's own")
    ap.add_argument("--claude-home", help="trust:<run id>: the fresh Claude home the trust loop made for this run")
    ap.add_argument("--after", nargs="+", metavar="JOB_ID",
                    help="requests the session waits for: a job id in this agent's spool, or "
                         "<agent>/<request id> in another agent's; it starts when they have all "
                         "ended, whether they succeeded or failed")
    ap.add_argument("--rerun", help="trust:<run id>: the Reproducibility Audit's clone of that copy "
                                    "(default: its usual clone of production)")
    ap.add_argument("--remote-control", metavar="NAME", dest="remote_control",
                    help="run the session under Remote Control as NAME, for the "
                         "user to drive from a phone, instead of doing its inbox "
                         "and stopping. Such a session is asked about a call its "
                         "allow list does not cover rather than being refused, "
                         "because there is someone to ask (D-249)")
    ap.add_argument("--notify", action="store_true",
                    help="send the user's alert when this session ends, with how it ended "
                         "and the first line of its report. For the one piece of work "
                         "somebody is waiting on; an agent cannot wait for a job itself")
    a = ap.parse_args()
    code = Path(__file__).resolve().parents[1]
    jobs = registry.default_jobs_dir(code)
    spool = jobs / "spool" / a.agent
    control = jobs / "control"
    endorse = control.is_dir() and os.access(control, os.W_OK)
    keys = {k: v for k, v in (("project", a.project), ("claude_home", a.claude_home),
                              ("rerun", a.rerun),
                              ("remote_control", a.remote_control)) if v}
    if keys and not endorse:
        sys.exit(f"{', '.join(keys)} can be named only from the Meta-Agent's container or the host, "
                 f"where {control} is writable")
    reg = None
    try:
        reg = registry.Registry(code, jobs)
    except registry.RegistryError as e:
        if endorse:
            sys.exit(f"the registry does not load: {e}")
    if reg is not None:
        if a.agent not in reg.agents:
            sys.exit(f"{a.agent} is not an agent in the job system's site.yaml")
        try:
            reg.project_path(a.agent, keys.get("project"))
            reg.home_path(a.agent, keys.get("claude_home"))
            if keys.get("rerun"):
                reg.rerun_path(a.agent, keys["rerun"])
        except registry.RegistryError as e:
            sys.exit(str(e))
    if not spool.is_dir():
        sys.exit(f"{spool} does not exist")
    inbox = None
    setup = reg.local(reg.setup(a.agent)) if reg is not None else None
    if setup:
        # `comms/` is the folder; `meta_comms/` is what it was called until
        # 2026-10-17, and the agents move one at a time (D-272), so both are
        # looked for, newest name first.
        for cand in (Path(setup) / "workspace" / "comms" / "inbox",
                     Path(setup) / "comms" / "inbox",
                     Path(setup) / "workspace" / "meta_comms" / "inbox",
                     Path(setup) / "meta_comms" / "inbox"):
            if cand.is_dir():
                inbox = sorted(p.name for p in cand.glob("*.md"))
                break
    if inbox is not None and not inbox and a.prompt == DEFAULT_PROMPT:
        # The warning is about an unattended session, which is given the inbox as
        # its prompt and has nothing to do without one (D-199). A remote-controlled
        # session is given no prompt at all: it comes up waiting for the person at
        # the other end, whatever its inbox holds, and the agent's SessionStart hook
        # prints the items inside the session where that person can read them. Saying
        # it would start and stop read as a refusal to stay open (2026-10-18).
        # A request carrying a prompt of its own is neither: that prompt is what the
        # session does, so an empty inbox says nothing about it and the note would say
        # it has nothing to do (2026-10-29). The default prompt is the one that reads
        # the inbox, so the note belongs with it.
        print(f"note: {a.agent} has no open inbox item; this session comes up waiting "
              f"to be driven and works through no inbox on its own"
              if a.remote_control else
              f"note: {a.agent} has no open inbox item; the session will start, "
              f"print nothing to do, and stop", file=sys.stderr)
    if a.after:
        named = {j: registry.request_dir(spool, j) for j in a.after}
        bad = [j for j, d in named.items() if d is None]
        if bad:
            sys.exit(f"not a request id: {', '.join(bad)} (a job id, or <agent>/<request id>)")
        missing = [j for j, d in named.items() if not (d / "job.yaml").exists()]
        if missing:
            sys.exit(f"no such job under {spool.parent}: {', '.join(missing)}")
    blocking = blocking_session(spool, waits=bool(a.after))
    if blocking:
        name, state = blocking
        sys.exit(f"{name} is already {state or 'queued'}; one session request at a time")
    jid = time.strftime("%Y%m%d_%H%M%S", time.gmtime()) + "_session"
    d = spool / jid
    # Two requests asked for in the same second collide, and one agent's round of work
    # can ask for several: the id stays a timestamp and moves on to the next free second
    # rather than failing on the directory that is already there.
    t = time.time()
    while d.exists():
        t += 1
        jid = time.strftime("%Y%m%d_%H%M%S", time.gmtime(t)) + "_session"
        d = spool / jid
    d.mkdir()
    # A remote-controlled session is driven by the person at the other end, so the
    # broker passes no prompt to it. Recording one here said the session would do
    # its inbox and stop, which it never does: misleading, and now left out.
    job = {"job_id": jid, "name": "session", "kind": "agent_session",
           "submitted_at": time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime())}
    if not a.remote_control:
        job["command"] = a.prompt
    if a.time:
        job["time"] = a.time
    if a.after:
        job["after"] = list(a.after)
    if a.notify:
        job["notify"] = True
    job.update(keys)
    if endorse:
        # The broker honours the context this names, and a loop kind, only with this
        # file beside the request; no agent can write control/.
        (control / a.agent).mkdir(exist_ok=True)
        (control / a.agent / f"{jid}.yaml").write_text(yaml.safe_dump(
            {"kind": "agent_session",
             **{k: keys.get(k, "default")
                for k in ("project", "claude_home", "rerun", "remote_control")},
             "endorsed_at": job["submitted_at"]}, sort_keys=False))
    (d / "job.yaml").write_text(yaml.safe_dump(job, sort_keys=False))
    print(jid)


if __name__ == "__main__":
    main()
