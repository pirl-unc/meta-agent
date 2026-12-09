#!/usr/bin/env python3
"""Self-test of the broker, the client and the registry on a fake Slurm and a fake Apptainer.

tests/fakebin holds sbatch, squeue, sacct and scancel that run the batch script at
once and answer from a small database, and an apptainer that records its command line
and runs the program in the directory bound at /workspace. The test lays out a job
system as it sits on the host (versions/vtest/ holding this code and a test registry,
versions/current, spool/, tuning/, control/, state/) and runs the whole path: a client
submit, a broker pass, the Slurm script, the command, status.yaml with the outcome, a
dependency chain, a failure, a cap, a cancel, a session, a session against a copy.

Most of it pins the security property of D-103: a submitted job can never increase
the permissions of the agent that submitted it. Ends with `N expectation(s) failed`.
"""
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def sh(*args, env=None, ok=True):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, env=env)
    if ok and r.returncode != 0:
        print(r.stdout, r.stderr)
    return r


TEST_ROLES = {
    "guard_exec_since": "v0.2.0",
    "roles": {
        "tester": {
            "image": {"from": "lock", "file": "agent_r"},
            "kinds": ["default", "r_step", "rerun", "audit_subject", "agent_session"],
            "copies": True, "threads": True, "rerun": True,
            "binds": [
                {"src": "{setup}", "dst": "/workspace", "mode": "rw"},
                {"src": "{lock_copy}", "dst": "/project/contract.lock.yaml", "mode": "ro"},
                {"src": "{project}/workspace", "dst": "/project/workspace", "mode": "ro"},
                {"src": "{project}/workspace/audit/tester", "dst": "/project/workspace/audit/tester", "mode": "rw", "prepare": "sentinel"},
                {"src": "{empty}", "dst": "/workspace/evaluation", "mode": "ro", "copy_only": True},
                {"src": "{empty}", "dst": "/workspace/claude_home", "mode": "ro", "copy_only": True},
                {"src": "{rerun}", "dst": "/rerun", "mode": "rw"},
                {"src": "{data}", "dst": "{data}", "mode": "ro"},
                {"src": "{each_input}", "dst": "{each_input}", "mode": "ro", "each": "project.inputs"},
                {"src": "{contract}", "dst": "/contract", "mode": "ro"},
                {"src": "{jobs}", "dst": "/jobs", "mode": "ro"},
                {"src": "{spool}", "dst": "/jobs/spool/{agent}", "mode": "rw", "prepare": "sentinel"},
                {"src": "{tools}", "dst": "{tools}", "mode": "ro", "optional": True},
            ],
            # The same access in a project that keeps one folder per agent: the project
            # read-only, this agent's folder read-write, its rules read-only above it,
            # its code and channels beside it.
            "layout": {"binds": [
                {"src": "{project}", "dst": "/project", "mode": "ro"},
                {"src": "{project}/{agent_folder}", "dst": "/project/{agent_folder}", "mode": "rw", "prepare": "sentinel"},
                {"src": "{project}/{agent_folder}/rules", "dst": "/project/{agent_folder}/rules", "mode": "ro"},
                {"src": "{general_rules}", "dst": "/general_rules", "mode": "ro"},
                {"src": "{setup}/rules", "dst": "/agent_rules", "mode": "ro"},
                {"src": "{setup}/lib", "dst": "/agent_lib/lib", "mode": "rw", "prepare": "sentinel"},
                {"src": "{setup}/comms", "dst": "/agent_lib/comms", "mode": "rw", "prepare": "sentinel"},
                {"src": "{lock_copy}", "dst": "/project/contract.lock.yaml", "mode": "ro"},
                {"src": "{rerun}", "dst": "/rerun", "mode": "rw"},
                {"src": "{data}", "dst": "{data}", "mode": "ro"},
                {"src": "{contract}", "dst": "/contract", "mode": "ro"},
                {"src": "{jobs}", "dst": "/jobs", "mode": "ro"},
                {"src": "{spool}", "dst": "/jobs/spool/{agent}", "mode": "rw", "prepare": "sentinel"},
            ]}},
        "plain": {
            "image": {"from": "site", "file": "agent_base"},
            "kinds": ["default", "agent_session"],
            "binds": [
                {"src": "{setup}", "dst": "/workspace", "mode": "rw"},
                {"src": "{jobs}", "dst": "/jobs", "mode": "ro"},
                {"src": "{spool}", "dst": "/jobs/spool/{agent}", "mode": "rw", "prepare": "sentinel"},
            ]},
        # An agent of the one-folder-per-agent tree that serves no project: its folder is
        # bound at a path of its own, which its rules and tools name, and it reads the
        # tree's first rule tier in its ordinary bind list.
        "whole": {
            "image": {"from": "site", "file": "agent_base"},
            "kinds": ["agent_session"],
            "workdir": "/whole",
            "binds": [
                {"src": "{setup}", "dst": "/whole", "mode": "rw", "prepare": "sentinel"},
                {"src": "{setup}/rules", "dst": "/whole/rules", "mode": "ro"},
                {"src": "{general_rules}", "dst": "/general_rules", "mode": "ro"},
                {"src": "{jobs}", "dst": "/jobs", "mode": "ro"},
            ]},
    }}


def layout(tmp):
    """A job system as it sits on the host, with this code released as vtest."""
    jobs = tmp / "jobs"
    code = jobs / "versions" / "vtest"
    (code / "tools").mkdir(parents=True)
    for f in ("broker.py", "jobs.py", "registry.py", "sitefile.py"):
        shutil.copy(HERE / f, code / f)
    for f in (HERE / "tools").glob("*.py"):
        shutil.copy(f, code / "tools" / f.name)
    os.symlink("vtest", jobs / "versions" / "current")
    (code / "agents.yaml").write_text(yaml.safe_dump(TEST_ROLES, sort_keys=False))
    res = tmp / "res"
    for v, files in (("v0.1.0", ("agent_r", "agent_base")), ("v0.2.0", ("agent_r",))):
        (res / "images" / "versions" / v).mkdir(parents=True)
        for f in files:
            (res / "images" / "versions" / v / f"{f}.sif").write_text("image\n")
    (res / "contracts" / "versions" / "v0.1.1").mkdir(parents=True)
    (res / "skills" / "repo").mkdir(parents=True)
    (res / "tools" / "picard" / "versions" / "v2.27.5").mkdir(parents=True)
    proj = tmp / "proj"
    (proj / "workspace").mkdir(parents=True)
    (proj / "workspace" / "README").write_text("tracked, so a clone has workspace/\n")
    (proj / "contract.lock.yaml").write_text(yaml.safe_dump(
        {"contract": {"version": "v0.1.1"}, "image": {"name": "agent_r", "version": "v0.1.0"}}))
    g = lambda *a: subprocess.run(["git", "-C", str(proj), *a], capture_output=True, text=True)
    g("init", "-q"); g("config", "user.email", "t@t"); g("config", "user.name", "t")
    g("add", "."); g("commit", "-qm", "project")
    (tmp / "data").mkdir()
    (tmp / "prior").mkdir()   # an earlier project's data, reused read-only
    # A second project, for the auditor that is pointed at one other than its own: its
    # own lock (a different image version), its own data and its own further input.
    projq = tmp / "proj_q"
    (projq / "workspace").mkdir(parents=True)
    (projq / "contract.lock.yaml").write_text(yaml.safe_dump(
        {"contract": {"version": "v0.1.1"}, "image": {"name": "agent_r", "version": "v0.2.0"}}))
    (tmp / "data_q").mkdir()
    (tmp / "prior_q").mkdir()
    # The copy of project P built in the one-folder-per-agent layout: it keeps P's name,
    # the analysis agent's workspace is analysis/output/, and this agent's folder is named
    # after the folder its code sits in. Its own repository, because the clone of it the
    # rerun uses is a clone of the copy.
    projl = tmp / "proj_layout"
    (projl / "analysis" / "output").mkdir(parents=True)
    (projl / "shared_tester" / "rules").mkdir(parents=True)
    (projl / "shared_tester" / "output").mkdir(parents=True)
    (projl / "contract.lock.yaml").write_text(yaml.safe_dump(
        {"contract": {"version": "v0.1.1"}, "image": {"name": "agent_r", "version": "v0.2.0"}}))
    gl = lambda *a: subprocess.run(["git", "-C", str(projl), *a], capture_output=True, text=True)
    gl("init", "-q"); gl("config", "user.email", "t@t"); gl("config", "user.name", "t")
    gl("add", "-A"); gl("commit", "-qm", "the copy")
    # Where that agent's code, rules and channels sit in the new tree, and the rule tier
    # every agent there reads first.
    for d in ("rules", "lib", "comms"):
        (tmp / "shared_tester" / d).mkdir(parents=True)
    (tmp / "shared_rules").mkdir()
    (tmp / "whole_setup" / "rules").mkdir(parents=True)
    (tmp / "tree_homes" / "wholer" / ".claude" / "sessions").mkdir(parents=True)
    (tmp / "tree_homes" / "wholer" / ".claude" / ".credentials.json").write_text("{}")
    for name in ("agent_setup", "other_setup"):
        (tmp / name / "claude_home" / ".claude" / "sessions").mkdir(parents=True)
        (tmp / name / "claude_home" / ".claude" / ".credentials.json").write_text("{}")
        (tmp / name / "meta_comms" / "inbox").mkdir(parents=True)
    # A login kept in the resources tree, which nothing here reads: no credentials file
    # is bound into a session (D-312). A stand-in, never a credential.
    (res / "login").mkdir(parents=True, exist_ok=True)
    (res / "login" / ".credentials.json").write_text("{}")
    site = {"paths": {"resources": str(res), "token": str(tmp / "secrets" / "jrr.token"),
                      "rerun_root": str(tmp / "scratch" / "reruns"), "trust_homes": str(tmp / "scratch" / "trust_homes"), "tmp_root": str(tmp / "scratch" / "agent_tmp"),
                      "loki_copies": str(tmp / "loki" / "mutated_data"),
                      "general_rules": str(tmp / "shared_rules"),
                      "tools": str(res / "tools")},
            "layout_projects": {"P": {"path": str(projl), "data": str(tmp / "data"),
                                      "inputs": {"prior": str(tmp / "prior")}}},
            "projects": {"P": {"path": str(proj), "data": str(tmp / "data"),
                               "inputs": {"prior": str(tmp / "prior")}},
                         "Q": {"path": str(projq), "data": str(tmp / "data_q"),
                               "inputs": {"prior_q": str(tmp / "prior_q")}}},
            "agents": {"agent": {"role": "tester", "setup": str(tmp / "agent_setup"), "project": "P",
                                 "layout_setup": str(tmp / "shared_tester")},
                       "other": {"role": "plain", "setup": str(tmp / "other_setup"), "image_version": "v0.1.0"},
                       "wholer": {"role": "whole", "setup": str(tmp / "whole_setup"),
                                  "home": str(tmp / "tree_homes" / "wholer"), "image_version": "v0.1.0"}},
            # Two aliases for one agent, the shorter of them on the project the sessions
            # here do not serve, so a job named without reading the request's project is
            # named q-ag and the test says so.
            "agent_aliases": {"q-ag": {"agent": "agent", "project": "Q"},
                              "p-agent": {"agent": "agent", "project": "P"}}}
    (code / "site.yaml").write_text(yaml.safe_dump(site, sort_keys=False))
    for d in ("spool/agent", "spool/other", "spool/wholer", "tuning/settings", "control", "state"):
        (jobs / d).mkdir(parents=True)
    return jobs, code, proj


def binds_of(script):
    """[(src, dst, mode)] from the --bind arguments of a rendered Slurm script."""
    words = shlex.split(script.replace("\\\n", " "), comments=False, posix=True)
    return [tuple(words[i + 1].rsplit(":", 2)) for i, w in enumerate(words) if w == "--bind"]


def main():
    # --- the registry refuses anything that is not plain data --------------------------
    sys.path.insert(0, str(HERE))
    import registry
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        shutil.copy(HERE / "agents.yaml", td / "agents.yaml")
        shutil.copy(HERE / "site.example.yaml", td / "site.yaml")
        try:
            reg = registry.Registry(td, td)
            expect(set(reg.agents) and all(a["role"] in reg.roles for a in reg.agents.values()),
                   "the real agents.yaml validates against site.example.yaml")
        except registry.RegistryError as e:
            expect(False, f"the real agents.yaml validates against site.example.yaml ({e})")
        # What the queue calls an agent. The short name a person types is the one a job
        # name has room for, and `project_manager_Hess_DH82_Neoantigen_2026` fills the
        # column without saying which session it is (the user, 2026-10-18).
        reg = registry.Registry(td, td)
        expect(reg.short("project_manager_Hess_DH82_Neoantigen_2026") == "hess-pm",
               "an agent is named in the queue by the shortest name site.yaml lets you type")
        expect(reg.short("an_agent_with_no_alias") == "an_agent_with_no_alias",
               "and an agent with no alias keeps its own name")
        # An agent that serves whichever project it is pointed at has an alias for each,
        # and the name has to say which it served: a session of the RAFT assistant
        # pointed at the Dotti TCR-seq project ran under the Hess name (the user,
        # 2026-10-26).
        expect(reg.short("raft") == "hess-raft",
               "an agent with an alias per project keeps the shortest when no project is named")
        expect(reg.short("raft", "Brudno_InVivoCART_2026") == "brudno-raft",
               "and is named after the project the request names, resolved through that project's alias")
        expect(reg.short("raft", "Example_Project") == "hess-raft",
               "a project no alias serves leaves the name as it was")
        # The analysis agent in a project that keeps one folder per agent. Its production
        # steps are batch jobs, so the folder the broker binds read-write, the spool it
        # submits through and the two rule tiers decide whether that project can run at
        # all; without the spool a session there could write its own folder and compute
        # nothing. The evaluators' lists are exercised against the fake role below; this
        # reads the real one, which is what a release installs.
        alay = {(b["dst"], b["mode"]) for b in reg.roles["analysis"]["layout"]["binds"]}
        expect(("/project/{agent_folder}", "rw") in alay and ("/project", "ro") in alay
               and ("/project/{agent_folder}/rules", "ro") in alay,
               "the analysis agent writes its own folder in such a project and reads the project around it")
        expect(("/jobs/spool/{agent}", "rw") in alay and ("/jobs", "ro") in alay,
               "and submits its batch steps through its own request folder")
        expect(("/general_rules", "ro") in alay and ("/agent_rules", "ro") in alay,
               "with both rule tiers above it read-only")
        expect(not any(d in ("/workspace", "/project/workspace") for d, _ in alay),
               "and nothing of the one-workspace shape comes with it")
        # Where the session's sign-in and transcripts go. In the tree the home cannot sit
        # in the folder the agent writes, and the tree's own launcher binds
        # system/homes/analysis_<project>, so the broker has to bind that same home or one
        # agent's work in one tree is split over two homes by who started it.
        expect(reg.home_path("Example_Project", layout=True, project="Example_Project")
               == "/path/to/lab/agent_work/system/homes/analysis_Example_Project",
               "an analysis session in the tree keeps its home in the tree, one per project")
        expect(reg.home_path("Example_Project") == "/path/to/lab/analyses/Example_Project/claude_home",
               "and a session in the project it keeps one workspace for keeps the home beside that setup")
        expect(reg.home_path("rationale", layout=True, project="Example_Project")
               == "/path/to/lab/auditing_agents/rationale/claude_home",
               "an evaluator's home follows the agent into the tree, which is what its type folder links to")
        expect(reg.home_for("Example_Project", {"project": "layout:Example_Project"})
               == reg.home_path("Example_Project", layout=True, project="Example_Project")
               and reg.home_for("Example_Project", {}) == reg.home_path("Example_Project"),
               "and the broker finds that same home from the context it recorded, which is where the transcript is")
        for label, mutate in (
                ("an extra_apptainer_args field", lambda r: r["roles"]["plain"].update(extra_apptainer_args=["--bind", "/:/host"])),
                ("a literal host path as a source", lambda r: r["roles"]["plain"]["binds"].append({"src": "/etc", "dst": "/etc2", "mode": "ro"})),
                ("a bind over /claude_home", lambda r: r["roles"]["plain"]["binds"].append({"src": "{setup}", "dst": "/claude_home", "mode": "rw"})),
                ("a mode other than ro or rw", lambda r: r["roles"]["plain"]["binds"].__setitem__(1, {"src": "{jobs}", "dst": "/jobs", "mode": "rwx"})),
                ("an unknown symbol", lambda r: r["roles"]["plain"]["binds"].append({"src": "{home}", "dst": "/h", "mode": "ro"})),
                ("an each naming neither the project's inputs nor a list",
                 lambda r: r["roles"]["plain"]["binds"].append({"src": "{each_setup}", "dst": "/x", "mode": "ro", "each": "not a list"})),
                ("{each_input} outside the project's inputs list",
                 lambda r: r["roles"]["plain"]["binds"].append({"src": "{each_input}", "dst": "{each_input}", "mode": "ro", "each": "watched"})),
                ("a kind nobody defined", lambda r: r["roles"]["plain"]["kinds"].append("anything")),
            # A bind made only against a Loki copy exists to hide a path, so it carries
            # an empty source read-only and nothing else can wear the flag.
            ("a copy_only bind with a real source",
             lambda r: r["roles"]["plain"]["binds"].append({"src": "{setup}", "dst": "/x", "mode": "rw", "copy_only": True})),
            ("a copy_only bind that is read-write",
             lambda r: r["roles"]["plain"]["binds"].append({"src": "{empty}", "dst": "/x", "mode": "rw", "copy_only": True})),
            # The layout list has to bind the folder the agent works in, as the ordinary
            # list has to bind /workspace.
            ("a layout list that does not bind the agent's own folder read-write",
             lambda r: r["roles"]["tester"]["layout"]["binds"].pop(1)),
            ("a layout block with a key nobody defined",
             lambda r: r["roles"]["tester"]["layout"].update(workdir="/elsewhere")),
            ("a layout home that is neither per_project nor absent",
             lambda r: r["roles"]["tester"]["layout"].update(home="per_agent")),
            ("{agent_folder} in the list for a project with one workspace, where it has no value",
             lambda r: r["roles"]["plain"]["binds"].append({"src": "{project}/{agent_folder}", "dst": "/x", "mode": "ro"}))):
            doc = yaml.safe_load(yaml.safe_dump(TEST_ROLES))
            mutate(doc)
            try:
                registry.validate_roles(doc)
                expect(False, f"agents.yaml with {label} is refused")
            except registry.RegistryError:
                expect(True, f"agents.yaml with {label} is refused")

    real_roles = yaml.safe_load((HERE / "agents.yaml").read_text())["roles"]
    for label, mutate in (
            ("a project key nobody defined", lambda s: s["projects"]["Example_Project"].update(extra="/elsewhere")),
            ("a project input that is not an absolute path", lambda s: s["projects"]["Example_Project"].update(inputs={"prior": "datasets/Earlier"})),
            ("a project input that repeats the project's data", lambda s: s["projects"]["Example_Project"].update(inputs={"prior": "/path/to/datasets/Example_Project"})),
            ("a project input inside another", lambda s: s["projects"]["Example_Project"].update(
                inputs={"prior": "/path/to/datasets/Earlier", "prior_part": "/path/to/datasets/Earlier/refs"})),
            ("no paths.references where an agent's role binds the reference root",
             lambda s: s["paths"].pop("references")),
            ("no paths.tools where an agent's role binds the shared tool store",
             lambda s: s["paths"].pop("tools")),
            ("no paths.workflows where an agent's role binds the pinned RAFT/LENS release",
             lambda s: s["paths"].pop("workflows")),
            ("no paths.workflows_dev where an agent's role binds the development clone",
             lambda s: s["paths"].pop("workflows_dev")),
            ("no paths.general_rules where an agent's layout list binds the general rule tier",
             lambda s: s["paths"].pop("general_rules")),
            ("no paths.layout_homes where a role takes its Claude home from the tree",
             lambda s: s["paths"].pop("layout_homes")),
            ("a layout project with a key nobody defined",
             lambda s: s["layout_projects"]["Example_Project"].update(extra="/elsewhere")),
            ("a layout project path that is not absolute",
             lambda s: s["layout_projects"]["Example_Project"].update(path="agent_work/analyses/Example_Project")),
            ("a layout_setup for an agent whose role has no layout list",
             lambda s: s["agents"]["presenter"].update(layout_setup="/path/to/lab/agent_work/meta/shared_resources/presenter"))):
        doc = yaml.safe_load((HERE / "site.example.yaml").read_text())
        mutate(doc)
        try:
            registry.validate_site(doc, real_roles)
            expect(False, f"site.yaml with {label} is refused")
        except registry.RegistryError:
            expect(True, f"site.yaml with {label} is refused")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        jobs, code, proj = layout(tmp)
        db = tmp / "slurmdb"; db.mkdir()
        alog = tmp / "apptainer.log"
        env = dict(os.environ, PATH=f"{HERE / 'tests' / 'fakebin'}:{os.environ['PATH']}", FAKE_SLURM_DB=str(db),
                   FAKE_APPTAINER_LOG=str(alog), JOBS_DIR=str(jobs))
        policy = {"poll_seconds": 1, "partition": "test", "account": None, "session_model": "opus[1m]",
                  "kinds": {"default": {"cpus": 1, "mem": "1G", "time": "00:10:00"}, "r_step": {"cpus": 4, "mem": "8G", "time": "01:00:00"}},
                  "caps": {"cpus": 2, "mem": "4G", "time": "00:30:00", "concurrent_per_spool": 20}}
        pol = jobs / "tuning" / "policy.yaml"; pol.write_text(yaml.safe_dump(policy))
        spool, ospool = jobs / "spool" / "agent", jobs / "spool" / "other"
        setup = tmp / "agent_setup"
        cenv = dict(env, JOBS_SPOOL=str(spool))
        broker = lambda e=env: sh(code / "broker.py", jobs, "--once", env=e)
        client = code / "jobs.py"
        reg = registry.Registry(code, jobs)

        # --- an ordinary job: the whole path -------------------------------------------
        r = sh(client, "submit", "--command", "touch hello.txt", "--name", "hello", "--kind", "r_step", env=cenv)
        j1 = r.stdout.strip()
        job = yaml.safe_load((spool / j1 / "job.yaml").read_text())
        expect(r.returncode == 0 and job["argv"] == ["touch", "hello.txt"] and "command" not in job and not (spool / j1 / "command.sh").exists(),
               "submit writes the program and its arguments, not a shell string or command.sh")
        r = broker()
        expect(r.returncode == 0 and "submitted as 1000" in r.stdout, "the broker submits the job (fake id 1000)")
        st = yaml.safe_load((spool / j1 / "status.yaml").read_text())
        expect(st["state"] == "PENDING" and st["requested"] == {"cpus": 2, "mem": "4G", "time": "00:30:00"} and sorted(st["capped"]) == ["cpus", "mem", "time"],
               "r_step asked 4 cpu / 8G / 1 h and was capped to 2 / 4G / 30 min, recorded")
        expect((spool / ".broker_heartbeat").exists(), "the broker wrote a heartbeat")

        # A request folder named after no agent in the running version. An empty one is
        # what a request that was never registered leaves behind, and saying so every
        # pass buried the log: one such folder wrote several hundred lines over two days
        # (2026-10-27, 2026-10-28). A folder holding a request is still reported, once in
        # the life of a broker job, which this pass shows; --once gives each pass its own
        # process, so the suppression across passes is not what this reads. The folder
        # stays where it is afterwards, which is also what the broker must tolerate.
        stranger = jobs / "spool" / "stranger"
        (stranger / "20260101_000000_session").mkdir(parents=True)
        r = broker()
        expect("stranger" not in r.stdout, "an empty request folder for no agent is not reported")
        (stranger / "20260101_000000_session" / "job.yaml").write_text(yaml.safe_dump({"kind": "agent_session"}))
        r = broker()
        expect(r.stdout.count("stranger: not an agent") == 1,
               "a request in such a folder is reported once, naming the folder")
        broker()
        st = yaml.safe_load((spool / j1 / "status.yaml").read_text())
        expect(st["state"] == "COMPLETED" and st["exit_code"] == 0 and st["max_rss"] == "2048K" and st["elapsed"] == "00:00:03",
               "second pass: COMPLETED with exit code, elapsed and max RSS from sacct")
        expect(st["cpu_time"] == "00:02.500", "the batch step's TotalCPU is recorded as cpu_time")
        local_noon = time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(time.mktime(time.strptime("2026-09-18T12:00:00", "%Y-%m-%dT%H:%M:%S"))))
        expect(st["started_at"] == local_noon and st["ended_at"].endswith("+0000"), "sacct's local start and end are written as UTC with an offset")
        expect((setup / "hello.txt").exists(), "the command ran in the agent's image at /workspace")
        built = (jobs / "state" / "agent" / f"{j1}.slurm.sh").read_text()
        plan = reg.plan("agent", session=False)
        want = {(s, d, m) for s, d, m in plan.binds if not s.startswith("${")}
        want |= {(f, f, "ro") for f in ("/etc/resolv.conf", "/etc/hosts")}
        got = binds_of(built)
        got_plain = {b for b in got if not b[0].startswith("$")}
        expect(got_plain == want and ("$JOB_HOME", "/claude_home", "rw") in got and f"JOB_HOME={spool / j1 / 'home'}" in built
               and ("${LOCK}", "/project/contract.lock.yaml", "ro") in got,
               "every bind in the Slurm script comes from the registry: the plan's, the job's own home and the lock copy, and the node's resolver files, nothing else")
        expect((str(tmp / "prior"), str(tmp / "prior"), "ro") in got_plain,
               "a batch job binds the project's further input locations read-only at their own host paths")
        store = str(tmp / "res" / "tools")
        expect((store, store, "ro") in got_plain,
               "a batch job binds the shared tool store read-only at its own host path")
        no_store = registry.Registry(code, jobs)
        no_store.paths = {k: v for k, v in no_store.paths.items() if k != "tools"}
        try:
            no_store.plan("agent", session=False)
            expect(False, "a role that binds the tool store is refused when site.yaml names no paths.tools")
        except registry.RegistryError:
            expect(True, "a role that binds the tool store is refused when site.yaml names no paths.tools")
        no_inputs = registry.Registry(code, jobs)
        no_inputs.projects["P"] = {k: v for k, v in no_inputs.projects["P"].items() if k != "inputs"}
        expect(not any(str(tmp / "prior") in src for src, _, _ in no_inputs.plan("agent", session=False).binds),
               "a project that names no input locations gets no such bind")
        # An input folder that is not on this machine, or that a scratch purge has taken:
        # the row says optional, so the plan leaves it out and every other bind stands.
        # Nothing checks a source's existence at plan time, so without optional the
        # session is built and Apptainer refuses it at container creation instead.
        purged = registry.Registry(code, jobs)
        purged.projects["P"]["inputs"] = dict(purged.projects["P"]["inputs"],
                                              gone=str(tmp / "no_such_input"))
        row = next(b for b in purged.roles["tester"]["binds"] if b.get("each") == "project.inputs")
        row["optional"] = True
        kept = purged.plan("agent", session=False).binds
        expect(not any(str(tmp / "no_such_input") in src for src, _, _ in kept),
               "an input folder that is not there is left out of the plan where the row is optional")
        expect((str(tmp / "prior"), str(tmp / "prior"), "ro") in {(s, d, m) for s, d, m in kept},
               "and the input folder that is there is still bound")

        # An agent that watches the whole system reads the one-folder-per-agent tree's
        # machine config, and nothing inside a Claude home there: a session folder in a
        # home holds that session's peer token beside its records, so the minutes are
        # counted from a record written outside the homes, not by reading them.
        watcher = registry.Registry(code, jobs)
        (tmp / "agent_work" / "system" / "homes" / "analysis_P" / ".claude" / "sessions").mkdir(parents=True, exist_ok=True)
        (tmp / "agent_work" / "system" / "config.yaml").write_text("jobs: {}\n")
        watcher.paths["layout_root"] = str(tmp / "agent_work")
        watcher.roles["plain"]["binds"] = list(watcher.roles["plain"]["binds"]) + [
            {"src": "{layout_root}/system/config.yaml", "dst": "/tree/config.yaml", "mode": "ro", "optional": True}]
        wbinds = {(src, dst, mode) for src, dst, mode in watcher.plan("other", session=True).binds}
        expect((str(tmp / "agent_work" / "system" / "config.yaml"), "/tree/config.yaml", "ro") in wbinds,
               "the tree's machine config is bound read-only")
        expect(not any("homes" in src for src, _, _ in wbinds),
               "and no role binds a Claude home of that tree, or any folder inside one")
        no_tree = registry.Registry(code, jobs)
        no_tree.roles["plain"]["binds"] = list(no_tree.roles["plain"]["binds"]) + [
            {"src": "{layout_root}/system/config.yaml", "dst": "/tree/config.yaml", "mode": "ro"}]
        try:
            no_tree.plan("other", session=True)
            expect(False, "a role that binds the tree is refused where site.yaml names no paths.layout_root")
        except registry.RegistryError as e:
            expect("names no paths.layout_root" in str(e),
                   f"a role that binds the tree is refused where site.yaml names no paths.layout_root: {e}")
        try:
            no_tree.plan("other", session=True)
            expect(False, "a role that binds the tree is refused where site.yaml names no paths.layout_root")
        except registry.RegistryError as e:
            expect("names no paths.layout_root" in str(e),
                   f"a role that binds the tree is refused where site.yaml names no paths.layout_root: {e}")

        # --- an agent of the tree that serves no project -------------------------------
        wplan = reg.plan("wholer", session=True)
        wbinds = {(src, dst, mode) for src, dst, mode in wplan.binds}
        expect(wplan.workdir == "/whole" and (str(tmp / "whole_setup"), "/whole", "rw") in wbinds,
               "its folder is bound at the path its role names, and that is where it works")
        expect((str(tmp / "whole_setup" / "rules"), "/whole/rules", "ro") in wbinds
               and (str(tmp / "shared_rules"), "/general_rules", "ro") in wbinds,
               "its own rules are read-only to it, and it reads the tree's first rule tier")
        expect(wplan.claude_home == str(tmp / "tree_homes" / "wholer")
               and (wplan.claude_home, "/claude_home", "rw") in wbinds,
               "its Claude home is the one site.yaml names, outside the folder it writes, so "
               "the broker's session and the tree launcher's share one set of transcripts")
        expect(wplan.project is None and not any("/project" in dst for _, dst, _ in wbinds),
               "no project is bound, because it serves none")
        expect((str(tmp / "whole_setup"), "sentinel") in wplan.prepare,
               "the folder it writes gets the guard's marker before it is bound")

        # A role whose working tree it does not bind read-write, or whose working tree is
        # not an absolute container path, is refused where the mistake is readable.
        for mutate, why, label in (
                (lambda r: r["whole"].update(workdir="/elsewhere"), "where this agent works",
                 "a role whose working tree is not bound read-write"),
                (lambda r: r["whole"].update(workdir="whole"), "absolute container path",
                 "a role whose working tree is a relative path"),
                (lambda r: r["whole"].update(workdir="/{agent_folder}"), "absolute container path",
                 "a role whose working tree carries a name to fill")):
            doc = yaml.safe_load(yaml.safe_dump(TEST_ROLES, sort_keys=False))
            mutate(doc["roles"])
            try:
                registry.validate_roles(doc)
                expect(False, f"{label} is refused")
            except registry.RegistryError as e:
                expect(why in str(e), f"{label} is refused: {e}")
        bad_site = yaml.safe_load((code / "site.yaml").read_text())
        bad_site["agents"]["wholer"]["home"] = "tree_homes/wholer"
        try:
            registry.validate_site(bad_site, TEST_ROLES["roles"])
            expect(False, "a home that is not an absolute path is refused")
        except registry.RegistryError as e:
            expect("home" in str(e), f"a home that is not an absolute path is refused: {e}")

        # --- pointed at another project this location lists ----------------------------
        qplan = reg.plan("agent", session=False, project_key="project:Q")
        qbinds = {(src, dst, mode) for src, dst, mode in qplan.binds}
        expect((str(tmp / "proj_q" / "workspace"), "/project/workspace", "ro") in qbinds
               and (str(tmp / "data_q"), str(tmp / "data_q"), "ro") in qbinds
               and (str(tmp / "prior_q"), str(tmp / "prior_q"), "ro") in qbinds
               and not any(src == str(tmp / "prior") for src, _, _ in qbinds),
               "project:<name> binds that project's workspace, its data and its own input "
               "locations, and not the agent's usual project's")
        expect(qplan.image_version == "v0.2.0"
               and qplan.lock_source == str(tmp / "proj_q" / "contract.lock.yaml")
               and qplan.context["project"] == "project:Q",
               "the image and the lock copy come from the named project's lock, and the "
               "context records the key so the session's own jobs run against it too")
        expect((str(tmp / "proj_q" / "workspace" / "audit" / "tester"), "sentinel") in qplan.prepare,
               "the auditor's own subtree is created in the named project before it is bound")
        for bad, why in (("project:nope", "no project in site.yaml"),
                         ("project:", "is not `default`"),
                         ("copy:run1", "is not `default`")):
            try:
                reg.plan("agent", session=False, project_key=bad)
                expect(False, f"the project key {bad!r} is refused")
            except registry.RegistryError as e:
                expect(why in str(e), f"the project key {bad!r} is refused: {e}")
        try:
            reg.plan("other", session=False, project_key="project:Q")
            expect(False, "a role that is not run against another project is refused project:<name>")
        except registry.RegistryError as e:
            expect("copies" in str(e), "a role that is not run against another project is refused project:<name>")

        # --- an agent that serves whichever project it is pointed at --------------------
        # Its site.yaml entry carries needs_project, so a request has to name one: taking
        # the entry's default silently built the wrong project's work (the presenter, which
        # could only ever present the project its entry named, 2026-10-23).
        serves = registry.Registry(code, jobs)
        serves.agents["agent"] = dict(serves.agents["agent"], needs_project=True)
        try:
            serves.plan("agent", session=True)
            expect(False, "an agent with needs_project is refused a request that names no project")
        except registry.RegistryError as e:
            expect("has to name one" in str(e) and "needs_project" in str(e),
                   f"an agent with needs_project is refused a request that names no project: {e}")
        sp = serves.plan("agent", session=True, project_key="project:Q")
        expect((str(tmp / "proj_q" / "workspace"), "/project/workspace", "ro") in
               {(src, dst, mode) for src, dst, mode in sp.binds}
               and sp.context["project"] == "project:Q",
               "and it runs against the project the request names")
        # The two settings have to agree: needs_project without the role's copies refuses
        # a request that names a project and refuses one that does not, so no request of
        # that agent could run. The release's registry check is where that is caught.
        bad_site = {"paths": dict(reg.site["paths"]), "projects": dict(reg.site["projects"]),
                    "agents": {"other": dict(reg.site["agents"]["other"], needs_project=True)}}
        try:
            registry.validate_site(bad_site, reg.roles)
            expect(False, "needs_project on an agent whose role takes no other project is refused")
        except registry.RegistryError as e:
            expect("copies" in str(e),
                   f"needs_project on an agent whose role takes no other project is refused: {e}")
        expect("--workdir" in built and f"{tmp / 'scratch' / 'agent_tmp' / 'agent'}/{j1}" in built,
               "a job's /tmp is on scratch through --workdir, one folder per job, not the 64 MB tmpfs")
        expect("--partition=test" in built and "apptainer exec" in built and "launch.sh" not in built and "command.sh" not in built,
               "the script is self-contained: no launcher and no command file in the agent's folder is read when it runs")
        expect(str(proj / "workspace" / "audit" / "tester" / ".allow_agent_work") in built
               and (proj / "workspace" / "audit" / "tester" / ".allow_agent_work").exists(),
               "a read-write bind marked sentinel is created with its .allow_agent_work before the image starts")
        expect((jobs / "state" / "agent" / f"{j1}.yaml").exists() and st.get("context") == {"project": "default", "claude_home": "default",
                                     "rerun": "default", "remote_control": "default"},
               "the request was stamped with the default context under state/, which no agent writes")
        # A session the user drives from a phone (D-249). It is a context key, so
        # a request naming it without an endorsement under control/ is refused:
        # an agent cannot give itself a session that may ask for anything.
        import importlib.util as _ilu
        _spec = _ilu.spec_from_file_location("brk", code / "broker.py")
        _brk = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_brk)
        expect("remote_control" in _brk.CONTEXT_KEYS,
               "remote_control is a context key, so only an endorsed request may ask for one")
        r = sh(client, "wait", j1, env=cenv)
        expect(r.returncode == 0 and "COMPLETED" in r.stdout, "wait returns 0 for a completed job")

        # --- argv stays argv; shell syntax runs inside the container --------------------
        (spool / "20260101_000000_literal").mkdir()
        (spool / "20260101_000000_literal" / "job.yaml").write_text(yaml.safe_dump(
            {"argv": ["touch", "a b.txt", "$(id).txt", ";x"], "kind": "default", "name": "literal"}))
        jenv = sh(client, "submit", "--command", "GREETING=hi printenv GREETING", "--name", "env", env=cenv).stdout.strip()
        jsh = sh(client, "submit", "--command", "echo chained > c1.txt && cat c1.txt > c2.txt", "--name", "chained", env=cenv).stdout.strip()
        broker(); broker()
        expect((setup / "a b.txt").exists() and (setup / "$(id).txt").exists() and (setup / ";x").exists(),
               "arguments with spaces and shell characters reach the program as literal words")
        jj = yaml.safe_load((spool / jenv / "job.yaml").read_text())
        expect(jj["env"] == {"GREETING": "hi"} and jj["argv"] == ["printenv", "GREETING"] and (spool / jenv / "stdout.log").read_text().strip() == "hi",
               "leading NAME=value words become the job's environment")
        jc = yaml.safe_load((spool / jsh / "job.yaml").read_text())
        expect(jc["argv"][:2] == ["bash", "-c"] and (setup / "c2.txt").read_text().strip() == "chained",
               "a command with && runs as bash -c inside the container; the broker parses nothing")

        # --- a request cannot add authority ----------------------------------------------
        def put(sp, name, job):
            d = sp / name; d.mkdir(); (d / "job.yaml").write_text(yaml.safe_dump(job)); return d
        evil_img = tmp / "evil.sif"; evil_img.write_text("x")
        put(spool, "20260101_000001_extra", {"argv": ["touch", "extra.txt"], "kind": "default", "name": "extra",
                                              "image": str(evil_img), "binds": [f"{tmp}:/host:rw"], "apptainer_args": ["--writable"],
                                              "launch": "bash /tmp/x.sh"})
        put(spool, "20260101_000002_project", {"argv": ["true"], "kind": "default", "project": str(tmp)})
        put(spool, "20260101_000003_home", {"argv": ["true"], "kind": "agent_session", "claude_home": str(tmp / "other_setup" / "claude_home")})
        put(spool, "20260101_000004_loop", {"kind": "analysis_loop"})
        put(ospool, "20260101_000005_kind", {"argv": ["true"], "kind": "r_step"})
        put(spool, "bad name\n#SBATCH --x", {"argv": ["true"], "kind": "default"}) if os.name == "posix" else None
        broker(); broker()
        sx = (jobs / "state" / "agent" / "20260101_000001_extra.slurm.sh").read_text()
        expect(str(evil_img) not in sx and f"{tmp}:/host" not in sx and "--writable" not in sx and "/tmp/x.sh" not in sx
               and (setup / "extra.txt").exists(),
               "image, binds, Apptainer arguments or a launcher named in a request are never read")
        for name, why, what in (("20260101_000002_project", "only a request endorsed", "a request naming a host path as its project is refused"),
                                ("20260101_000003_home", "only a request endorsed", "a request naming another agent's Claude home is refused"),
                                ("20260101_000004_loop", "not from an agent's own folder", "a loop that would run on the host is refused from an agent's own folder")):
            s_ = yaml.safe_load((spool / name / "status.yaml").read_text())
            expect(s_["state"] == "FAILED" and why in s_["reason"], what)
        sk = yaml.safe_load((ospool / "20260101_000005_kind" / "status.yaml").read_text())
        expect(sk["state"] == "FAILED" and "not one other may ask for" in sk["reason"], "a kind the registry does not give that agent is refused")
        sb = yaml.safe_load((spool / "bad name\n#SBATCH --x" / "status.yaml").read_text())
        expect(sb["state"] == "FAILED" and "folder's name" in sb["reason"], "a request folder whose name could add a line to the script is refused")

        # --- the lock can pin only a released image and contract -------------------------
        lock = yaml.safe_load((proj / "contract.lock.yaml").read_text())
        (proj / "contract.lock.yaml").write_text(yaml.safe_dump({**lock, "image": {"version": "v0.1.0/../../../evil"}}))
        jl = sh(client, "submit", "--command", "true", "--name", "lockimg", env=cenv).stdout.strip()
        broker()
        sl = yaml.safe_load((spool / jl / "status.yaml").read_text())
        expect(sl["state"] == "FAILED" and "is not vX.Y.Z" in sl["reason"], "a lock pinning anything but a released image version is refused")
        (proj / "contract.lock.yaml").write_text(yaml.safe_dump(lock))

        # --- a session against another project this location lists ----------------------
        r = sh(code / "tools" / "session.py", "agent", "--project", "project:Q", env=env)
        jq = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
        expect(r.returncode == 0 and jq and yaml.safe_load(
                   (jobs / "control" / "agent" / f"{jq}.yaml").read_text()).get("project") == "project:Q",
               "session.py endorses a session asked for against another project this location lists")
        r = sh(code / "tools" / "session.py", "agent", "--project", "project:nope", env=env, ok=False)
        expect(r.returncode != 0 and "no project in site.yaml" in (r.stderr + r.stdout),
               "a session named against a project this location does not list is refused")
        r = sh(code / "tools" / "session.py", "other", "--project", "project:Q", env=env, ok=False)
        expect(r.returncode != 0 and "copies" in (r.stderr + r.stdout),
               "an agent whose role is not run against another project cannot be pointed at one")
        # That request is finished here, so the next session request is not refused for
        # overlapping it (session.py: one session request at a time).
        (spool / jq / "status.yaml").write_text(yaml.safe_dump({"state": "COMPLETED"}))

        # --- a session, and its jobs, against a Loki copy --------------------------------
        copy = tmp / "loki" / "mutated_data" / "run1" / "project"
        (copy / "workspace").mkdir(parents=True); shutil.copy(proj / "contract.lock.yaml", copy / "contract.lock.yaml")
        th = tmp / "scratch" / "trust_homes" / "r1" / "agent" / ".claude"; th.mkdir(parents=True); (th / ".credentials.json").write_text("{}")
        expect(any(src == str(tmp / "prior") for src, _, _ in
                   reg.plan("agent", session=False, project_key="loki:run1").binds),
               "a Loki copy still reads the originals of the project it is a copy of")
        r = sh(code / "tools" / "session.py", "agent", "--project", "loki:run1", "--claude-home", "trust:r1", "--rerun", "trust:r1", env=env)
        js = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
        expect(r.returncode == 0 and (jobs / "control" / "agent" / f"{js}.yaml").exists(),
               "session.py, run where control/ is writable, endorses the context it names")
        r = sh(code / "tools" / "session.py", "other", "--project", "loki:run1", env=env, ok=False)
        expect(r.returncode != 0 and "copies" in (r.stderr + r.stdout), "an agent whose role takes no copies cannot be pointed at one")
        broker(dict(env, FAKE_SLURM_HOLD="1"))
        ss = (jobs / "state" / "agent" / f"{js}.slurm.sh").read_text()
        sb_ = binds_of(ss)
        expect(("%s/workspace" % copy, "/project/workspace", "ro") in sb_
               and (str(tmp / "scratch" / "trust_homes" / "r1" / "agent"), "/claude_home", "rw") in sb_
               and (str(tmp / "scratch" / "reruns" / "r1_rerun"), "/rerun", "rw") in sb_,
               "the endorsed session binds the copy, the fresh home and the copy's clone")
        expect("apptainer run" in ss and "--model 'opus[1m]'" in ss and "--permission-mode dontAsk" in ss and "#SBATCH --job-name=p-agent-1\n" in ss,
               "the session is Claude Code in print mode on the policy's model, named after the project it serves and its slot, with nothing saying it is a job: the partition says that")
        jcopy = sh(client, "submit", "--command", "true", "--name", "during", env=cenv).stdout.strip()
        broker()
        sj = (jobs / "state" / "agent" / f"{jcopy}.slurm.sh").read_text()
        expect(("%s/workspace" % copy, "/project/workspace", "ro") in binds_of(sj) and "clone -q" in sj,
               "a job the session asks for while it is live runs against the same copy, and never resets the clone")
        forged = put(spool, "20260101_000006_forged", {"kind": "agent_session", "project": "loki:run1"})
        broker()
        sf = yaml.safe_load((forged / "status.yaml").read_text())
        expect(sf["state"] == "FAILED" and "endorsed" in sf["reason"], "a session naming a copy without an endorsement is refused")
        (jobs / "control" / "other").mkdir()
        (jobs / "control" / "other" / "20260101_000007_steal.yaml").write_text(yaml.safe_dump(
            {"kind": "agent_session", "project": "default", "claude_home": str(tmp / "agent_setup" / "claude_home"), "rerun": "default"}))
        steal = put(ospool, "20260101_000007_steal", {"kind": "agent_session"})
        broker()
        s7 = yaml.safe_load((steal / "status.yaml").read_text())
        expect(s7["state"] == "FAILED" and "trust:<run id>" in s7["reason"],
               "even an endorsement cannot name a Claude home by path; another agent's home is unreachable")

        # --- a session, and its jobs, against the copy built in the layout --------------
        # The copy keeps the project's name and sits in the tree that gives every agent a
        # folder of its own, so the role's second bind list is what the session gets: the
        # project read-only, this agent's folder read-write, its code beside it, and the
        # working tree moved out of /workspace (the layout's bind tables, D-365).
        projl, typel = tmp / "proj_layout", tmp / "shared_tester"
        prod, lay = reg.plan("agent", session=True), reg.plan("agent", session=True, project_key="layout:P")
        pd = {d: (s, m) for s, d, m in prod.binds}
        ld = {d: (s, m) for s, d, m in lay.binds}
        expect(lay.workdir == "/project/shared_tester" and prod.workdir == "/workspace",
               "the agent works in its own folder in the copy, and at /workspace in the project it keeps one workspace for")
        expect(ld.get("/project") == (str(projl), "ro") and ld.get("/project/shared_tester") == (str(projl / "shared_tester"), "rw")
               and ld.get("/project/shared_tester/rules") == (str(projl / "shared_tester" / "rules"), "ro"),
               "it writes its own folder in the copy, reads its project rules above it and the project around it")
        expect(ld.get("/agent_lib/lib") == (str(typel / "lib"), "rw")
               and ld.get("/agent_rules") == (str(typel / "rules"), "ro")
               and ld.get("/general_rules") == (str(tmp / "shared_rules"), "ro"),
               "its code is read-write beside it and both rule tiers above it are read-only")
        expect("/workspace" not in ld and "/project/workspace" not in ld,
               "and nothing of the older shape comes with it: no /workspace, no project workspace")
        expect(ld.get("/claude_home") == pd.get("/claude_home"),
               "an agent whose role names no home in the tree keeps the one beside its setup, in either tree")
        expect(lay.rerun != prod.rerun and lay.data_link == "analysis/output/data",
               "the copy's rerun clone is a directory of its own, and the data link follows the copy's shape")
        expect("AGENT_WORKDIR" not in ss,
               "a session in a project with one workspace is told nothing about a working tree")
        (spool / js / "status.yaml").write_text(yaml.safe_dump({"state": "COMPLETED"}))
        r = sh(code / "tools" / "session.py", "agent", "--project", "layout:P", env=env)
        jlay = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
        expect(r.returncode == 0 and jlay and yaml.safe_load(
                   (jobs / "control" / "agent" / f"{jlay}.yaml").read_text()).get("project") == "layout:P",
               "session.py endorses a session asked for against the copy")
        r = sh(code / "tools" / "session.py", "other", "--project", "layout:P", env=env, ok=False)
        expect(r.returncode != 0 and "layout bind list" in (r.stderr + r.stdout),
               "an agent whose role has no layout bind list cannot be pointed at the copy")
        r = sh(code / "tools" / "session.py", "agent", "--project", "layout:nope", env=env, ok=False)
        expect(r.returncode != 0 and "layout_projects" in (r.stderr + r.stdout),
               "a copy this location does not list is refused")
        broker(dict(env, FAKE_SLURM_HOLD="1"))
        sy = (jobs / "state" / "agent" / f"{jlay}.slurm.sh").read_text()
        expect(re.search(r"--pwd\s+/project/shared_tester", sy) and "AGENT_WORKDIR=/project/shared_tester" in sy,
               "the rendered session starts in its own folder and tells the image's guard that is its working tree")
        expect("AGENT_COMMS=/agent_lib/comms" in sy,
               "and where its channels are, which in this tree are beside its code (D-367)")
        expect("rev-parse --show-toplevel" in sy
               and 'log -1 --format=%H -- $_p' in sy
               and "AGENT_COMMIT=$AGENT_COMMIT" in sy,
               "and the last commit that changed the code it runs, read where the "
               "repository is whole (D-368)")
        # Every type the general repository defines and a domain refines has its lib in
        # one repository and its tools in the other. Asking one repository with a
        # pathspec from the other is "is outside repository" and exit 128, which under
        # `set -e` killed the session three seconds in with both logs empty and took
        # every project manager, the communicator, Loki and Heimdall with it.
        expect(all(f"log -1 --format=%H -- {q}" not in sy
                   for q in (str(typel / "lib"), str(typel / "tools"))),
               "and no pathspec is passed to a repository that may not hold it, which "
               "is exit 128 and a session dead in three seconds with empty logs")
        expect("AGENT_COMMIT_STATE=$AGENT_COMMIT_STATE" in sy
               and "AGENT_COMMIT_STATE=dirty" in sy and "AGENT_COMMIT_STATE=clean" in sy,
               "with the state beside it, as the terminal launcher passes it and every "
               "agent's install_lib.py reads it")
        expect((str(projl / "shared_tester"), "/project/shared_tester", "rw") in binds_of(sy),
               "the endorsed session binds the copy's own folder for this agent")
        jlj = sh(client, "submit", "--command", "true", "--name", "inlayout", env=cenv).stdout.strip()
        broker()
        sj2 = (jobs / "state" / "agent" / f"{jlj}.slurm.sh").read_text()
        expect((str(projl / "shared_tester"), "/project/shared_tester", "rw") in binds_of(sj2),
               "a job the session asks for while it is live runs in the copy too, so a recompute wave lands there")
        (spool / jlay / "status.yaml").write_text(yaml.safe_dump({"state": "COMPLETED"}))

        # the copy's session ends; later jobs take the default context again
        (spool / js / "status.yaml").write_text(yaml.safe_dump({"state": "COMPLETED", "exit_code": 0}))

        # --- a session the user drives from a phone (D-249) -----------------------------
        # Remote Control is an interactive session, and Claude Code reads that from its
        # terminal. A batch job has none, so it fell back to print mode and refused to
        # start without a prompt: the first phone session died in 17 seconds with an
        # empty log (2026-10-16). The container runs under a pseudo-terminal, for this
        # kind of session only.
        expect("pty.spawn" not in ss,
               "an unattended session is not given a terminal it has no use for")
        r = sh(code / "tools" / "session.py", "agent", "--remote-control", "Phone", env=env)
        jr = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
        expect(r.returncode == 0 and yaml.safe_load(
                   (jobs / "control" / "agent" / f"{jr}.yaml").read_text()).get("remote_control") == "Phone",
               "session.py endorses the remote-control name it was given")
        expect("command" not in yaml.safe_load((spool / jr / "job.yaml").read_text()),
               "a remote-control request carries no prompt, because the broker passes none")
        # The empty-inbox note describes the unattended case. Printed for a
        # remote-controlled request it says the session will start and stop,
        # which it does not, and the user read that as a refusal to stay open
        # (2026-10-18). The agent's inbox is empty throughout this file.
        expect("stop" not in r.stderr and "no open inbox item" in r.stderr,
               "a remote-control request with an empty inbox is not told the session will stop")
        expect("waiting to be driven" in r.stderr,
               "it is told what the session will do instead")
        broker(dict(env, FAKE_SLURM_HOLD="1"))
        sr = (jobs / "state" / "agent" / f"{jr}.slurm.sh").read_text()
        expect("pty.spawn" in sr and "python3 -c" in sr and sr.index("python3 -c") < sr.index("apptainer run"),
               "the container runs under a pseudo-terminal, so the session starts interactive")
        expect("--remote-control Phone" in sr,
               "the session names itself to Remote Control")
        expect("--permission-mode dontAsk" not in sr and "\n    -p " not in sr,
               "it is given neither a prompt nor dontAsk: there is someone to ask")
        # Claude Code opens the Remote Control bridge only for a full-scope login:
        # a session authenticated by CLAUDE_CODE_OAUTH_TOKEN is refused the bridge
        # ("limited to inference-only") and runs where no phone can reach it, which
        # is how three phone sessions started and were never seen (2026-10-18).
        expect("CLAUDE_CODE_OAUTH_TOKEN" in ss and "CLAUDE_CODE_OAUTH_TOKEN" not in sr,
               "the long-lived token authenticates an unattended session; a remote-controlled one signs in from a login")
        # Where that login comes from: the Claude home the session starts in, and
        # nowhere else. One shared file bound over the place each session looks for its
        # credentials was the design of 2026-10-19 (D-290, D-293): bound read-write the
        # image guard refuses it and no session starts at all, and bound read-only it
        # cannot take the refreshed token, so nothing is bound now (D-312).
        expect("/claude_home/.claude/.credentials.json" not in sr,
               "a remote-controlled session is given no credentials file, bound either way")
        expect("/claude_home/.claude/.credentials.json" not in ss,
               "and an unattended job none either: it authenticates from the token")
        expect("printf '{}'" not in sr and '.credentials.json' not in sr.split("apptainer")[0],
               "and no empty placeholder is written into the home, which would be read as its login")
        (spool / jr / "status.yaml").write_text(yaml.safe_dump({"state": "COMPLETED", "exit_code": 0}))

        # --- the Slurm script is fixed at submission -------------------------------------
        henv = dict(env, FAKE_SLURM_HOLD="1")
        (db / "queue").write_text("")
        jh = sh(client, "submit", "--command", "touch original.txt", "--name", "held", env=cenv).stdout.strip()
        broker(henv)
        sid = yaml.safe_load((spool / jh / "status.yaml").read_text())["slurm_job_id"]
        (spool / jh / "job.yaml").write_text(yaml.safe_dump({"argv": ["touch", "changed.txt"], "kind": "default"}))
        (spool / jh / "slurm.sh").write_text("#!/bin/bash\ntouch hijacked.txt\n")
        (spool / jh / "job.yaml").unlink()
        subprocess.run(["bash", str(db / f"{sid}.script")], env=env, capture_output=True)
        expect((setup / "original.txt").exists() and not (setup / "changed.txt").exists() and not (setup / "hijacked.txt").exists(),
               "changing or deleting the request after submission does not change the job Slurm runs")

        # --- guarded execution once the image supports it --------------------------------
        (proj / "contract.lock.yaml").write_text(yaml.safe_dump({**lock, "image": {"name": "agent_r", "version": "v0.2.0"}}))
        jg = sh(client, "submit", "--command", "touch guarded.txt", "--name", "guarded", env=cenv).stdout.strip()
        broker()
        sg = (jobs / "state" / "agent" / f"{jg}.slurm.sh").read_text()
        expect("apptainer run" in sg and "--exec" in sg and (setup / "guarded.txt").exists() and Path(f"{alog}.guard").exists(),
               "a job on an image from guard_exec_since runs through the image's guard (apptainer run --exec)")
        (proj / "contract.lock.yaml").write_text(yaml.safe_dump(lock))

        # --- tuning is not authority -----------------------------------------------------
        (jobs / "tuning" / "settings" / "agent.yaml").write_text(yaml.safe_dump({"jobs": {"x": {"binds": ["/:/host:rw"]}}}))
        jt = sh(client, "submit", "--command", "true", "--name", "tuningtest", env=cenv).stdout.strip()
        r = broker()
        expect("is authority, not tuning" in r.stdout and not (spool / jt / "status.yaml").exists(),
               "a bind in a settings file stops submission, with the reason in the log")
        (jobs / "tuning" / "settings" / "agent.yaml").unlink()
        pol.write_text(yaml.safe_dump({**policy, "partition": "test\nrm -rf /"}))
        broker()
        s_t = yaml.safe_load((spool / jt / "status.yaml").read_text())
        expect(s_t["state"] == "FAILED" and "is not a partition" in s_t["reason"], "a tuning value that would add a line to the script is refused")
        pol.write_text(yaml.safe_dump(policy))

        # --- settings, failures, dependencies, cancel ------------------------------------
        (jobs / "tuning" / "settings" / "agent.yaml").write_text(yaml.safe_dump({"jobs": {"tuned.R": {"cpus": 2, "mem": "3G", "time": "00:05:00", "basis": "test"}}}))
        jt = sh(client, "submit", "--command", "true", "--name", "tuned.R", "--kind", "r_step", "--mem", "2G", env=cenv).stdout.strip()
        broker()
        st = yaml.safe_load((spool / jt / "status.yaml").read_text())
        expect(st["requested"] == {"cpus": 2, "mem": "3G", "time": "00:05:00"} and st["resource_source"] == {"cpus": "settings", "mem": "settings", "time": "settings"},
               "tuning/settings/agent.yaml sets a named job's resources over the request and the kind")
        # The Hess WES alignment was submitted as `21_align_wes`, matched no entry
        # keyed on `21_align_wes.R`, took the kind's 6G and was killed at 6.3 GB with
        # its three dependents cancelled (that project's outbox, 2026-10-20).
        jn = sh(client, "submit", "--command", "Rscript scripts/tuned.R", "--name",
                "tuned", "--kind", "r_step", env=cenv).stdout.strip()
        broker()
        sn = yaml.safe_load((spool / jn / "status.yaml").read_text())
        expect(sn["requested"]["mem"] == "3G" and sn.get("resource_entry") == "tuned.R",
               "a job named without its extension takes the entry of the script its command names")
        jm = sh(client, "submit", "--command", "Rscript scripts/other.R", "--name",
                "other", "--kind", "r_step", env=cenv).stdout.strip()
        broker()
        sm = yaml.safe_load((spool / jm / "status.yaml").read_text())
        expect(sm["resource_source"]["mem"] == "kind" and "resource_entry" not in sm,
               "a job no entry names keeps the kind's default and says so")
        j2 = sh(client, "submit", "--command", "false", "--name", "bad", env=cenv).stdout.strip()
        j3 = sh(client, "submit", "--command", "true", "--name", "after_bad", "--after", j2, env=cenv).stdout.strip()
        broker(); broker(); broker()
        s2 = yaml.safe_load((spool / j2 / "status.yaml").read_text()); s3 = yaml.safe_load((spool / j3 / "status.yaml").read_text())
        expect(s2["state"] == "FAILED" and s2["exit_code"] == 1, "a failing command is FAILED with its exit code")
        expect(s3["state"] == "CANCELLED" and j2 in s3.get("reason", ""), "a job after a failed one is CANCELLED with the reason")
        j4 = sh(client, "submit", "--command", "touch a.txt", "--name", "a", env=cenv).stdout.strip()
        j5 = sh(client, "submit", "--command", "cp a.txt b.txt", "--name", "b", "--after", j4, env=cenv).stdout.strip()
        for _ in range(3):
            broker()
        expect(yaml.safe_load((spool / j5 / "status.yaml").read_text())["state"] == "COMPLETED" and (setup / "b.txt").exists(),
               "a dependant runs after its dependency completes")
        j6 = sh(client, "submit", "--command", "true", "--name", "tocancel", env=cenv).stdout.strip()
        broker(henv)
        sh(client, "cancel", j6, env=cenv)
        broker(henv)
        s6 = yaml.safe_load((spool / j6 / "status.yaml").read_text())
        expect(s6["state"] == "CANCELLED" and (db / f"{s6['slurm_job_id']}.state").read_text().strip() == "CANCELLED", "cancel file leads to scancel and CANCELLED")

        # --- a finished job's record does not wait for the next queue summary -----------
        # The summary a pass reads can be up to queue_seconds old, so a job that ended
        # inside that window kept its PENDING record, which an agent polling the record
        # reads as a stall of up to a whole pass.
        j7 = sh(client, "submit", "--command", "true", "--name", "ended", env=cenv).stdout.strip()
        broker(henv)
        s7q = yaml.safe_load((spool / j7 / "status.yaml").read_text())
        sid7 = str(s7q["slurm_job_id"])
        (db / "queue").write_text(f"{sid7}|ended|PENDING||0:00|1|2G|1:00:00|\n")
        broker(henv)
        (db / f"{sid7}.exit").write_text("0")
        (spool / j7 / "end.yaml").write_text(yaml.safe_dump(
            {"ended_at": "2026-09-18T12:00:03+0000", "exit_code": 0}))
        broker(henv)
        s7q = yaml.safe_load((spool / j7 / "status.yaml").read_text())
        expect(s7q["state"] == "COMPLETED" and s7q["exit_code"] == 0,
               "a job that wrote its own end record is read from sacct in the same pass, "
               "though the queue summary still calls it PENDING")
        (db / f"{sid7}.state").write_text("RUNNING")
        j8 = sh(client, "submit", "--command", "true", "--name", "running", env=cenv).stdout.strip()
        broker(henv)
        s8q = yaml.safe_load((spool / j8 / "status.yaml").read_text())
        sid8 = str(s8q["slurm_job_id"])
        (db / "queue").write_text(f"{sid8}|running|PENDING||0:00|1|2G|1:00:00|\n")
        broker(henv)
        (spool / j8 / "end.yaml").write_text(yaml.safe_dump(
            {"ended_at": "2026-09-18T12:00:03+0000", "exit_code": 0}))
        broker(henv)
        s8q = yaml.safe_load((spool / j8 / "status.yaml").read_text())
        expect(s8q["state"] != "COMPLETED",
               "while an end record Slurm does not confirm leaves the job where it was, "
               "so the spool an agent can write cannot end its own job (D-103)")
        (db / "queue").write_text("")

        # A request may carry a prompt of its own instead of the default one that reads
        # the inbox, which is how a check of an agent's setup is asked for. The note
        # about an empty inbox belongs to the default prompt alone (2026-10-29).
        r = sh(code / "tools" / "session.py", "other", "--prompt", "say what you see", env=env)
        expect(r.returncode == 0 and "no open inbox item" not in r.stderr,
               "a request that carries its own prompt gets no note about the empty inbox: the "
               "prompt is what the session does, and the note would say it has nothing to do")
        broker(); broker()

        # --- an unattended session of an agent with no copies ---------------------------
        (db / "queue").write_text("77|other|RUNNING|node1|00:05:00|4|16G|8:00:00|2026-09-18T11:55:00\n")
        r = sh(code / "tools" / "session.py", "other", env=env)
        jo = r.stdout.strip().splitlines()[-1]
        expect(r.returncode == 0 and "no open inbox item" in r.stderr, "session.py writes a request and notes the empty inbox")
        r = sh(code / "tools" / "session.py", "other", env=env, ok=False)
        expect(r.returncode != 0 and "already" in r.stderr, "a second session request is refused while one is queued")
        broker()
        so = yaml.safe_load((ospool / jo / "status.yaml").read_text())
        expect(so["state"] == "WAITING" and "Slurm job 77 named other is RUNNING" in so["reason"], "the session waits while the queue holds a job named after the agent")
        q = yaml.safe_load((jobs / "queue.yaml").read_text())
        expect(q["jobs"][0]["id"] == "77" and q["jobs"][0]["cpus"] == "4" and q["jobs"][0]["started_at"].endswith("+0000"), "queue.yaml holds the queue snapshot")
        (db / "queue").write_text("")
        sess = tmp / "other_setup" / "claude_home" / ".claude" / "sessions" / "123.json"; sess.write_text("{}")
        broker()
        so = yaml.safe_load((ospool / jo / "status.yaml").read_text())
        expect(so["state"] == "WAITING" and "123.json written" in so["reason"], "the session waits while the agent's session file is fresh")
        os.utime(sess, (time.time() - 3600, time.time() - 3600))
        broker(); broker()
        so = yaml.safe_load((ospool / jo / "status.yaml").read_text())
        args = (tmp / "other_setup" / "session_args.txt").read_text()
        expect(so["state"] == "COMPLETED" and "unattended session" in args and "opus[1m]" in args,
               "with a stale session file the session runs, with the prompt and the model")
        expect(str(tmp / "res" / "images" / "versions" / "v0.1.0" / "agent_base.sif") in (jobs / "state" / "other" / f"{jo}.slurm.sh").read_text(),
               "an agent whose image comes from site.yaml runs that version")
        from broker import session_model as resolve_model
        expect(resolve_model({"session_model": "opus[1m]"}, {"session_model": "sonnet"}) == "sonnet", "settings/<agent>.yaml overrides the policy's model for one agent")
        expect(resolve_model({}, {}) is None, "with no model named anywhere the session is left to the account default")

        # a session that follows its own batch jobs is submitted with afterany (D-76)
        chain = sh(client, "submit", "--kind", "rerun", "--name", "chain_step", "--command", "false", env=cenv).stdout.strip()
        broker(); broker()
        r = sh(code / "tools" / "session.py", "agent", "--after", chain, env=env)
        follow = r.stdout.strip().splitlines()[-1]
        expect(r.returncode == 0 and yaml.safe_load((spool / follow / "job.yaml").read_text())["after"] == [chain],
               "a session with --after is accepted and records the jobs it waits for")
        r = sh(code / "tools" / "session.py", "agent", "--after", "no_such_job", env=env, ok=False)
        expect(r.returncode != 0 and "no such job" in r.stderr, "--after refuses a job that is not in the spool")

        # a session that follows another agent's work: <agent>/<request id> (D-223). This
        # is how a review follows the audits of a round; without it somebody watches for
        # the round to end and starts the next agent by hand.
        r = sh(code / "tools" / "session.py", "other", "--after", "agent/no_such_job", env=env, ok=False)
        expect(r.returncode != 0 and "no such job" in r.stderr, "--after refuses a request the other agent's spool does not hold")
        r = sh(code / "tools" / "session.py", "other", "--after", "../../etc", env=env, ok=False)
        expect(r.returncode != 0 and "not a request id" in r.stderr, "--after refuses a name that would leave the spool folder")
        r = sh(code / "tools" / "session.py", "other", "--after", f"agent/{chain}", env=env)
        xo = r.stdout.strip().splitlines()[-1]
        expect(r.returncode == 0 and yaml.safe_load((ospool / xo / "job.yaml").read_text())["after"] == [f"agent/{chain}"],
               "a session may wait for a request in another agent's spool")
        broker(); broker()
        expect(yaml.safe_load((ospool / xo / "status.yaml").read_text())["state"] == "COMPLETED",
               "a dependency in another spool that has already ended releases the session, failed though it was")

        # the same dependency while that other request is still running: Slurm's own
        # dependency carries its job id, so the sequencing is the queue's, not a watcher's
        longstep = spool / "20260918_120000_longstep"
        longstep.mkdir()
        (longstep / "job.yaml").write_text(yaml.safe_dump({"kind": "rerun", "name": "longstep", "argv": ["true"]}))
        (longstep / "status.yaml").write_text(yaml.safe_dump({"state": "RUNNING", "slurm_job_id": "4242"}))
        (db / "queue").write_text("4242|agent|RUNNING|node1|00:05:00|4|16G|8:00:00|2026-09-18T11:55:00\n")
        r = sh(code / "tools" / "session.py", "other", "--after", f"agent/{longstep.name}", env=env)
        wo = r.stdout.strip().splitlines()[-1]
        broker()
        expect("--dependency=afterany:4242" in (jobs / "state" / "other" / f"{wo}.slurm.sh").read_text(),
               "a dependency in another spool is submitted as that job's Slurm dependency")
        (db / "queue").write_text("")

        # a dependency that is not in Slurm yet: the wait is written down, because a
        # request waiting on another agent waits for hours and silence looks like a
        # request nothing has picked up
        # wo stays PENDING behind a job the fake queue never finishes; one session request
        # of an agent is open at a time, so it is closed before the next case.
        (ospool / wo / "status.yaml").write_text(yaml.safe_dump({"state": "COMPLETED", "slurm_job_id": "4243"}))
        notyet = spool / "20260918_130000_notyet"
        notyet.mkdir()
        (notyet / "job.yaml").write_text(yaml.safe_dump(
            {"kind": "rerun", "name": "notyet", "argv": ["true"], "after": ["20260918_130000_never"]}))
        r = sh(code / "tools" / "session.py", "other", "--after", f"agent/{notyet.name}", env=env)
        po = r.stdout.strip().splitlines()[-1]
        broker()
        sp = yaml.safe_load((ospool / po / "status.yaml").read_text())
        expect(sp["state"] == "WAITING" and f"agent/{notyet.name}" in sp["reason"],
               "a request waiting on another agent's request says so, naming it")
        (ospool / po / "status.yaml").write_text(yaml.safe_dump({"state": "COMPLETED"}))

        r = sh(client, "list", env=cenv)
        expect(r.stdout.count("\n") >= 8 and "broker heartbeat" in r.stdout, "list shows every job and the heartbeat age")
        r = sh(code / "tools" / "report.py", pol, env=env)
        expect("agent / r_step:" in r.stdout and "cut by the caps" in r.stdout, "report reads tuning/policy.yaml and groups by agent and kind")

        # --- a release moves versions/current and the running loop steps aside -----------
        (jobs / "versions" / "vnext").mkdir()
        os.remove(jobs / "versions" / "current"); os.symlink("vnext", jobs / "versions" / "current")
        r = subprocess.run([sys.executable, str(code / "broker.py"), str(jobs)], capture_output=True, text=True, env=env, timeout=60)
        expect(r.returncode == 75 and "versions/current is now vnext" in r.stdout,
               "when versions/current moves, the broker exits 75 so its successor starts on the new version")

        # the Git mirror: fetched without force, so a rewritten history is refused and a deleted branch stays
        mroot = tmp / "mirrors"; src = tmp / "src_repo"; src.mkdir()
        g = lambda *a, cwd=src: subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)
        g("init", "-q", "-b", "main"); g("config", "user.email", "t@t"); g("config", "user.name", "t")
        (src / "a.txt").write_text("1\n"); g("add", "."); g("commit", "-qm", "one"); g("branch", "topic")
        os.remove(jobs / "versions" / "current"); os.symlink("vtest", jobs / "versions" / "current")
        (jobs / "mirror.yaml").write_text(yaml.safe_dump({"dir": str(mroot), "every_seconds": 0, "git_command": ["git"], "repos": [str(src), str(tmp / "not_a_repo")]}))
        broker()
        mirror = mroot / (str(src).strip("/").replace("/", "__") + ".git")
        expect((mirror / "HEAD").exists() and "topic" in g("branch", cwd=mirror).stdout, "the mirror holds every branch after one pass")
        g("branch", "-D", "topic"); (src / "a.txt").write_text("2\n"); g("commit", "-qam", "two")
        broker()
        expect("topic" in g("branch", cwd=mirror).stdout and g("log", "--oneline", "main", cwd=mirror).stdout.startswith(g("rev-parse", "--short", "HEAD").stdout.strip()),
               "a deleted branch stays in the mirror and a new commit arrives")
        g("commit", "-q", "--amend", "-m", "two rewritten")
        r = broker()
        expect("rejected" in r.stdout and "two rewritten" not in g("log", "--oneline", "main", cwd=mirror).stdout, "a rewritten history is refused and logged, never mirrored over")

    # Interactive allocations are read from sacct, not from the difference between two
    # queue snapshots (D-96), so one shorter than the snapshot interval is still recorded;
    # a spooled job, the broker chain, a still-running job and a repeat call are not.
    sys.path.insert(0, str(HERE))
    import types
    import broker
    real_run = broker.run
    SACCT = ("111|r_step|COMPLETED|0:10|||2026-09-18T07:00:00|2026-09-18T07:00:10|2|8G|c0301|00:15:00\n"
             "222|bash|COMPLETED|5:17:53|||2026-09-18T07:55:12|2026-09-18T13:13:05|2|16G|c0303|8:00:00\n"
             "222.extern|extern|COMPLETED|5:17:53|1024K|00:00:00|2026-09-18T07:55:12|2026-09-18T13:13:05|2|16G|c0303|\n"
             "222.0|bash|COMPLETED|5:17:50|3145728K|01:22:03|2026-09-18T07:55:12|2026-09-18T13:13:05|2|16G|c0303|\n"
             "333|broker|COMPLETED|1:00:00|||2026-09-18T07:00:00|2026-09-18T08:00:00|1|2G|c0309|1-00:00:00\n"
             "444|bash|RUNNING|0:30|||2026-09-18T13:20:00|Unknown|2|16G|c0305|8:00:00\n"
             "555|bash|COMPLETED|0:12|||2026-09-18T13:30:00|2026-09-18T13:30:12|1|4G|c0306|8:00:00\n")
    def fake_run(cmd):
        r = types.SimpleNamespace(returncode=0, stdout="")
        if cmd[0] == "sacct" and "-u" in cmd:
            r.stdout = SACCT
        return r
    broker.run = fake_run
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "spool" / "x" / "j1").mkdir(parents=True)
        (root / "spool" / "x" / "j1" / "status.yaml").write_text("slurm_job_id: '111'\nstate: COMPLETED\n")
        broker._ALLOC["at"] = 0.0
        broker.record_allocations(root)
        rows = (yaml.safe_load((root / "allocations.yaml").read_text()) or {}).get("allocations", [])
        ids = [r["id"] for r in rows]
        expect(ids == ["222", "555"], "only interactive allocations are recorded: not the spooled job, the broker, or one still running")
        a222 = next(r for r in rows if r["id"] == "222")
        expect(a222["max_rss"] == "3145728K" and a222["cpu_time"] == "01:22:03", "max RSS and CPU time come from the pty step")
        expect(a222["cpus"] == "2" and a222["mem"] == "16G" and a222["elapsed"] == "5:17:53", "the allocation's request and length are kept")
        expect(a222["time_limit"] == "8:00:00", "the time limit comes from sacct, not from a queue snapshot")
        a555 = next(r for r in rows if r["id"] == "555")
        expect(a555["elapsed"] == "0:12", "an allocation shorter than the snapshot interval is still recorded")
        broker._ALLOC["at"] = 0.0
        broker.record_allocations(root)
        rows2 = (yaml.safe_load((root / "allocations.yaml").read_text()) or {}).get("allocations", [])
        expect(len(rows2) == len(rows), "a second call records nothing twice")
    broker.run = real_run
    expect(broker.rss_kb("1.5G") == 1572864 and broker.rss_kb("") is None, "rss_kb reads sacct units")

    # Which model ran a session is read from the lines the session wrote, not from every
    # line of a file it touched, and a safety-filter fallback is recorded and noted under
    # the final message once (D-110).
    import json as _json
    with tempfile.TemporaryDirectory() as td:
        proj = Path(td) / "projects" / "-workspace"
        (proj / "s1" / "subagents").mkdir(parents=True)
        def line(ts, **kw):
            return _json.dumps(dict(timestamp=ts, version="2.1.283", **kw)) + "\n"
        (proj / "s1.jsonl").write_text(
            line("2026-09-20T10:00:00.000Z", message={"model": "claude-opus-5"})
            + line("2026-09-26T02:05:21.181Z", message={"model": "claude-opus-5-5"})
            + line("2026-09-26T02:09:52.692Z", type="system", subtype="model_refusal_fallback", content="flagged")
            + line("2026-09-26T02:10:03.857Z", message={"model": "claude-opus-4-8"})
            + line("2026-09-26T02:11:00.000Z", message={"model": "claude-opus-4-8"}))
        (proj / "s1" / "subagents" / "a.jsonl").write_text(line("2026-09-26T02:06:00.000Z", message={"model": "claude-opus-5-5"}))
        lo = broker.calendar.timegm(time.strptime("2026-09-26T02:05:03", "%Y-%m-%dT%H:%M:%S")) - 120
        models, versions, fb = broker.read_transcripts(Path(td) / "projects", lo)
        expect(models == {"claude-opus-5-5": 2, "claude-opus-4-8": 2}, f"an older session's line in the same file is not counted; subagents are: {models}")
        expect(versions == {"2.1.283"}, "the CLI version is read")
        expect(len(fb) == 1 and fb[0]["to"] == "claude-opus-4-8" and fb[0]["at"] == "2026-09-26T02:09:52+0000",
               f"the fallback is recorded with the model that took over: {fb}")
        out = Path(td) / "stdout.log"
        out.write_text("Context ====\nreport\n")
        broker.note_fallbacks(out, fb)
        broker.note_fallbacks(out, fb)
        text = out.read_text()
        expect(text.count(broker.FALLBACK_NOTE) == 1 and "claude-opus-4-8" in text and text.startswith("Context ===="),
               "the note is appended under the agent's message, once")
        expect(broker.read_transcripts(Path(td) / "projects", lo + 10**7) == ({}, set(), []), "nothing after the window is read")

    # jobs.py wave: every subject of a pass in one call, the first alone and the
    # rest --after it. It exists because the canary pattern was a rule each agent
    # carried out by hand, one submit per turn, so 277 of 383 submission groups
    # came out as singletons (D-85). One process is one wave by construction.
    with tempfile.TemporaryDirectory() as td:
        spool = Path(td) / "spool" / "agent"
        spool.mkdir(parents=True)
        env = dict(os.environ, JOBS_SPOOL=str(spool))
        r = sh(HERE / "jobs.py", "wave", "A02", "A06", "F06", "--kind", "audit_subject",
               "--template", "Rscript /project/workspace/audit/transforms/{}/verification/recompute.R",
               env=env)
        ids = r.stdout.split()
        expect(r.returncode == 0 and len(ids) == 3, "wave submits one job per name and prints the ids")
        jobs = [yaml.safe_load((spool / i / "job.yaml").read_text()) for i in ids]
        expect("after" not in jobs[0] and all(j["after"] == [ids[0]] for j in jobs[1:]),
               "the first job is the canary and every other waits on it")
        expect([j["name"] for j in jobs] == ["A02", "A06", "F06"]
               and all(j["kind"] == "audit_subject" for j in jobs)
               and "transforms/F06/" in jobs[2]["argv"][-1],
               "each name becomes its job's name and fills the template's placeholder")
        expect(len({j["submitted_at"] for j in jobs}) == 1 or
               len({j["submitted_at"][:18] for j in jobs}) == 1,
               "all of a wave is submitted in one moment, so it groups as one wave")
        r = sh(HERE / "jobs.py", "wave", "A08", "--template", "echo {name}", env=env)
        expect(r.returncode == 0, "{name} works as the placeholder too")
        r = sh(HERE / "jobs.py", "wave", "A08", "--template", "echo nothing-to-fill", env=env)
        expect(r.returncode != 0 and "placeholder" in r.stderr,
               "a template with no placeholder is refused rather than submitting N identical jobs")

    # follow_unfinished: a session that ends with its own jobs still running gets a
    # follow-up with `after` them, queued by the broker rather than asked of the agent.
    # Four unattended sessions ended on a background wait on 2026-09-25, two of them from
    # an agent whose rule file states the reason verbatim, so the rule is enforced here.
    with tempfile.TemporaryDirectory() as td:
        spool = Path(td) / "spool" / "agent"
        spool.mkdir(parents=True)
        broker.REG["jobs"] = Path(td)
        (Path(td) / "state" / "agent").mkdir(parents=True)
        (Path(td) / "state" / "agent" / "20260925_030000_session.yaml").write_text(yaml.safe_dump(
            {"kind": "agent_session", "context": {"project": "loki:copy", "claude_home": "trust:r", "rerun": "default"}, "endorsed": True}))

        def put(name, job, status=None):
            d = spool / name
            d.mkdir()
            (d / "job.yaml").write_text(yaml.safe_dump(job))
            if status is not None:
                (d / "status.yaml").write_text(yaml.safe_dump(status))
            return d

        sess = put("20260925_030000_session",
                   {"kind": "agent_session", "submitted_at": "2026-09-25T03:00:00+0000"},
                   {"state": "COMPLETED", "started_at": "2026-09-25T03:00:10+0000"})
        put("20260925_020000_old", {"kind": "audit_subject", "submitted_at": "2026-09-25T02:00:00+0000"},
            {"state": "RUNNING"})                      # older than the session: not its work
        put("20260925_031000_A25", {"kind": "audit_subject", "submitted_at": "2026-09-25T03:10:00+0000"},
            {"state": "RUNNING"})
        put("20260925_031000_F25", {"kind": "audit_subject", "submitted_at": "2026-09-25T03:10:00+0000"},
            {"state": "PENDING"})
        put("20260925_031000_done", {"kind": "audit_subject", "submitted_at": "2026-09-25T03:10:00+0000"},
            {"state": "COMPLETED"})
        broker.follow_unfinished(spool, sess, yaml.safe_load((sess / "status.yaml").read_text()))
        made = [d for d in spool.iterdir() if d.name.endswith("_session_after")]
        expect(len(made) == 1, "a session ending with its own jobs still running gets one follow-up")
        if made:
            f = yaml.safe_load((made[0] / "job.yaml").read_text())
            expect(f.get("after") == ["20260925_031000_A25", "20260925_031000_F25"],
                   "the follow-up waits on exactly the unfinished jobs that session submitted")
            expect("20260925_020000_old" not in (f.get("after") or []),
                   "a job older than the session is not treated as that session's work")
            ctx = yaml.safe_load((Path(td) / "state" / "agent" / f"{made[0].name}.yaml").read_text())
            expect(ctx["context"]["project"] == "loki:copy" and ctx["endorsed"] and "project" not in f,
                   "the follow-up keeps the ending session's context in the broker's own record, so a Loki copy is followed")
            expect(f.get("kind") == "agent_session" and "D-76" in f.get("command", ""),
                   "the follow-up is a session and its prompt says why it exists")
        broker.follow_unfinished(spool, sess, yaml.safe_load((sess / "status.yaml").read_text()))
        expect(len([d for d in spool.iterdir() if d.name.endswith("_session_after")]) == 1,
               "a second pass adds no second follow-up while one is open")
        for d in spool.iterdir():
            if d.name.endswith("_session_after"):
                (d / "status.yaml").write_text(yaml.safe_dump({"state": "COMPLETED"}))
        for n in ("20260925_031000_A25", "20260925_031000_F25"):
            (spool / n / "status.yaml").write_text(yaml.safe_dump({"state": "COMPLETED"}))
        before = len(list(spool.iterdir()))
        broker.follow_unfinished(spool, sess, yaml.safe_load((sess / "status.yaml").read_text()))
        expect(len(list(spool.iterdir())) == before,
               "a session whose own jobs have all ended gets no follow-up")

    # --- the alert a request asked for, as that job ends ------------------------------
    # The user, 2026-10-29: an option for any agent to notify them, when they ask it to,
    # once the work is done. An agent may not wait in a loop for a job, and nothing told
    # anyone when a single session ended.
    with tempfile.TemporaryDirectory() as td:
        spool = Path(td) / "presenter"
        spool.mkdir()
        sent = []
        keep = broker.notify
        broker.notify = lambda policy, title, body: sent.append((title, body))
        try:
            for asked in (True, False):
                d = spool / ("20261029_000001_session" if asked else "20261029_000002_session")
                d.mkdir()
                job = {"job_id": d.name, "name": "session", "kind": "agent_session"}
                if asked:
                    job["notify"] = True
                (d / "job.yaml").write_text(yaml.safe_dump(job))
                (d / "stdout.log").write_text("the deck is rebuilt, 21 slides\nmore\n")
                broker.tell_when_done({"notify_webhook": "https://example/topic"}, spool, d, job,
                                      {"state": "COMPLETED", "exit_code": 0, "elapsed": "00:11:14"})
            expect(len(sent) == 1, f"one alert, for the request that asked for it, not {len(sent)}")
            expect(sent and "presenter" in sent[0][0], "the alert names the agent")
            expect(sent and "the deck is rebuilt, 21 slides" in sent[0][1],
                   "and carries the first line of the report")
            expect(sent and "00:11:14" in sent[0][1], "and how long it took")
            broker.tell_when_done(None, spool, spool / "20261029_000001_session",
                                  {"notify": True}, {"state": "COMPLETED"})
            expect(len(sent) == 1, "a location with no alert address sends nothing and fails nothing")
        finally:
            broker.notify = keep

    print(f"\n{failed} expectation(s) failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
