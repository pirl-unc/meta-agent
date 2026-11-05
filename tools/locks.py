"""Every lock that pins shared-resource versions: the listed projects, and every
copy Loki has made of one (auditors run against the copy with its own lock, so a
version the copy pins is bound by a running container). Standard library only.

A copy is <loki setup>/mutated_data/<run>/project/contract.lock.yaml in the layout
Loki had before it moved, and <tree>/adversarial_runs/<run>/project/contract.lock.yaml
in the one-folder-per-agent tree. A caller that knows where a tree is passes its runs
folder, because this file reads no configuration.

It also resolves the newest release of a resource no lock pins, which the contract now
is (MQ95), for the tools that used to read the version out of a lock.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project_files import project_file  # noqa: E402

LOKI_COPIES = Path("/managed/auditing_agents/loki/mutated_data")


def loki_copy_locks(root=LOKI_COPIES, *extra_roots):
    """[(name, lock path)] for every Loki copy that has a lock, oldest run first.

    `extra_roots` are further folders of runs, each holding one directory per run, as
    the tree's `adversarial_runs/` does.
    """
    out = []
    for base in (root, *extra_roots):
        base = Path(base)
        if not base.is_dir():
            continue
        out += [(f"loki copy {run.name}", project_file(run / "project", "contract.lock.yaml"))
                for run in sorted(base.iterdir())
                if project_file(run / "project", "contract.lock.yaml").exists()]
    return out


VERSION_NUMBERS = re.compile(r"\d+")


def newest_release(versions_dir):
    """The highest-numbered release under a resource's versions/ folder, or None.

    Nothing pins the contract any more: every project reads the newest released
    version (MQ95), so a tool that used to take the version from a lock's `contract`
    block resolves it here. The releases are ordered by the numbers in each name,
    because a plain sort puts v0.1.9 after v0.1.67.
    """
    base = Path(versions_dir)
    if not base.is_dir():
        return None
    releases = [p for p in base.iterdir() if p.is_dir() and p.name.startswith("v")]
    if not releases:
        return None
    return max(releases, key=lambda p: [int(n) for n in VERSION_NUMBERS.findall(p.name)])
