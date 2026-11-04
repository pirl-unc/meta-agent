#!/usr/bin/env python3
"""Name every bind source that does not exist, for every agent of every project.

A start fails at container creation when a bind's source is missing, with Apptainer's
own message and nothing about which agent or which registry row, and only the person
starting that agent finds out. This asks the launcher for each agent's binds and tests
every source, so one command says what a start would refuse.

    python3 tools/check_bind_sources.py              # every project and agent
    python3 tools/check_bind_sources.py <project>    # one project

RUN IT ON THE HOST, not inside an agent's container: a container sees only its own
binds, so from inside one nearly every source of every other agent reads as missing.
Run it after anything that moves a folder an agent reads.

Exit status 1 when a source is missing.
"""
import pathlib
import subprocess
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from project_files import project_file  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
TREE = HERE.parent.parent


def agents_of(project):
    reg = project_file(TREE / "analyses" / project, "agent_registry.yaml")
    if not reg.exists():
        return []
    doc = yaml.safe_load(reg.read_text()) or {}
    return [a["name"] for a in (doc.get("agents") or []) if a.get("name")]


def sources(project, agent):
    """The host path of every bind the launcher would pass, from --print-binds."""
    out = subprocess.run([sys.executable, str(HERE / "launch_agent.py"), project, agent,
                          "--print-binds"], capture_output=True, text=True)
    if out.returncode != 0:
        return None, out.stderr.strip() or out.stdout.strip()
    found = []
    for line in out.stdout.splitlines():
        line = line.strip()
        if line.startswith("/") and line.count(":") >= 2:
            found.append(line.split(":")[0])
    return found, None


def main():
    projects = sys.argv[1:] or sorted(d.name for d in (TREE / "analyses").iterdir() if d.is_dir())
    missing = 0
    for project in projects:
        for agent in agents_of(project):
            found, why = sources(project, agent)
            if found is None:
                print(f"{project} {agent}: the launcher refused: {why}")
                missing += 1
                continue
            for src in found:
                if not pathlib.Path(src).exists():
                    print(f"{project} {agent}: {src}")
                    missing += 1
    if missing:
        print(f"{missing} bind source(s) a start would refuse")
        return 1
    print(f"every bind source of every agent exists ({len(projects)} project(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
