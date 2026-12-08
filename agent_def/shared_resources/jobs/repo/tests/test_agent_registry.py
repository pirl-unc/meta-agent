#!/usr/bin/env python3
"""Checks for the agents a project in the one-folder-per-agent layout declares in its
agent_registry.yaml: they join the job system only when the file says job_system: true,
each under the project's short name and its own (`p-worker`), and every folder each one
gets is a row of that file and nothing else.

    python3 tests/test_agent_registry.py
"""
import os
import shlex
import shutil
import sys
import tempfile
from pathlib import Path
from pathlib import Path as pathlib_Path

import yaml

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tests"))
import test_jobs  # noqa: E402  (its fixture: a job system as it sits on the host)

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def refused(fn, needle):
    try:
        fn()
    except Exception as e:  # registry.RegistryError
        return needle in str(e)
    return False


REGISTRY = {
    "project": "P",
    "domain": "analysis",
    "job_system": True,
    "agents": [
        {"name": "worker", "type": "worker", "short": "worker", "image": "agent_r",
         "kinds": ["default", "agent_session"], "threads": True, "workdir": "/project/worker",
         "binds": [
             {"at": "/project", "from": "{project}", "mode": "ro"},
             {"at": "/project/worker", "from": "{project}/worker", "mode": "rw"},
             {"at": "/agent_lib/lib", "from": "{domain}/worker/lib", "mode": "ro"},
             {"at": "/contract", "from": "{contract}", "mode": "ro"},
             {"at": "/project/contract.lock.yaml", "from": "{lock_copy}", "mode": "ro"},
             {"at": "/claude_home", "from": "{homes}/worker_P", "mode": "rw"},
             {"at": "{data}", "from": "{data}", "mode": "ro"},
             {"at": "/jobs/spool/p-worker", "from": "{spool}/p-worker", "mode": "rw", "jobs": True}]},
        {"name": "checker", "type": "checker", "short": "check", "image": "agent_base",
         "workdir": "/project/checker",
         "binds": [
             {"at": "/project", "from": "{project}", "mode": "ro"},
             {"at": "/project/worker/output", "from": "{empty}", "mode": "ro"},
             {"at": "/project/checker", "from": "{project}/checker", "mode": "rw"},
             {"at": "/claude_home", "from": "{homes}/checker", "mode": "rw"},
             {"at": "/rerun", "from": "{root}/system/scratch/reruns/P", "mode": "rw"}]},
    ]}


def build(tmp, registry=REGISTRY, site_edit=None):
    jobs, code, proj = test_jobs.layout(tmp)
    site = yaml.safe_load((code / "site.yaml").read_text())
    root = tmp / "agent_work"
    site["paths"]["layout_root"] = str(root)
    site["paths"]["layout_homes"] = str(root / "system" / "homes")
    site["project_aliases"] = {"p": "P"}
    if site_edit:
        site_edit(site)
    (code / "site.yaml").write_text(yaml.safe_dump(site, sort_keys=False))
    projl = Path(site["layout_projects"]["P"]["path"])
    (projl / "agent_registry.yaml").write_text(yaml.safe_dump(registry, sort_keys=False))
    sys.path.insert(0, str(code))
    import registry as reg_mod
    return reg_mod, reg_mod.Registry(code, jobs), jobs, projl, root, tmp / "res"


def main():
    with tempfile.TemporaryDirectory() as td:
        reg_mod, reg, jobs, projl, root, res = build(Path(td))
        expect("p-worker" in reg.agents and "p-check" in reg.agents,
               "a registry with job_system: true adds its agents under the project's short name and theirs")
        expect("agent" in reg.agents and "other" in reg.agents, "and site.yaml's agents are still there")
        expect(reg.short("p-worker") == "p-worker", "the Slurm job takes that name as it is")
        expect(reg.kinds("p-worker") == ["default", "agent_session"] and reg.kinds("p-check") == ["agent_session"],
               "the kinds an agent may submit are its registry's, agent_session where it names none")
        expect(reg.setup("p-worker") == f"{projl}/worker",
               "its setup is its folder in the project, where the session tool finds its inbox")
        expect(reg.project_path("p-worker") == str(projl), "it runs against its own project")
        expect(reg.home_path("p-worker") == f"{root}/system/homes/worker_P",
               "its Claude home is the registry's row")
        expect(reg.rerun_path("p-check") == f"{root}/system/scratch/reruns/P",
               "an agent with a /rerun row has that clone")

        plan = reg.plan("p-worker", session=True)
        want = [(str(projl), "/project", "ro"), (f"{projl}/worker", "/project/worker", "rw"),
                (f"{root}/analysis_agent_def/worker/lib", "/agent_lib/lib", "ro"),
                (f"{res}/contracts/versions/v0.1.1", "/contract", "ro"),
                ("${LOCK}", "/project/contract.lock.yaml", "ro"),
                (f"{root}/system/homes/worker_P", "/claude_home", "rw"),
                (str(Path(td) / "data"), str(Path(td) / "data"), "ro"),
                (f"{jobs.resolve()}/spool/p-worker", "/jobs/spool/p-worker", "rw")]
        expect(plan.binds == want, "a session's binds are the registry's rows, filled, in order, and no others")
        expect(plan.image == f"{res}/images/versions/v0.2.0/agent_r.sif",
               "its image is the registry's, at the version the project's lock pins")
        expect(plan.workdir == "/project/worker" and plan.threads, "it works where the registry says, with threads")
        expect(plan.lock_source == f"{projl}/contract.lock.yaml", "the lock it copies is its project's")
        expect((f"{projl}/worker", "sentinel") in plan.prepare
               and not any(p == f"{root}/system/homes/worker_P" for p, _ in plan.prepare),
               "a read-write folder gets the guard's sentinel, and the Claude home does not")
        job = reg.plan("p-worker", session=False)
        expect(("${JOB_HOME}", "/claude_home", "rw") in job.binds
               and not any(s == f"{root}/system/homes/worker_P" for s, _, _ in job.binds),
               "a job that is not a session gets the job's own home, not the agent's")
        sys.path.insert(0, str(Path(reg_mod.__file__).parent))
        import broker
        chk = reg.plan("p-check", session=True)
        expect(chk.empty and ("${EMPTY}", "/project/worker/output", "ro") in chk.binds,
               "an {empty} row hides what the agent must not see")
        expect(chk.image.endswith("/agent_base.sif") and chk.rerun == f"{root}/system/scratch/reruns/P",
               "an agent's own image file, and its clone, from its rows")
        expect(not any(p == f"{root}/system/scratch/reruns/P" for p, _ in chk.prepare),
               "the clone's folder is left to the clone step, not made with a sentinel in it first")
        script = broker.render_container(chk, {"kind": "agent_session"}, Path(td) / "jobdir2", True)
        script = "\n".join(script) if isinstance(script, list) else str(script)
        clone_at = script.find("git clone")
        sentinel_at = script.find(f"touch {root}/system/scratch/reruns/P/.allow_agent_work")
        expect(clone_at != -1 and (sentinel_at == -1 or sentinel_at > clone_at),
               "and the broker's script clones before it writes anything into that folder")

        expect(refused(lambda: reg.plan("p-worker", True, project_key="project:Q"), "its own project"),
               "another project is refused")
        expect(refused(lambda: reg.home_path("p-worker", "trust:run1"), "own home"),
               "another Claude home is refused")

        sys.path.insert(0, str(Path(reg_mod.__file__).parent))
        import broker
        script = broker.render_container(plan, {"kind": "agent_session"}, Path(td) / "jobdir", True)
        script = "\n".join(script) if isinstance(script, list) else str(script)
        words = shlex.split(script.replace("\\\n", " "))
        rendered = [tuple(words[i + 1].rsplit(":", 2)) for i, w in enumerate(words) if w == "--bind"]
        expect(all(b in rendered for b in want if b[0] != "${LOCK}"),
               "the broker's script binds every row it was planned with")
        expect(f"AGENT_WORKDIR=/project/worker" in script, "and tells the guard where the agent works")

    # A file bound read-write is named to the guard, and no folder or sentinel is
    # forced over it: the guard before this refused every start the moment a
    # registry bound one, which the project handoff.md's bind did first.
    with tempfile.TemporaryDirectory() as td:
        reg_mod, reg, jobs, projl, root, res = build(Path(td))
        sys.path.insert(0, str(Path(reg_mod.__file__).parent))
        import broker
        handoff = Path(td) / "handoff.md"
        handoff.write_text("x")
        plan = reg.plan("p-worker", session=True)
        plan.binds = plan.binds + [(str(handoff), "/project/handoff.md", "rw")]
        plan.prepare = plan.prepare + [(str(handoff), "sentinel")]
        script = broker.render_container(plan, {"kind": "agent_session"}, Path(td) / "jobdir3", True)
        script = "\n".join(script) if isinstance(script, list) else str(script)
        expect("AGENT_WRITABLE_FILES=/project/handoff.md" in script,
               "a file bound read-write is named to the guard")
        expect(f"[ -f {handoff} ] ||" in script,
               "and the prepare step leaves an existing file alone")

    # The host commits what each agent wrote in its own folder, and nothing of another's.
    with tempfile.TemporaryDirectory() as td:
        reg_mod, reg, jobs, projl, root, res = build(Path(td))
        sys.path.insert(0, str(Path(reg_mod.__file__).parent / "tools"))
        import commit_audits
        rows = [r for r in commit_audits.audit_binds(reg) if r[0].startswith("p-")]
        expect(sorted((a, s) for a, _, s in rows) == [("p-check", "/checker"), ("p-worker", "/worker")],
               "the committer finds each registry agent's own folder")
        (projl / "worker").mkdir(exist_ok=True)
        (projl / "worker" / "result.txt").write_text("done\n")
        (projl / "checker").mkdir(exist_ok=True)
        (projl / "checker" / "verdict.txt").write_text("pass\n")
        logs = []
        n = commit_audits.commit_quiet(reg, skip={"agent", "other"}, log=logs.append)
        import subprocess
        last = subprocess.run(["git", "-C", str(projl), "log", "--format=%s", "-2"], capture_output=True, text=True).stdout
        files = subprocess.run(["git", "-C", str(projl), "show", "--name-only", "--format=", "HEAD"], capture_output=True, text=True).stdout
        expect(n == 2 and "p-worker:" in last and "p-check:" in last,
               "each agent's folder is committed in a commit of its own, naming it")
        expect(files.split() in (["worker/result.txt"], ["checker/verdict.txt"]),
               "and a commit holds only that agent's folder")

    off = dict(REGISTRY, job_system=False)
    with tempfile.TemporaryDirectory() as td:
        _, reg, *_ = build(Path(td), off)
        expect("p-worker" not in reg.agents, "a registry that does not say job_system: true adds no agent")

    def clash(site):
        site["agent_aliases"]["p-worker"] = "agent"
    with tempfile.TemporaryDirectory() as td:
        expect(refused(lambda: build(Path(td), site_edit=clash), "retire the alias"),
               "a name an agent alias already gives another agent is refused, naming the alias")

    bad = yaml.safe_load(yaml.safe_dump(REGISTRY))
    bad["agents"][0]["binds"].append({"at": "/x", "from": "{nowhere}/x", "mode": "ro"})
    with tempfile.TemporaryDirectory() as td:
        expect(refused(lambda: build(Path(td), bad), "no machine fills"),
               "a row naming something no machine fills is refused")

    # A row marked optional: the registry every machine reads holds a folder one machine
    # has and another does not, so the row is taken and left out of the plan where its
    # source is missing, rather than refusing the whole registry and stopping every
    # agent's submissions.
    opt = yaml.safe_load(yaml.safe_dump(REGISTRY))
    opt["agents"][0]["binds"].append(
        {"at": "/startup", "from": "{root}/not_on_this_machine", "mode": "rw", "optional": True})
    with tempfile.TemporaryDirectory() as td:
        reg_mod, reg, jobs, projl, root, res = build(Path(td), opt)
        plan = reg.plan("p-worker", session=True)
        expect(not any(dst == "/startup" for _s, dst, _m in plan.binds),
               "an agent bind marked optional whose source is not there is left out of the plan")
        expect(any(dst == "/project" for _s, dst, _m in plan.binds),
               "every other row of that agent still stands")
    there = yaml.safe_load(yaml.safe_dump(REGISTRY))
    there["agents"][0]["binds"].append(
        {"at": "/startup", "from": "{project}", "mode": "rw", "optional": True})
    with tempfile.TemporaryDirectory() as td:
        reg_mod, reg, jobs, projl, root, res = build(Path(td), there)
        plan = reg.plan("p-worker", session=True)
        expect(any(dst == "/startup" for _s, dst, _m in plan.binds),
               "an optional row whose source is there is bound like any other")

    nohome = yaml.safe_load(yaml.safe_dump(REGISTRY))
    nohome["agents"][1]["binds"] = [b for b in nohome["agents"][1]["binds"] if b["at"] != "/claude_home"]
    with tempfile.TemporaryDirectory() as td:
        expect(refused(lambda: build(Path(td), nohome), "binds no /claude_home"),
               "an agent with no Claude home row is refused")

    # Every session is named <analysis short name>-<agent type>-<clone number>, and the
    # name says nothing about being a job: the partition says that (the user,
    # 2026-10-29). These check the first two parts, which the broker takes from here.
    with tempfile.TemporaryDirectory() as td:
        _m, reg, _j, _pl, _r, _res = build(Path(td))
        expect(reg.short("p-worker", "P") == "p-worker",
               "an agent of the project's registry is already the analysis and the type")
        expect(reg.short("agent", "P") == "p-agent",
               "an agent with an analysis is named after it, whether it audits that analysis or is merely bound to it")
        expect(reg.short("other", None) == "other",
               "an agent bound to no analysis has nothing true to put there and keeps its own name")

    def both_parts(site):
        site["agent_aliases"] = {"ag": "agent", "p-ag": {"agent": "agent", "project": "p"}}
    with tempfile.TemporaryDirectory() as td:
        _m, reg, _j, _pl, _r, _res = build(Path(td), site_edit=both_parts)
        expect(reg.short("agent", "P") == "p-ag",
               "an alias naming the analysis and the type beats the shorter alias that names only the type")

    def no_alias(site):
        site["project_aliases"] = {}
    with tempfile.TemporaryDirectory() as td:
        expect(refused(lambda: build(Path(td), site_edit=no_alias), "no short name"),
               "a project with no short name to name its agents by is refused")

    # An adversarial run: `run:<run id>` is the whole context of a request, so a held-out
    # audit reads the run's copy, keeps its home in the run and clones into the run, and
    # every job it asks for inherits that (the broker stamps the session's context).
    tested = dict(REGISTRY, auditors_tested=True)
    with tempfile.TemporaryDirectory() as td:
        reg_mod, reg, jobs, projl, root, res = build(Path(td), tested)
        run = "P_2026-10-29_000000"
        rd = root / "adversarial_runs" / run
        (rd / "project").mkdir(parents=True)
        (rd / "truth.yaml").write_text("run_id: x\n")
        (rd / "project" / "contract.lock.yaml").write_text(yaml.safe_dump(
            {"contract": {"version": "v0.1.1"}, "image": {"name": "agent_r", "version": "v0.2.0"}}))
        key = f"run:{run}"
        expect(reg.project_path("p-check", key) == f"{rd}/project", "a run names the run's copy as the project")
        expect(reg.home_path("p-check", key) == f"{rd}/homes/checker", "a fresh Claude home in the run")
        expect(reg.rerun_path("p-check", key) == f"{rd}/rerun", "and the clone in the run, never production's")
        chk = reg.plan("p-check", session=True, project_key=key, home_key=key, rerun_key=key)
        expect((f"{rd}/project", "/project", "ro") in chk.binds and (f"{rd}/project/checker", "/project/checker", "rw") in chk.binds
               and not any(src.startswith(str(projl)) for src, _, _ in chk.binds),
               "every row is filled from the run: nothing of the production project is bound")
        expect(chk.context == {"project": key, "claude_home": key, "rerun": key} and chk.rerun == f"{rd}/rerun",
               "the plan records the run as its context, so the jobs it asks for inherit it")
        expect(chk.lock_source == f"{rd}/project/contract.lock.yaml", "the lock is the one the copy was made at")
        expect(refused(lambda: reg.plan("p-check", True, project_key=key, home_key="run:other"), "one run"),
               "two runs in one request are refused")
        expect(refused(lambda: reg.plan("p-check", True, project_key="run:nope"), "no adversarial run"),
               "a run that does not exist is refused")
        expect(refused(lambda: reg.plan("p-check", True, project_key="loki:x"), "adversarial run"),
               "the older shape's keys are refused, naming the run form")

    # Loki and Heimdall join for a project whose auditors are tested, from the Meta-Agent's
    # registry of agents that belong to no project, named by the project's short name.
    unattached = {"agents": [
        {"name": "loki", "type": "loki", "image": "agent_r", "workdir": "/loki",
         "binds": [{"at": "/project", "from": "{project}", "mode": "ro"},
                   {"at": "/runs", "from": "{runs}", "mode": "rw"},
                   {"at": "/loki", "from": "{general}/loki", "mode": "rw"},
                   {"at": "/claude_home", "from": "{homes}/loki", "mode": "rw"}]},
        {"name": "heimdall", "type": "heimdall", "image": "agent_base", "workdir": "/heimdall", "needs_run": True,
         "binds": [{"at": "/runs", "from": "{runs}", "mode": "ro"},
                   {"at": "/runs/{run_id}/scores", "from": "{run}/scores", "mode": "rw"},
                   {"at": "/heimdall", "from": "{general}/heimdall", "mode": "rw"},
                   {"at": "/claude_home", "from": "{homes}/heimdall", "mode": "rw"}]}]}
    for registry_doc, want_them in ((tested, True), (REGISTRY, False)):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "agent_work" / "meta").mkdir(parents=True)
            (Path(td) / "agent_work" / "meta" / "agent_registry.yaml").write_text(yaml.safe_dump(unattached))
            reg_mod, reg, jobs, projl, root, res = build(Path(td), registry_doc)
            have = "p-loki" in reg.agents and "p-heimdall" in reg.agents
            if not want_them:
                expect(not have, "a project whose registry does not say auditors_tested gets no Loki or Heimdall")
                continue
            expect(have, "a project whose auditors are tested gets p-loki and p-heimdall")
            expect(reg.setup("p-loki") == f"{root}/meta/agent_def/loki",
                   "Loki's setup, where its inbox is, is its type folder")
            lp = reg.plan("p-loki", session=True)
            expect((str(projl), "/project", "ro") in lp.binds and (f"{root}/adversarial_runs", "/runs", "rw") in lp.binds,
                   "Loki reads the clean project and writes the runs")
            expect(refused(lambda: reg.plan("p-heimdall", session=True), "one adversarial run"),
                   "Heimdall without a run is refused")
            run = "P_2026-10-29_000001"
            rd = root / "adversarial_runs" / run
            rd.mkdir(parents=True); (rd / "truth.yaml").write_text("run_id: x\n")
            hp = reg.plan("p-heimdall", session=True, project_key=f"run:{run}", home_key=f"run:{run}")
            expect((f"{rd}/scores", f"/runs/{run}/scores", "rw") in hp.binds and (f"{rd}/homes/heimdall", "/claude_home", "rw") in hp.binds,
                   "Heimdall writes the scores of the run it is given, in a home of that run")

    # Inside an agent of a project in the tree, the project is at /project and the folder
    # above it is not in the container, so the host path of its agent_registry.yaml cannot
    # be read: the registry held only site.yaml's agents and a manager could not submit its
    # own project's sessions (the Brudno manager, 2026-10-28, again under 0.2.52).
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        reg_mod, reg, jobs, projl, root, res = build(tmp)
        container = tmp / "container_project"
        container.mkdir()
        shutil.copy(projl / "agent_registry.yaml", container / "agent_registry.yaml")
        # A session of such an agent has the project at /project, with the lock copy
        # bound beside it, which is what the plan reads.
        shutil.copy(projl / "contract.lock.yaml", container / "contract.lock.yaml")
        moved = projl.with_name(projl.name + ".not_here")
        projl.rename(moved)                     # as a container sees it: the host path is gone
        try:
            os.environ["JOBS_OWN_PROJECT"] = str(container)
            reg_mod.OWN_PROJECT = container
            inside = reg_mod.Registry(jobs / "versions" / "vtest", jobs)
            expect("p-worker" in inside.agents and "p-check" in inside.agents,
                   "a session inside the project reads its own registry at /project, so it "
                   "can submit its project's agents")
            # 0.2.78 let the name resolve and the plan then read the project's lock at its
            # host path, which the container cannot see either: the manager's submission
            # ended at "<project>/contract.lock.yaml does not exist" (2026-10-30).
            plan = inside.plan("p-worker", session=True)
            expect(plan.image.endswith("agent_r.sif"),
                   "a session inside the project plans, reading its lock at /project")
            other = tmp / "another_project"
            other.mkdir()
            doc = yaml.safe_load((container / "agent_registry.yaml").read_text())
            doc["project"] = "Some_Other_Project"
            doc.pop("short", None)
            (other / "agent_registry.yaml").write_text(yaml.safe_dump(doc, sort_keys=False))
            reg_mod.OWN_PROJECT = other
            outside = reg_mod.Registry(jobs / "versions" / "vtest", jobs)
            expect("p-worker" not in outside.agents,
                   "a registry at /project that names another project is not read as this one's")
        finally:
            os.environ.pop("JOBS_OWN_PROJECT", None)
            reg_mod.OWN_PROJECT = pathlib_Path("/project")
            moved.rename(projl)

    # A project's further input, by the name config.yaml gives it, and a folder beside
    # agent_work written {root}/../name: both filled the way the launcher fills them.
    import copy
    named = copy.deepcopy(REGISTRY)
    named["agents"][0]["binds"] += [{"at": "{prior}", "from": "{prior}", "mode": "ro"},
                                    {"at": "/sibling", "from": "{root}/../sibling", "mode": "ro"}]
    def with_input(site):
        site["layout_projects"]["P"]["inputs"] = {"prior": "/lab/prior_data"}
    with tempfile.TemporaryDirectory() as td:
        reg_mod, reg, jobs, projl, root, res = build(Path(td), registry=named, site_edit=with_input)
        binds = reg.plan("p-worker", session=True).binds
        expect(("/lab/prior_data", "/lab/prior_data", "ro") in binds,
               "a row may name a project's input by its name, and binds it at its own path")
        expect((str(root.parent / "sibling"), "/sibling", "ro") in binds,
               "a {root}/../ row is filled and normalized to the folder beside agent_work")
    # The tool store bound at its own path: the job is told where it is, as AGENT_TOOLS.
    stored = copy.deepcopy(REGISTRY)
    stored["agents"][0]["binds"].append({"at": "{root}/system/tools", "from": "{root}/system/tools", "mode": "ro"})
    with tempfile.TemporaryDirectory() as td:
        def with_store(site):
            site["paths"]["tools"] = str(Path(td) / "agent_work" / "system" / "tools")
        reg_mod, reg, jobs, projl, root, res = build(Path(td), registry=stored, site_edit=with_store)
        (root / "system" / "tools").mkdir(parents=True, exist_ok=True)
        plan = reg.plan("p-worker", session=False)
        expect(plan.tools == f"{root}/system/tools", "a plan that binds the tool store carries its path")
        import broker
        script = broker.render_container(plan, {"kind": "default", "argv": ["true"]}, Path(td) / "jobdir3", False)
        script = "\n".join(script) if isinstance(script, list) else str(script)
        expect(f"AGENT_TOOLS={root}/system/tools" in script, "and the job's container is given it as AGENT_TOOLS")
        expect(reg.plan("p-check", session=True).tools is None and "AGENT_TOOLS" not in "\n".join(
            broker.render_container(reg.plan("p-check", session=True), {"kind": "agent_session"}, Path(td) / "jobdir4", True)),
               "an agent that does not bind the store is given no AGENT_TOOLS")

    unnamed = copy.deepcopy(REGISTRY)
    unnamed["agents"][0]["binds"].append({"at": "/x", "from": "{not_an_input}", "mode": "ro"})
    with tempfile.TemporaryDirectory() as td:
        try:
            build(Path(td), registry=unnamed)
            expect(False, "a row naming an input its project does not have is refused")
        except Exception as e:
            expect("no machine fills" in str(e), "a row naming an input its project does not have is refused")

    print(f"\n{failed} expectation(s) failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
