#!/usr/bin/env python3
"""Self-test for places.py.

What it pins is that one reading of the registries feeds both lists: the agent names a
login shell defines and the folder names RStudio opens. The faults it would catch are a
project whose registry has moved, a name that two folders would answer to, a project
whose data the machine's config names and the list leaves out, and an R name a hyphen
would make unusable.

    python3 tools/test_places.py
"""
import pathlib
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import places

FAILED = []

REGISTRY = """
short: fix
job_system: true
agents:
  - name: project_manager
    type: project_manager
    short: pm
  - name: analysis
    type: analysis
    short: analyst
  - name: statistics
    type: statistics
    short: stats
"""

CONFIG = """
root: {root}
jobs:
  spool: {root}/system/jobs/spool
outside:
  references: /elsewhere/references
projects:
  Fixture_Project:
    data: /elsewhere/data/Fixture_Project
    inputs:
      earlier_study: /elsewhere/archive/Earlier
"""


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


def fixture(registry_at="meta_data/agent_registry.yaml", config=True):
    root = pathlib.Path(tempfile.mkdtemp())
    reg = root / "analyses" / "Fixture_Project" / registry_at
    reg.parent.mkdir(parents=True, exist_ok=True)
    reg.write_text(REGISTRY, encoding="utf-8")
    (root / "meta").mkdir(exist_ok=True)
    if config:
        (root / "system").mkdir(exist_ok=True)
        (root / "system" / "config.yaml").write_text(CONFIG.format(root=root), encoding="utf-8")
    return root


def names(rows):
    return [r[0] for r in rows]


# ------------------------------------------------- the folders a project answers to

root = fixture()
rows = places.place_rows(root)
by_name = {n: str(p) for n, p, _ in rows}

expect("fix_pm" in by_name, "a project's manager has a folder name")
expect(by_name.get("fix_pm", "").endswith("Fixture_Project/project_manager"),
       "that name is the manager's own folder inside the project")
expect(by_name.get("fix") == str(root / "analyses" / "Fixture_Project"),
       "the project's short name alone is the project folder")
expect(by_name.get("fix_raw") == "/elsewhere/data/Fixture_Project",
       "the raw data the collaborator delivered has a name, from the machine's own config")
expect(by_name.get("fix_earlier_study") == "/elsewhere/archive/Earlier",
       "a further input the config names has a name too")
expect(by_name.get("meta") == str(root / "meta"), "the Meta-Agent's folder has a name")
expect(by_name.get("agent_work") == str(root),
       "the root everything sits under has a name that no shell command already uses")
expect(by_name.get("references") == "/elsewhere/references",
       "a shared input outside the tree has a name")
expect(by_name.get("spool", "").endswith("jobs/spool"),
       "the request folders where a job's log lands have a name")

expect(all(n.replace("_", "").isalnum() for n in by_name),
       "every name is one R can define, which rules out the hyphen a shell name uses")
expect(len(by_name) == len(rows), "no two folders answer to one name")

# ------------------------------------------------ the agent names the shell defines

agents = places.agent_rows(root)
expect(("fix-pm", "Fixture_Project", "project_manager", "Fix-PM-job", "-", "jobs") in agents,
       "the manager's shell name carries the name it answers to on the phone")
expect(any(r[0] == "fix-stats" and r[3] == "-" for r in agents),
       "an audit has no phone name, because nobody sits with it")
expect(all(n.replace("-", "_") in by_name for n in names(agents)),
       "every agent you can start is a folder you can open, under the same name")

# ------------------------- the agents that belong to no project, where a project tests them

tested = fixture()
reg = tested / "analyses" / "Fixture_Project" / "meta_data" / "agent_registry.yaml"
reg.write_text(REGISTRY + "auditors_tested: true\n", encoding="utf-8")
(tested / "meta" / "agent_registry.yaml").write_text(
    "agents:\n  - name: heimdall\n    type: heimdall\n    short: heimdall\n    needs_run: true\n",
    encoding="utf-8")
scorer = [r for r in places.agent_rows(tested) if r[0] == "fix-heimdall"]
expect(scorer and scorer[0][4] == "run",
       "an agent that works on one adversarial run is marked, so its name asks for the run")
expect(scorer and scorer[0][3] == "Fix-Heimdall-job",
       "it answers to a name on the phone, because a person sits with it")

# ------------------------------- a project the job system has no entries for yet

standing_up = fixture()
reg = standing_up / "analyses" / "Fixture_Project" / "meta_data" / "agent_registry.yaml"
reg.write_text(REGISTRY.replace("job_system: true", "job_system: false"), encoding="utf-8")
being_stood_up = places.place_rows(standing_up)
expect("fix_pm" in names(being_stood_up) and "fix_raw" in names(being_stood_up),
       "a project being stood up names its folders and its delivered data, which is "
       "what you type to go and look at what is there")
rows_now = places.agent_rows(standing_up)
expect(any(r[0] == "fix-pm" for r in rows_now),
       "its agents keep the name that starts one at the keyboard, which needs no job")
expect(all(r[5] == "-" for r in rows_now),
       "and every row says the job system holds no entry, so no -job name is defined")
expect(all(r[5] == "jobs" for r in places.agent_rows(root)),
       "a registered project's rows say the opposite")

# ------------------------------------------------- a registry that has not moved yet

older = fixture(registry_at="agent_registry.yaml")
expect("fix_analyst" in names(places.place_rows(older)),
       "a project keeping its registry at the root still names its folders")

# --------------------------------------------------- a machine with no config of its own

bare = fixture(config=False)
bare_names = names(places.place_rows(bare))
expect("fix_pm" in bare_names and "fix_raw" not in bare_names,
       "without a machine config the agents' folders are still named and the data is not")

# ---------------------------------------------------------- what the two readers run

for flag, wanted in (("--places", "fix_pm\t"), ("--agents", "fix-pm\t"),
                     ("--both", "#agents\nfix-pm\t")):
    out = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("places.py")), flag],
                         capture_output=True, text=True, env={"AGENT_TREE": str(root),
                                                              "PATH": "/usr/bin:/bin"})
    expect(out.returncode == 0 and wanted in out.stdout,
           f"{flag} prints tab-separated rows for the file that reads it")

out = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("places.py")), "--both"],
                     capture_output=True, text=True,
                     env={"AGENT_TREE": str(root), "PATH": "/usr/bin:/bin"})
expect(out.stdout.count("#agents") == 1 and out.stdout.count("#places") == 1
       and out.stdout.index("#agents") < out.stdout.index("#places"),
       "--both marks where one table ends and the other begins, which is how a shell "
       "splits them")

print(f"\n{len(FAILED)} expectation(s) failed")
sys.exit(1 if FAILED else 0)
