#!/usr/bin/env python3
"""Self-test for project_paths.py: both project shapes, and the fallback's agreement.

What this pins:

* a project with one folder per agent resolves its workspace to `analysis/output`,
  each audit's results to that auditor's own `output/`, and the presenter's and the
  manager's folders to theirs;
* a project with one workspace resolves exactly as every tool read it before the
  second shape existed;
* the contract's own `tools/paths.py` is used when it can be read, and answers the
  same as the fallback for both shapes, so a project whose lock pins a contract too
  old to carry that module is not read differently from one that does.

    python3 /workspace/tools/test_project_paths.py
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import locks  # noqa: E402
import project_paths as pp  # noqa: E402

CONTRACTS = pathlib.Path("/managed/agent_resources/contracts/versions")
FAILED = []


def expect(ok, what, detail=""):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)
        if detail:
            print("      " + str(detail).strip().replace("\n", " | ")[:300])


def per_agent_project(root):
    """A project in the one-folder-per-agent shape, with the folders that identify it."""
    p = root / "Per_Agent_Project"
    (p / "analysis" / "output" / "scripts").mkdir(parents=True)
    for agent in ("rationale", "statistics", "transformation_fidelity", "figure_fidelity",
                  "reproducibility", "science_context", "presenter", "project_manager"):
        (p / agent / "output").mkdir(parents=True)
    (p / "contract.lock.yaml").write_text("contract:\n  version: v0.1.66\n")
    return p


def one_workspace_project(root):
    """A project in the one-workspace shape."""
    p = root / "One_Workspace_Project"
    (p / "workspace" / "scripts").mkdir(parents=True)
    (p / "workspace" / "audit" / "rationale").mkdir(parents=True)
    (p / "workspace" / "presentations").mkdir(parents=True)
    (p / "contract.lock.yaml").write_text("contract:\n  version: v0.1.66\n")
    return p


def newest_contract():
    """The newest contract worktree that carries tools/paths.py, or None.

    Ordered by locks.newest_release, which reads the version numbers, so this and the
    tool under test pick the same release.
    """
    newest = locks.newest_release(CONTRACTS)
    if newest is None or not (newest / "tools" / "paths.py").exists():
        return None
    return newest


def main():
    root = pathlib.Path(tempfile.mkdtemp())
    per, one = per_agent_project(root), one_workspace_project(root)

    print("a project with one folder per agent")
    w = pp.resolve(per)
    expect(w["shape"] == pp.PER_AGENT, "its shape is read as one folder per agent", w["shape"])
    expect(w["workspace"] == per / "analysis" / "output",
           "the analysis workspace is the analysis agent's output", w["workspace"])
    expect(w["audits"]["transforms"] == per / "transformation_fidelity" / "output",
           "an audit's results are in that auditor's own folder", w["audits"]["transforms"])
    expect(w["review"] == per / "science_context" / "output",
           "the review writes in the folder the contract names science_context", w["review"])
    expect(w["owned"]["presentations"] == per / "presenter" / "output",
           "the decks are the presenter's output", w["owned"]["presentations"])
    expect(pp.inside(per, w["audits"]["rationale"]) == "rationale/output",
           "a path inside the project is written relative to it for a Git pathspec")

    print("\na project with one workspace")
    w = pp.resolve(one)
    expect(w["shape"] == pp.ONE_WORKSPACE, "its shape is read as one workspace", w["shape"])
    expect(w["workspace"] == one / "workspace", "the workspace is workspace/", w["workspace"])
    expect(w["audits"]["figures"] == one / "workspace" / "audit" / "figures",
           "an audit's results are under workspace/audit/", w["audits"]["figures"])
    expect(w["review"] == one / "workspace" / "scientific_context",
           "the review writes under workspace/", w["review"])
    expect(w["owned"]["schedule"] == one / "workspace" / "schedule",
           "the schedule is under workspace/", w["owned"]["schedule"])

    print("\nthe contract a lock no longer pins (MQ95)")
    newest = newest_contract()
    expect(pp.contract_dir({}) == newest,
           "a lock that pins no contract resolves to the newest release",
           pp.contract_dir({}))
    expect(pp.contract_dir({"contract": {"version": "v9.9.9"}}) == CONTRACTS.parent / "repo",
           "a lock pinning a release this host does not hold falls back to the working folder",
           pp.contract_dir({"contract": {"version": "v9.9.9"}}))

    print("\nthe contract's own module, where it can be read")
    contract = newest_contract()
    if contract is None:
        expect(True, f"no contract worktree under {CONTRACTS} carries tools/paths.py; "
                     "the fallback is all this host can check")
    else:
        expect(pp.contract_module(contract) is not None,
               f"the module loads from {contract.name}")
        for project in (per, one):
            from_contract = pp.resolve(project, contract)
            from_fallback = pp.resolve(project)
            same = all(from_contract[k] == from_fallback[k]
                       for k in ("shape", "project", "workspace", "audits", "review", "owned"))
            expect(same, f"it answers as the fallback does for {project.name}",
                   f"{from_contract} vs {from_fallback}")
        expect(pp.contract_module(root / "no_such_contract") is None,
               "a path with no tools/paths.py reads as no module, so the fallback runs")

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("all passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
