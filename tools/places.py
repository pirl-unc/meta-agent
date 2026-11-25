#!/usr/bin/env python3
"""The names this machine answers to: one per agent you can start, one per folder you go to.

Both lists come from the same two sources, so neither can fall behind what exists:
this machine's `system/config.yaml` for the root, each project's delivered data and
the inputs beside it, and each project's own `agent_registry.yaml` for its short name
and its agents. A new agent in a registry has its name in the terminal at your next
login and in RStudio at your next start, with nothing edited here.

    python3 tools/places.py                 # the folder names, with their paths
    python3 tools/places.py --places        # the same, as name<TAB>path<TAB>what, for a program
    python3 tools/places.py --agents        # the agent rows: name, project, agent, phone, run, jobs
    python3 tools/places.py --both          # both, under a `#agents` and a `#places` line

Two readers:

* `tools/bashrc_agents.sh` asks for both. The agent rows give the names that start an
  agent, written with hyphens: `hess-pm` opens a session of the Hess project manager. The
  folder rows give the names that go to a folder, written with underscores: `hess_pm`
  changes directory to that agent's folder and `hess_raw` to the data that lab delivered.
* `tools/rprofile_agents.R` asks for `--places` and defines the same folder names as R
  functions, so `hess_pm()` takes the RStudio file browser where `hess_pm` takes a shell.

So one word means one thing in both places: a hyphen starts an agent, an underscore goes
to a folder, and the pair is typed the same way in the terminal and in RStudio.

AGENT_TREE names the tree to read, for the tests and for a second clone; a shell that
names none gets this machine's.
"""
import os
import pathlib
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from project_files import project_file  # noqa: E402

DEFAULT_TREE = "/proj/bgvincentlab/users/dbortone/agent_work"

# The agents a person sits with, and the word their phone name uses. An agent that is
# not here has a `-job` name alone: an audit computes for hours and answers nobody.
DRIVEN = {"analysis": "Analyst", "project_manager": "PM", "raft_run_designer": "RAFT",
          "presenter": "Presenter", "loki": "Loki", "heimdall": "Heimdall"}


def tree_path(tree=None):
    return pathlib.Path(tree or os.environ.get("AGENT_TREE") or DEFAULT_TREE)


def _yaml(path):
    try:
        return yaml.safe_load(pathlib.Path(path).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}


def projects(tree):
    """Every project of this tree that has a registry naming agents, in name order:
    (project folder, short name, the registry).

    Whether the job system holds entries for the project is a separate matter, carried
    on each agent row: a folder is one you can go to and an agent is one you can start
    at the keyboard before any job of it can be submitted. A project being stood up
    records `job_system: false` in its registry, and gating this list on that field left
    it with no folder names and no start names at all.
    """
    found = []
    for project_dir in sorted(d for d in (tree / "analyses").glob("*") if d.is_dir()):
        reg_file = project_file(project_dir, "agent_registry.yaml")
        if not reg_file.is_file():
            continue
        reg = _yaml(reg_file)
        if not (reg.get("agents") or []):
            continue
        short = reg.get("short") or project_dir.name.split("_")[0].lower()
        found.append((project_dir, short, reg))
    return found


def unattached(tree):
    """The agents that belong to no project, by name, from this agent's own registry."""
    rows = {}
    for a in (_yaml(tree / "meta" / "agent_registry.yaml").get("agents") or []):
        rows[a.get("name")] = a
    return rows


def agent_rows(tree):
    """One row per agent you can start: the name you type, the project folder, the
    agent's name in that registry, the name it answers to on the phone when a person
    drives it (`-` when none), whether it works on one adversarial run, and whether the
    job system holds entries for its project (`jobs`, or `-`).

    The last column is what the shell defines the `-job` name from: a project whose
    registry says `job_system: false` has no request the broker would accept, so that
    name would fail wherever it was typed, while the plain name starts the agent through
    the tree's launcher and works.
    """
    free = unattached(tree)
    rows = []
    for project_dir, short, reg in projects(tree):
        entries = list(reg.get("agents") or [])
        if reg.get("auditors_tested"):
            entries += [a for a in (free.get("loki"), free.get("heimdall")) if a]
        jobs = "jobs" if reg.get("job_system") else "-"
        for a in entries:
            name = a.get("name")
            kind = a.get("type") or name
            word = DRIVEN.get(kind)
            rows.append((f"{short}-{a.get('short') or name}", project_dir.name, name,
                         f"{short.capitalize()}-{word}-job" if word else "-",
                         "run" if a.get("needs_run") else "-", jobs))
    return rows


def place_rows(tree):
    """One row per folder you go to: the name you type, its host path, and what it is.

    The paths are this machine's own, read from its `system/config.yaml`, because the
    file browser that opens them is the user's rather than a container's.
    """
    config = _yaml(tree / "system" / "config.yaml")
    root = pathlib.Path(config.get("root") or tree)
    rows = [("agent_work", root, "everything the agents work in"),
            ("meta", root / "meta", "the Meta-Agent: the rules, the skills, the job system")]
    spool = (config.get("jobs") or {}).get("spool")
    if spool:
        rows.append(("spool", pathlib.Path(spool), "one request folder per agent, where a job's log lands"))
    for key, path in sorted((config.get("outside") or {}).items()):
        rows.append((key, pathlib.Path(path), "shared input, outside the tree"))

    for project_dir, short, reg in projects(tree):
        rows.append((short, project_dir, f"the {project_dir.name} project"))
        for a in (reg.get("agents") or []):
            name = a.get("name")
            rows.append((f"{short}_{a.get('short') or name}", project_dir / name,
                         f"its {name.replace('_', ' ')}"))
        settings = (config.get("projects") or {}).get(project_dir.name) or {}
        if settings.get("data"):
            rows.append((f"{short}_raw", pathlib.Path(settings["data"]),
                         "the raw data the collaborator delivered"))
        for key, path in sorted((settings.get("inputs") or {}).items()):
            rows.append((f"{short}_{key}", pathlib.Path(path), "a further input it reads"))
    return _unique(rows)


def _unique(rows):
    """Two folders with one name would have the reader going somewhere they did not
    ask for, so the second keeps its path and takes the project's name with it."""
    seen = {}
    out = []
    for name, path, what in rows:
        if name in seen and seen[name] != str(path):
            name = f"{name}_2"
        elif name in seen:
            continue
        seen[name] = str(path)
        out.append((name, path, what))
    return out


def main(argv):
    tree = tree_path()
    if "--agents" in argv:
        print("\n".join("\t".join(r) for r in agent_rows(tree)))
        return 0
    if "--both" in argv:
        # One reading for a shell that defines both sets of names, because a login pays
        # for every start of this program.
        print("#agents")
        print("\n".join("\t".join(r) for r in agent_rows(tree)))
        print("#places")
        print("\n".join(f"{n}\t{p}\t{w}" for n, p, w in place_rows(tree)))
        return 0
    rows = place_rows(tree)
    if "--places" in argv:
        print("\n".join(f"{n}\t{p}\t{w}" for n, p, w in rows))
        return 0
    width = max((len(n) for n, _, _ in rows), default=0)
    for name, path, what in rows:
        print(f"{name.ljust(width)}  {path}")
    print(f"\n{len(rows)} folder(s). The name goes to the folder, in a shell as hess_pm "
          "and in RStudio as hess_pm()")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
