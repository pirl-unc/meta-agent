#!/usr/bin/env python3
"""Checks for site.yaml's frozen_projects: nothing runs against a frozen project in the
older shape, by default, by name or as a Loki copy, while its copy in the
one-folder-per-agent layout, which keeps its name, runs as before.

    python3 tests/test_frozen_project.py
"""
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "tests"))
import test_agent_registry as tar  # noqa: E402  (its fixture: an older project P and P's copy with a registry)

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def freeze(site):
    site["frozen_projects"] = ["P"]


def main():
    with tempfile.TemporaryDirectory() as td:
        reg_mod, reg, jobs, projl, root, res = tar.build(Path(td), site_edit=freeze)
        expect(tar.refused(lambda: reg.plan("agent", session=True), "is frozen"),
               "an agent whose own project is frozen cannot run against it by default")
        expect(tar.refused(lambda: reg.plan("agent", True, project_key="project:P"), "is frozen"),
               "nor by naming it")
        copy = Path(td) / "loki" / "mutated_data" / "run1" / "project"
        (copy / "workspace").mkdir(parents=True)
        (copy / "contract.lock.yaml").write_text((Path(td) / "proj" / "contract.lock.yaml").read_text())
        plan = reg.plan("agent", True, project_key="loki:run1")
        expect("mutated_data/run1" in plan.project,
               "a Loki copy of it still runs, since it writes the copy and reads the frozen folder")
        plan = reg.plan("agent", True, project_key="project:Q")
        expect(plan.project.endswith("proj_q"), "it still runs against another project named in the request")
        plan = reg.plan("p-worker", session=True)
        expect(plan.project == str(projl), "the copy's own agents, which share the frozen project's name, run as before")
        plan = reg.plan("agent", True, project_key="layout:P")
        expect(plan.project == str(projl), "and so does the copy reached through the layout route")
        sys.path.insert(0, str(Path(reg_mod.__file__).parent / "tools"))
        import commit_audits
        rows = commit_audits.audit_binds(reg)
        expect(not any(a == "agent" for a, _, _ in rows),
               "the committer passes over the frozen project, leaving its folder as it is")

    def bad(site):
        site["frozen_projects"] = ["Nowhere"]
    with tempfile.TemporaryDirectory() as td:
        expect(tar.refused(lambda: tar.build(Path(td), site_edit=bad), "frozen_projects"),
               "freezing a project site.yaml does not list is refused")

    print(f"\n{failed} expectation(s) failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
