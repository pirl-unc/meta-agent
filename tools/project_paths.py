#!/usr/bin/env python3
"""Where a project keeps each thing, for a tool of this agent, in either shape.

A project has one of two shapes, and the contract owns the rule that tells them
apart: `tools/paths.py` in the contract a project's lock pins resolves the analysis
workspace, each audit's results, the review's folder and the folders the presenter
and the manager own, whether the project keeps one workspace or one folder per agent.
Every tool here asks the project's own contract rather than naming a path, so none of
them has to know which shape a project has:

    import project_paths
    where = project_paths.resolve(mount, contract_dir)   # contract_dir may be None
    claims = where["workspace"] / "claims" / "claims.yaml"

`contract_dir` is the contract worktree a lock resolves to (stale_audits.contract_dir
does that resolution). A lock that pins no contract, which every project's now does
(MQ95), resolves to the newest release. With None, or with a contract too old to carry `tools/paths.py`
(before v0.1.60), the shape is read here instead: a project holding `analysis/output`
has one folder per agent, and anything else is read as one workspace, which is what
every tool did before the second shape existed. That fallback keeps a project whose
lock pins an older contract reporting rather than failing; the contract's own module is
what resolves everything else.

    python3 tools/project_paths.py <project> [<contract worktree>]
"""
import importlib.util
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import locks  # noqa: E402
from project_files import project_file  # noqa: E402

PER_AGENT = "one-folder-per-agent"
ONE_WORKSPACE = "single-workspace"

# The audit subtrees the contract names, and the agent whose folder holds each one in a
# project with one folder per agent. Used only by the fallback below; the contract's own
# module carries this table and is preferred wherever it can be read.
SUBTREE_AGENT = {
    "rationale": "rationale",
    "reproducibility": "reproducibility",
    "transforms": "transformation_fidelity",
    "statistics": "statistics",
    "figures": "figure_fidelity",
}
OWNED_AGENT = {"presentations": "presenter", "schedule": "project_manager", "pipeline": "raft"}
REVIEW_AGENT = "science_context"
ANALYSIS_AGENT = "analysis"

_CACHE = {}

RESOURCES = "/managed/agent_resources"


def contract_dir(lock, resources=RESOURCES):
    """Where this container sees the contract a lock pins, or None.

    A lock records the host path, which is not where this agent sees it, so the version
    is resolved against the mounted resources root first and the lock's own path is used
    only when it happens to exist (a test fixture, or the host).
    """
    contract = (lock or {}).get("contract") or {}
    version = str(contract.get("version") or "")
    if not version:
        # Nothing pins the contract (MQ95), so a lock that names none is read by the
        # newest release, which is what its project's agents bind.
        newest = locks.newest_release(Path(resources) / "contracts" / "versions")
        return newest if newest and (newest / "tools" / "audit_view.py").exists() else None
    for base in (Path(resources) / "contracts" / "versions" / version,
                 Path(str(contract.get("path") or "")),
                 Path(resources) / "contracts" / "repo"):
        if version and (base / "tools" / "audit_view.py").exists():
            return base
    return None


def for_project(project, resources=RESOURCES):
    """resolve() for a project, through the contract its own lock pins.

    The one call a tool makes when it has a project directory and nothing else: the
    lock says which contract the project is read by, and that contract's tools/paths.py
    resolves the shape. A project with no readable lock falls back as above.
    """
    project = Path(project)
    try:
        lock = yaml.safe_load(project_file(project, "contract.lock.yaml").read_text()) or {}
    except (OSError, yaml.YAMLError):
        lock = {}
    return resolve(project, contract_dir(lock, resources))


def contract_module(contract_dir):
    """The contract's tools/paths.py as a module, or None when it has none."""
    if not contract_dir:
        return None
    path = Path(contract_dir) / "tools" / "paths.py"
    key = str(path)
    if key in _CACHE:
        return _CACHE[key]
    module = None
    if path.exists():
        spec = importlib.util.spec_from_file_location(f"contract_paths_{abs(hash(key))}", path)
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(module)
            except Exception:                                    # a contract too old or broken
                module = None
    _CACHE[key] = module
    return module


def _fallback(project):
    """The shape read here, when no contract module can be: see the module docstring."""
    project = Path(project)
    if (project / "analysis" / "output").is_dir():
        ws = project / "analysis" / "output"
        return {"shape": PER_AGENT, "project": project, "workspace": ws,
                "audits": {s: project / a / "output" for s, a in SUBTREE_AGENT.items()},
                "review": project / REVIEW_AGENT / "output",
                "owned": {n: project / a / "output" for n, a in OWNED_AGENT.items()}}
    ws = project / "workspace"
    return {"shape": ONE_WORKSPACE, "project": project, "workspace": ws,
            "audits": {s: ws / "audit" / s for s in SUBTREE_AGENT},
            "review": ws / "scientific_context",
            "owned": {n: ws / n for n in OWNED_AGENT}}


def resolve(project, contract_dir=None):
    """{shape, project, workspace, audits, review, owned}, every path absolute."""
    module = contract_module(contract_dir)
    if module is None:
        return _fallback(project)
    shape, root, ws = module.resolve(str(project))
    return {"shape": shape, "project": Path(root), "workspace": Path(ws),
            "audits": {s: Path(d) for s, d in module.audit_dirs(str(project)).items()},
            "review": Path(module.review_dir(str(project))),
            "owned": {n: Path(module.owned_dir(str(project), n)) for n in OWNED_AGENT}}


def workspace(project, contract_dir=None):
    """The folder holding scripts/, artifacts/, figures/, claims/, docs/, references/."""
    return resolve(project, contract_dir)["workspace"]


def audit_dirs(project, contract_dir=None):
    """{subtree: directory} for every audit subtree the contract names."""
    return resolve(project, contract_dir)["audits"]


def review_dir(project, contract_dir=None):
    """Where the Scientific Context Review writes."""
    return resolve(project, contract_dir)["review"]


def owned_dir(project, name, contract_dir=None):
    """Where the folder one agent owns is: presentations, schedule or pipeline."""
    return resolve(project, contract_dir)["owned"][name]


def inside(project, path):
    """`path` written relative to the project root, for a Git pathspec; None if outside."""
    try:
        return str(Path(path).relative_to(Path(project)))
    except ValueError:
        return None


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        print(__doc__.strip().splitlines()[0], file=sys.stderr)
        return 64
    where = resolve(args[0], args[1] if len(args) > 1 else None)
    print(f"shape:     {where['shape']}")
    print(f"project:   {where['project']}")
    print(f"workspace: {where['workspace']}")
    for subtree, d in sorted(where["audits"].items()):
        print(f"audit {subtree:16} {d}")
    print(f"review:    {where['review']}")
    for name, d in sorted(where["owned"].items()):
        print(f"{name}: {d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
