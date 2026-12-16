#!/usr/bin/env python3
"""Name every bind source that does not exist and that a start would refuse.

A start fails at container creation when a bind's source is missing, with Apptainer's
own message and nothing about which agent or which registry row, and only the person
starting that agent finds out. This asks the launcher for each agent's binds and tests
every source, so one command says what a start would refuse.

A folder bound read-write is made by the launcher before the container starts, so its
absence refuses nothing and is not reported. Two cases of a missing read-write source
are faults and are: a source named as a file, because the launcher would make a folder
of that name and the bind would carry a directory where the agent reads a file; and the
rerun clone at /rerun, which the launcher leaves alone on purpose, so a session started
at the keyboard before the job system has made that clone is refused.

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
            host, container, mode = line.rsplit(":", 2)
            found.append((host, container, mode))
    return found, None


# The suffixes a bound file carries: a project's rules, a lock copy, a tool. A folder
# is not read off the name alone, because a version folder is named v0.1.21 and would
# read as a file with a suffix of .21.
FILE_SUFFIXES = {".md", ".yaml", ".yml", ".json", ".txt", ".csv", ".tsv",
                 ".R", ".r", ".py", ".sh", ".sbatch"}


def verdict(host, container, mode):
    """What a missing source means: "refused", "waits" or "made at the start"."""
    if mode == "ro":
        return "refused"
    if container == "/rerun":
        return "waits"
    if pathlib.PurePath(host).suffix in FILE_SUFFIXES:
        return "refused"
    return "made at the start"


def main():
    projects = sys.argv[1:] or sorted(d.name for d in (TREE / "analyses").iterdir() if d.is_dir())
    missing, waiting = 0, []
    for project in projects:
        for agent in agents_of(project):
            found, why = sources(project, agent)
            if found is None:
                print(f"{project} {agent}: the launcher refused: {why}")
                missing += 1
                continue
            for host, container, mode in found:
                if pathlib.Path(host).exists():
                    continue
                said = verdict(host, container, mode)
                if said == "refused":
                    print(f"{project} {agent}: {host}")
                    missing += 1
                elif said == "waits":
                    waiting.append(f"{project} {agent}: {host}")
    if waiting:
        print(f"\n{len(waiting)} rerun clone(s) not made yet, which the job system "
              f"makes when a rerun is commissioned, and which refuse only a start "
              f"typed at the keyboard before then:")
        for row in waiting:
            print(f"  {row}")
    if missing:
        print(f"\n{missing} bind source(s) a start would refuse")
        return 1
    print(f"\nevery bind source a start needs exists ({len(projects)} project(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
