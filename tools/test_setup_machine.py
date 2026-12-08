#!/usr/bin/env python3
"""Checks for setup_machine.py, on a fixture tree in a temporary folder.

    python3 tools/test_setup_machine.py
"""
import os
import pathlib
import subprocess
import sys
import tempfile

import yaml

HERE = pathlib.Path(__file__).resolve().parent
TOOL = HERE / "setup_machine.py"
failed = 0


def check(name, cond, detail=""):
    global failed
    print(("ok    " if cond else "FAIL  ") + name)
    if not cond:
        failed += 1
        if detail:
            print("      " + detail)


def run(tree, *args, env=None):
    e = dict(os.environ, AGENT_WORK_TREE=str(tree))
    e.pop("AGENT_HOST_SBATCH", None); e.pop("AGENT_HOST_PARTITIONS", None); e.pop("AGENT_HOST_RUNTIME", None)
    e.update(env or {})
    return subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True, env=e)


with tempfile.TemporaryDirectory() as tmp:
    tree = pathlib.Path(tmp) / "agent_work"
    (tree / "meta/tools").mkdir(parents=True)
    (tree / "story_agent_def").mkdir()
    (tree / "analyses/One").mkdir(parents=True)

    r = run(tree, "--detect", env={"AGENT_HOST_SBATCH": "1", "AGENT_HOST_PARTITIONS": "general,interact",
                                   "AGENT_HOST_RUNTIME": "apptainer"})
    d = yaml.safe_load(r.stdout)
    check("detect reads the host's hand-over", d["slurm"] is True and d["partitions"] == ["general", "interact"]
          and d["runtime"] == "apptainer", r.stdout + r.stderr)
    check("detect lists the domains and projects under the root",
          d["domains"] == ["story"] and d["projects"] == ["One"] and d["config"] is None, r.stdout)

    r = run(tree, "--detect", env={"AGENT_HOST_SBATCH": "0"})
    check("detect reads a host with no scheduler", yaml.safe_load(r.stdout)["slurm"] is False, r.stdout)

    r = run(tree, "--machine", "box", "--slurm", "--cpu-limit", "8", "--references", "/refs",
            "--project", "One=/data/One")
    s = yaml.safe_load(r.stdout)
    check("prints the settings without --write", r.returncode == 0 and not (tree / "system/config.yaml").exists(),
          r.stderr)
    check("root is the tree", s["root"] == str(tree))
    check("the slurm block carries the partitions and the cap",
          s["jobs"]["run"] == "slurm" and s["jobs"]["slurm"]["interactive_cpu_limit"] == 8
          and s["jobs"]["slurm"]["batch_partition"] == "general", r.stdout)
    check("the spool defaults into the job system's folder", s["jobs"]["spool"].endswith("/meta/agent_def/shared_resources/jobs/spool"))
    check("references and a project's data are written", s["outside"]["references"] == "/refs"
          and s["projects"]["One"]["data"] == "/data/One")

    r = run(tree, "--machine", "mac", "--no-slurm", "--write")
    cfg = tree / "system/config.yaml"
    check("--write makes the file", r.returncode == 0 and cfg.exists(), r.stderr)
    s = yaml.safe_load(cfg.read_text())
    check("a machine with no scheduler writes run: none and no slurm block", s["jobs"] == {"run": "none"}, cfg.read_text())
    check("the system folders exist", all((tree / f).is_dir() for f in
          ["system/homes", "system/tools", "system/mirrors", "system/scratch/empty", "system/scratch/agent_tmp"]))

    r = run(tree, "--machine", "mac", "--no-slurm", "--write")
    check("a second --write refuses without --force", r.returncode != 0 and "--force" in r.stderr, r.stderr)

    r = run(tree, "--machine", "mac2", "--no-slurm", "--write", "--force")
    backups = list((tree / "system").glob("config.yaml.bak_*_before_setup"))
    check("--force keeps a dated copy and writes the new name", r.returncode == 0 and len(backups) == 1
          and yaml.safe_load(cfg.read_text())["machine"] == "mac2", r.stderr)

    cfg.write_text("root: /somewhere/else/agent_work\nmachine: mac2\n")
    r = run(tree, "--machine", "mac2", "--no-slurm", "--write", "--force")
    check("a moved machine is refused and the repointing tool named",
          r.returncode != 0 and "repoint_after_a_move" in r.stderr, r.stderr)
    r = run(tree, "--detect")
    check("detect reports the move", yaml.safe_load(r.stdout)["config"]["moved"] is True, r.stdout)

    r = run(tree, "--machine", "x", "--project", "bad")
    check("a project with no path is refused", r.returncode != 0 and "KEY=DATA_PATH" in r.stderr, r.stderr)

print(f"{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
