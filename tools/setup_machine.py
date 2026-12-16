#!/usr/bin/env python3
"""Write a machine's settings file, system/config.yaml, and the folders beside it.

Nothing else generates that file. The machine-setup skill has the session ask what the
machine cannot tell it and then run this with the answers as flags, so the writing is
deterministic and tested and the asking stays with the session.

    python3 tools/setup_machine.py --detect                 # what this machine shows
    python3 tools/setup_machine.py --machine NAME ...       # print the file it would write
    python3 tools/setup_machine.py --machine NAME ... --write

--detect reads what the bootstrap script handed the session (AGENT_HOST_SBATCH,
AGENT_HOST_PARTITIONS, AGENT_HOST_RUNTIME), falls back to PATH when run on the host,
and lists what already sits under the root: the domain repositories, the projects, the
system folders and any settings file. It prints YAML, so a session reads it once.

A settings file that already exists is kept: --write refuses unless --force, and --force
keeps a dated copy beside it. A file whose root is not this root is a moved machine, which
tools/repoint_after_a_move.py repairs; this tool refuses it and says so.

AGENT_WORK_TREE names a root other than the one two folders above this file, which is
how the test runs against a fixture and how a session runs it with the root bound at its
host path.
"""
import argparse
import datetime as dt
import os
import pathlib
import shutil
import sys

import yaml

TREE = pathlib.Path(os.environ.get("AGENT_WORK_TREE")
                    or pathlib.Path(__file__).resolve().parents[2])
FOLDERS = ["system/homes", "system/tools", "system/mirrors", "system/archive",
           "system/login", "system/secrets", "system/scratch/empty",
           "system/scratch/agent_tmp"]
HEADER = """\
# This machine's config: where agent_work is, what lies outside it, each project's
# data, and how jobs run here. Never copied to another machine; a new machine writes
# its own. Every other path is derived from root. Written by tools/setup_machine.py.
"""


def detect(tree):
    """What the machine shows about itself, from the bootstrap script's hand-over or PATH."""
    env = os.environ
    sbatch = env.get("AGENT_HOST_SBATCH")
    has_sbatch = sbatch == "1" if sbatch is not None else bool(shutil.which("sbatch"))
    parts = env.get("AGENT_HOST_PARTITIONS", "")
    runtime = env.get("AGENT_HOST_RUNTIME") or next(
        (r for r in ("apptainer", "docker") if shutil.which(r)), None)
    config = tree / "system/config.yaml"
    out = {
        "root": str(tree),
        "slurm": has_sbatch,
        "partitions": [p for p in parts.split(",") if p],
        "runtime": runtime,
        "domains": sorted(p.name.removesuffix("_agent_def") for p in tree.glob("*_agent_def")),
        "projects": sorted(p.name for p in (tree / "analyses").glob("*") if p.is_dir()),
        "system_folders": [f for f in FOLDERS if (tree / f).is_dir()],
        "config": None,
    }
    if config.exists():
        named = (yaml.safe_load(config.read_text()) or {}).get("root")
        out["config"] = {"root": named, "moved": named != str(tree)}
    return out


def settings(a, tree):
    """The settings file as a mapping, from the answers."""
    s = {"root": str(tree), "domain": a.domain, "machine": a.machine}
    jobs = {"run": "slurm" if a.slurm else "none"}
    if a.slurm:
        jobs["spool"] = a.spool or f"{tree}/meta/agent_def/shared_resources/jobs/spool"
        slurm = {"batch_partition": a.batch_partition,
                 "interactive_partition": a.interactive_partition}
        if a.cpu_limit:
            slurm["interactive_cpu_limit"] = a.cpu_limit
        if a.fallback_partition:
            slurm["interactive_fallback_partition"] = a.fallback_partition
        jobs["slurm"] = slurm
    s["jobs"] = jobs
    if a.references:
        s["outside"] = {"references": a.references}
    projects = {}
    for item in a.project or []:
        key, _, data = item.partition("=")
        if not key or not data:
            sys.exit(f"--project takes KEY=DATA_PATH, not {item!r}")
        projects[key] = {"data": data}
    if projects:
        s["projects"] = projects
    return s


def render(s):
    return HEADER + yaml.safe_dump(s, sort_keys=False, default_flow_style=False)


def write(s, tree, force):
    config = tree / "system/config.yaml"
    if config.exists():
        named = (yaml.safe_load(config.read_text()) or {}).get("root")
        if named and named != str(tree):
            sys.exit(f"{config} names root {named} and this tree is {tree}: a moved machine, "
                     f"which tools/repoint_after_a_move.py repairs; this tool writes nothing")
        if not force:
            sys.exit(f"{config} exists; --force replaces it and keeps a dated copy")
        stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        shutil.copy2(config, config.with_name(f"config.yaml.bak_{stamp}_before_setup"))
    for f in FOLDERS:
        (tree / f).mkdir(parents=True, exist_ok=True)
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(render(s))
    return config


def main(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--detect", action="store_true")
    p.add_argument("--machine", help="this machine's own name (one word)")
    p.add_argument("--domain", default="analysis", help="the default domain of its projects")
    p.add_argument("--slurm", dest="slurm", action="store_true", default=None)
    p.add_argument("--no-slurm", dest="slurm", action="store_false")
    p.add_argument("--batch-partition", default="general")
    p.add_argument("--interactive-partition", default="interact")
    p.add_argument("--cpu-limit", type=int, help="processors this user has on the interactive partition")
    p.add_argument("--fallback-partition", help="where a session starts when the interactive one is full")
    p.add_argument("--spool", help="the broker's request folders; default is the job system's own")
    p.add_argument("--references", help="the reference root outside the tree")
    p.add_argument("--project", action="append", metavar="KEY=DATA_PATH")
    p.add_argument("--write", action="store_true")
    p.add_argument("--force", action="store_true")
    a = p.parse_args(argv)
    if a.detect:
        print(yaml.safe_dump(detect(TREE), sort_keys=False), end="")
        return 0
    if not a.machine:
        p.error("--machine is required (or --detect)")
    if a.slurm is None:
        a.slurm = detect(TREE)["slurm"]
    s = settings(a, TREE)
    if not a.write:
        print(render(s), end="")
        return 0
    config = write(s, TREE, a.force)
    print(f"wrote {config} and made {', '.join(FOLDERS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
