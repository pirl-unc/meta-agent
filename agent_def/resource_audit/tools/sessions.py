#!/usr/bin/env python3
"""How long each agent's interactive sessions were busy, from their session files.

    python3 tools/sessions.py [--agents /agents] [--tree /tree/homes] [--tree-config /tree/config.yaml]
        [--days 7] [--queue /jobs/queue.yaml] [--allocations /jobs/allocations.yaml]

Both layouts in one run. The older layout is <agents>/<name>/ (one folder per
agent); the one-folder-per-agent tree is <tree>/<home>/sessions/, one Claude home
per agent, or per project for an agent that serves one project, so a home's name
is `<role>_<project>` when it ends in a project named in the tree's config.yaml.
A tree home has no srun line in view: its allocation is set by the tree's
launcher, which is not bound. An agent with a folder in the older layout and a
home in the tree (the same name, or the home `analysis_<project>` for the older
project folder `<project>`) is listed once in each layout and again at the end
with its minutes under each, never as one total.

Expects <agents>/<name>/sessions/ to be each agent's claude_home/.claude/sessions/
(mounted read-only by the run command) and <agents>/<name>/DSB_README.md its run
block, whose `srun` line gives the interactive allocation. Prints, per agent, the
sessions in the window with their length, the srun CPUs and memory, and the
allocations named after the agent or its srun --job-name in the broker's queue snapshot (CPUs, memory,
time limit, start and elapsed), so a recommendation about the allocation rests on
how long the node was held and by what. Allocations in the queue named after no
agent (a `bash` from an srun without --job-name) are listed at the end: they hold
resources nobody can account for.

`allocations.yaml` is the broker's record of every allocation that left the queue
and no spool folder submitted, with the same measures a job's status.yaml has
(max RSS, CPU time). Each row is matched to an agent by `name` when the agent's
srun line carries `--job-name=<agent>` and the row is named so, otherwise by a
session file of the agent whose `startedAt` falls inside the row's start and end.
A matched row is printed under its agent with the request against what was used
(max RSS as a share of the memory, cpu_time / elapsed as cores of the CPUs), the
same comparison the job report makes; rows matched to no agent are listed at the
end, with the same numbers, since they hold resources nobody can account for.

A session file (`<pid>.json`) carries `startedAt` in epoch milliseconds; Claude
Code 2.1.x writes no `updatedAt`, so the file's modification time stands in for
when the session was last seen, and `kind` (interactive, sdk) stands in for a
missing `status`. A file that is not JSON is reported by name. Session files are
removed when the session ends, so only live sessions appear; the queue is the
record of a session's length (an allocation named after the agent, with its start
and elapsed).
"""
import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tune import cpu_use, mem_mb  # noqa: E402


def queue_rows(path):
    """(taken_at, rows) from the broker's queue snapshot; (None, []) without one."""
    if not path or not path.exists():
        return None, []
    q = yaml.safe_load(path.read_text()) or {}
    return q.get("taken_at"), q.get("jobs") or []


def fmt_alloc(r):
    return (f"{r.get('id')}: {r.get('state')} on {r.get('node') or '-'}, {r.get('cpus')} CPU(s), {r.get('mem')}, "
            f"limit {r.get('time_limit')}, started {r.get('started_at') or '-'}, elapsed {r.get('elapsed')}")


def fmt_used(r):
    """What an ended allocation used against its request: max RSS of the memory, cores of the CPUs."""
    rss, req = mem_mb(r.get("max_rss")), mem_mb(r.get("mem"))
    if rss is None:
        used = "max RSS -"
    else:
        used = f"max RSS {rss / 1024:.1f}G" if rss >= 1024 else f"max RSS {rss:.0f}M"
        if req:
            used += f" of {r.get('mem')} ({100 * rss / req:.0f}%)"
    u = cpu_use(r)
    used += f", CPU {'-' if u is None else f'{u:.2f} core(s)'} of {r.get('cpus')}"
    return used


def allocation_rows(path):
    """Rows of the broker's allocations.yaml; [] without one."""
    if not path or not path.exists():
        return []
    return (yaml.safe_load(path.read_text()) or {}).get("allocations") or []


def epoch_ms(s):
    """Epoch milliseconds from a status.yaml time (ISO 8601 with offset); None if it does not parse."""
    try:
        return datetime.strptime(str(s), "%Y-%m-%dT%H:%M:%S%z").timestamp() * 1000
    except ValueError:
        return None


def job_name(srun):
    """The --job-name (or -J) of an srun line; None without one."""
    m = re.search(r"(?:--job-name[= ]|-J ?)(\S+)", srun or "")
    return m.group(1) if m else None


def match_allocations(rows, agents):
    """{agent: [row]} for the rows an agent accounts for, and the rows nobody does.

    `agents` maps a name to (job name of its srun line, [session startedAt in epoch
    ms]). A row named after the agent or its srun job name is that agent's; otherwise
    it is the agent's whose session started while the row ran.
    """
    matched = {name: [] for name in agents}
    others = []
    by_job = {name: name for name in agents}
    by_job.update({jn: name for name, (jn, _) in agents.items() if jn})
    for r in rows:
        owner = by_job.get(r.get("name"))
        if owner is None:
            start, end = epoch_ms(r.get("started_at")), epoch_ms(r.get("ended_at"))
            if start is not None and end is not None:
                for name, (_, starts) in agents.items():
                    if any(start <= s <= end for s in starts):
                        owner = name
                        break
        (matched[owner] if owner else others).append(r)
    return matched, others


def read_sessions(folder, cutoff):
    """(sessions in the window, unreadable files, every startedAt) of one sessions folder."""
    sessions, unreadable, starts = [], [], []
    for f in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        try:
            d = json.loads(f.read_text())
        except (OSError, json.JSONDecodeError) as e:
            unreadable.append(f"{f.name} ({e.__class__.__name__})")
            continue
        start = d.get("startedAt") or d.get("createdAt")
        if start:
            starts.append(start)
        upd = d.get("updatedAt") or f.stat().st_mtime * 1000
        if upd < cutoff:
            continue
        length = (upd - start) / 60000 if start else None
        sessions.append((f.stem, d.get("status") or d.get("kind") or "?", length))
    return sessions, unreadable, starts


def tree_projects(path):
    """Project names in the tree's config.yaml; empty without one."""
    if not path or not path.is_file():
        return []
    return list(((yaml.safe_load(path.read_text()) or {}).get("projects") or {}).keys())


def split_home(name, projects):
    """(role, project) of a tree home; project None for a home that serves every project."""
    for p in sorted(projects, key=len, reverse=True):
        if name.endswith("_" + p) and len(name) > len(p) + 1:
            return name[:-len(p) - 1], p
    return name, None


def same_agent(old, home):
    """Whether an older-layout folder and a tree home are one agent: one name, or analysis_<project>."""
    return old == home or home == f"analysis_{old}"


def minutes(sessions):
    return sum(length for _, _, length in sessions if length)


def srun_line(text):
    """The first `srun` command in the text, continuation lines joined, one space between words."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not re.match(r"\s*srun\b", line):
            continue
        parts = []
        while i < len(lines):
            stripped = lines[i].rstrip()
            cont = stripped.endswith("\\")
            parts.append(stripped[:-1] if cont else stripped)
            i += 1
            if not cont:
                break
        return " ".join(" ".join(parts).split())
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--agents", type=Path, default=Path("/agents"))
    ap.add_argument("--tree", type=Path, default=Path("/tree/homes"))
    ap.add_argument("--tree-config", type=Path, default=Path("/tree/config.yaml"))
    ap.add_argument("--days", type=float, default=7)
    ap.add_argument("--queue", type=Path, default=Path("/jobs/queue.yaml"))
    ap.add_argument("--allocations", type=Path, default=Path("/jobs/allocations.yaml"))
    a = ap.parse_args()
    if not a.agents.is_dir() and not a.tree.is_dir():
        print(f"neither {a.agents} nor {a.tree} is mounted; the run command's agent binds are missing")
        return
    cutoff = (time.time() - a.days * 86400) * 1000
    taken_at, rows = queue_rows(a.queue)
    alloc_rows = allocation_rows(a.allocations)
    agent_keys = {}
    agents = sorted(d for d in a.agents.iterdir() if d.is_dir()) if a.agents.is_dir() else []
    homes = sorted(d for d in a.tree.iterdir() if d.is_dir()) if a.tree.is_dir() else []
    projects = tree_projects(a.tree_config)
    seen = {}
    for agent in agents:
        srun = "srun line not found"
        dsb = agent / "DSB_README.md"
        if dsb.exists():
            srun = srun_line(dsb.read_text()) or srun
        sessions, unreadable, starts = read_sessions(agent / "sessions", cutoff)
        seen[agent.name] = (sessions, unreadable, srun)
        agent_keys[agent.name] = (job_name(srun), starts)
    tree_seen = {}
    for home in homes:
        sessions, unreadable, starts = read_sessions(home / "sessions", cutoff)
        tree_seen[home.name] = (sessions, unreadable, (home / "sessions").is_dir())
        # a key no allocation is named after, so a home is matched by its sessions' start times alone
        agent_keys[f"tree:{home.name}"] = (None, starts)
    ended, unowned = match_allocations(alloc_rows, agent_keys)
    if not a.agents.is_dir():
        print(f"{a.agents} is not mounted; the older layout is not reported")
    for agent in agents:
        sessions, unreadable, srun = seen[agent.name]
        print(f"{agent.name}: {len(sessions)} session(s) in {a.days:g} day(s); {srun}")
        for sid, status, length in sessions:
            print(f"  {sid}: {status}, {'?' if length is None else f'{length:.0f} min'}")
        for u in unreadable:
            print(f"  unreadable: {u}")
        own = {agent.name, agent_keys[agent.name][0]}
        for r in rows:
            if r.get("name") in own:
                print(f"  allocation {fmt_alloc(r)}")
        for r in ended[agent.name]:
            print(f"  ended {fmt_alloc(r)}; {fmt_used(r)}")
    if not a.tree.is_dir():
        print(f"{a.tree} is not mounted; the tree's homes are not reported")
    elif homes:
        print(f"tree homes in {a.tree}: {len(homes)}")
    for home in homes:
        sessions, unreadable, bound = tree_seen[home.name]
        role, project = split_home(home.name, projects)
        who = f"role {role}, project {project}" if project else f"role {role}, every project"
        if not bound:
            print(f"tree/{home.name}: {who}; no sessions folder bound")
            continue
        print(f"tree/{home.name}: {who}; {len(sessions)} session(s) in {a.days:g} day(s); "
              "allocation set by the tree's launcher, not bound")
        for sid, status, length in sessions:
            print(f"  {sid}: {status}, {'?' if length is None else f'{length:.0f} min'}")
        for u in unreadable:
            print(f"  unreadable: {u}")
        for r in ended[f"tree:{home.name}"]:
            print(f"  ended {fmt_alloc(r)}; {fmt_used(r)}")
    both = [(o.name, h.name) for o in agents for h in homes if same_agent(o.name, h.name)]
    if both:
        print(f"in both layouts: {len(both)} agent(s), minutes in {a.days:g} day(s) under each")
        for old, home in both:
            print(f"  {old} (older layout) {minutes(seen[old][0]):.0f} min; "
                  f"tree/{home} (tree) {minutes(tree_seen[home][0]):.0f} min")
    if taken_at:
        # an agent's own name (its unattended sessions) and its srun --job-name (its interactive allocation)
        names = {d.name for d in agents} | {jn for jn, _ in agent_keys.values() if jn}
        others = [r for r in rows if r.get("name") not in names]
        print(f"queue at {taken_at}: {len(others)} allocation(s) named after no agent")
        for r in others:
            print(f"  {r.get('name')} {fmt_alloc(r)}")
    if alloc_rows:
        print(f"{a.allocations}: {len(alloc_rows)} ended allocation(s), {len(unowned)} matched to no agent")
        for r in unowned:
            print(f"  {r.get('name')} {fmt_alloc(r)}; {fmt_used(r)}")


if __name__ == "__main__":
    main()
