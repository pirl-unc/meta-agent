#!/usr/bin/env python3
"""What a project's own registry says about its agents, for the tools of this agent.

A project in the one-folder-per-agent tree declares its agents in
`<project>/agent_registry.yaml`: the project's short name, then one entry per agent
with its own name (which is its folder in the project), its type (its folder under
`meta/agent_def/` or the domain's own repository), its short name, and every binding its sessions get. The job
system knows each agent by the two short names joined, `brudno-rationale`, and the
tree's launcher takes the project and the agent's name.

This module reads that file, so no tool of this agent composes a job name or an
agent's folder for itself:

    import agent_registry
    agent_registry.job_name(project, "rationale")      # 'brudno-rationale', or None
    agent_registry.folder(project, "rationale")        # <project>/rationale, or None

A project with no such file has one workspace and no registry; every call here
answers None for it, which is what tells a caller to use the older route (the
auditor's own setup under /managed and a `project:` key on the session request).

    python3 tools/agent_registry.py <project>
"""
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project_files import project_file  # noqa: E402

REGISTRY = "agent_registry.yaml"


def read(project):
    """The registry document, or None when the project has none."""
    path = project_file(project, REGISTRY)
    if not path.is_file():
        return None
    try:
        return yaml.safe_load(path.read_text()) or {}
    except (OSError, yaml.YAMLError):
        return None


def project_short(project):
    """The short name every one of this project's job names begins with, or None."""
    doc = read(project)
    return (doc or {}).get("short")


def agents(project):
    """{agent name: its entry} for every agent the project declares; {} when none."""
    doc = read(project)
    return {a["name"]: a for a in (doc or {}).get("agents") or [] if a.get("name")}


def entry(project, agent):
    """One agent's entry, or None when the project does not declare it."""
    return agents(project).get(agent)


def job_name(project, agent):
    """The name the job system knows this agent by: <project short>-<agent short>."""
    doc = read(project)
    if not doc:
        return None
    short = doc.get("short")
    a = agents(project).get(agent) or {}
    return f"{short}-{a['short']}" if short and a.get("short") else None


def folder(project, agent):
    """The agent's own folder in the project, or None when it declares no such agent."""
    return Path(project) / agent if entry(project, agent) else None


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        print(__doc__.strip().splitlines()[0], file=sys.stderr)
        return 64
    project = args[0]
    doc = read(project)
    if doc is None:
        print(f"{project} has no {REGISTRY}: it has one workspace and the older route")
        return 0
    print(f"project short name: {doc.get('short')}")
    for name in sorted(agents(project)):
        print(f"  {name:24} job name {job_name(project, name)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
