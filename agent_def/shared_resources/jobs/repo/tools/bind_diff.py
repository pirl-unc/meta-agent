#!/usr/bin/env python3
"""Which agents' writable binds a release changed.

A release's diff is hundreds of lines and nobody reads it. The one thing in it that
matters is whether any agent comes out able to write somewhere it could not write
before: every other kind of change is confined by the binds, and the binds are what
this reports.

It works in two steps, and never runs unreleased code. A broker running one version
writes a snapshot of every agent's read-write binds as that version computes them. When
a release moves `versions/current`, the broker's successor runs the new version, writes
its own snapshot and compares the two: each record was written by the code that was
released when it was taken, so no unreleased code is ever imported on the host.

    bind_diff.py --snapshot FILE            # this version's writable binds, as YAML
    bind_diff.py --old FILE --new FILE      # what changed between two snapshots

The comparison's first line is for a program: `WIDENED <n>` when some agent gains a
writable bind, `NARROWED <n>` when agents only lose them or a source moves, `SAME` when
nothing moved. What follows is for a person, one block per agent. An agent that cannot
be planned where the snapshot was taken is listed at the end and never counted as a
change: a plan that does not exist is not a bind that moved.
"""
import argparse
import importlib.util
import sys
import time
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parents[1]


def own_registry():
    """The registry of the tree this file belongs to, which is a released version."""
    path = CODE_DIR / "registry.py"
    if not path.exists():
        sys.exit(f"bind_diff: no registry.py beside {CODE_DIR}")
    spec = importlib.util.spec_from_file_location("bind_diff_registry", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["bind_diff_registry"] = module
    sys.path.insert(0, str(CODE_DIR))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def snapshot(jobs_dir=None):
    """{version, written_at, agents: {name: {destination: source}}, unplannable: [...]}
    for every read-write bind this version gives each agent.

    A session's binds are taken where the role takes a session, since that is the richer
    list, and the job's binds otherwise. An agent that serves whichever analysis it is
    pointed at is planned against the one its own entry lists, so its binds are compared
    rather than skipped.
    """
    module = own_registry()
    jobs = jobs_dir or module.default_jobs_dir(CODE_DIR)
    out = {"version": CODE_DIR.name,
           "written_at": time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime()),
           "agents": {}, "unplannable": []}
    try:
        reg = module.Registry(CODE_DIR, jobs)
    except Exception as e:
        out["unplannable"].append(f"the whole tree: {type(e).__name__}: {e}")
        return out
    for agent in sorted(reg.agents):
        try:
            session = "agent_session" in reg.kinds(agent)
        except Exception:
            session = True
        try:
            plan = reg.plan(agent, session=session)
        except Exception as e:
            listed = (reg.agents.get(agent) or {}).get("project")
            try:
                plan = reg.plan(agent, session=session, project_key=f"project:{listed}")
            except Exception:
                # The registry's own message usually opens with the agent's name, and
                # printing it again read as "rationale: rationale: ..." in the log.
                why = str(e)
                if why.startswith(f"{agent}: "):
                    why = why[len(agent) + 2:]
                out["unplannable"].append(f"{agent}: {why[:160]}")
                continue
        out["agents"][agent] = {dst: src for src, dst, mode in plan.binds if mode == "rw"}
    return out


def compare(old, new):
    """(headline, lines): what changed between two snapshots.

    `headline` is `WIDENED <n>`, `NARROWED <n>` or `SAME`, and `lines` is the report a
    person reads. An agent missing from one side is reported in full rather than counted
    as a change to an existing agent's access.
    """
    old_a = (old or {}).get("agents") or {}
    new_a = (new or {}).get("agents") or {}
    gained, lost, moved = {}, {}, {}
    for agent in sorted(set(old_a) | set(new_a)):
        before, after = old_a.get(agent), new_a.get(agent)
        if before is None:
            if after:
                gained[agent] = sorted(after)
            continue
        if after is None:
            if before:
                lost[agent] = sorted(before)
            continue
        plus = sorted(d for d in after if d not in before)
        minus = sorted(d for d in before if d not in after)
        changed = sorted(d for d in after if d in before and after[d] != before[d])
        if plus:
            gained[agent] = plus
        if minus:
            lost[agent] = minus
        if changed:
            moved[agent] = changed
    lines = []
    for agent in sorted(set(gained) | set(lost) | set(moved)):
        lines.append(agent)
        for dst in gained.get(agent, []):
            lines.append(f"  + writable {dst}  <-  {new_a.get(agent, {}).get(dst)}")
        for dst in lost.get(agent, []):
            lines.append(f"  - writable {dst}  <-  {old_a.get(agent, {}).get(dst)}")
        for dst in moved.get(agent, []):
            lines.append(f"  ~ writable {dst}  <-  {old_a[agent][dst]}  becomes  "
                         f"{new_a[agent][dst]}")
    missing = sorted(set((old or {}).get("unplannable") or [])
                     | set((new or {}).get("unplannable") or []))
    if missing:
        lines.append(f"\n{len(missing)} agent(s) could not be planned where a snapshot "
                     f"was taken, so no bind of theirs was compared:")
        lines += [f"  {m}" for m in missing]
    if gained:
        return f"WIDENED {len(gained)}", lines
    if lost or moved:
        return f"NARROWED {len(lost) + len(moved)}", lines
    return "SAME", lines


def widened(old, new):
    """The agents that gain a writable bind, by name: what an alert is sent for."""
    old_a = (old or {}).get("agents") or {}
    new_a = (new or {}).get("agents") or {}
    out = []
    for agent, after in sorted(new_a.items()):
        before = old_a.get(agent)
        if before is None or any(d not in before for d in after):
            out.append(agent)
    return out


def main(argv=None):
    import yaml
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--snapshot", metavar="FILE",
                    help="write this version's writable binds here, or - for stdout")
    ap.add_argument("--old", metavar="FILE", help="a snapshot taken before")
    ap.add_argument("--new", metavar="FILE", help="a snapshot taken after")
    ap.add_argument("--jobs", help="the job system's state folder (default: this tree's own)")
    a = ap.parse_args(argv)
    if a.snapshot:
        doc = snapshot(a.jobs)
        text = yaml.safe_dump(doc, sort_keys=False)
        if a.snapshot == "-":
            print(text, end="")
        else:
            Path(a.snapshot).write_text(text)
            print(f"{len(doc['agents'])} agent(s) recorded in {a.snapshot}, "
                  f"{len(doc['unplannable'])} not plannable here")
        return 0
    if not (a.old and a.new):
        ap.error("either --snapshot, or both --old and --new")
    old = yaml.safe_load(Path(a.old).read_text()) or {}
    new = yaml.safe_load(Path(a.new).read_text()) or {}
    headline, lines = compare(old, new)
    print(headline)
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
