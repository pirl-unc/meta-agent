"""Where a project's own files are: the three the Meta-Agent writes.

    project_file(project_dir, "contract.lock.yaml")

A project keeps `agent_registry.yaml`, `contract.lock.yaml` and `PROJECT_RULES.md` in its
`meta_data/` folder (MQ52). Until its manager has moved one, it is at the project root,
so this returns the moved file where there is one and the root's otherwise. Every tool
that reads one of those files for a project asks here, so the move is made in one place.
"""
import subprocess
from pathlib import Path


def project_file(project_dir, name):
    project_dir = Path(project_dir)
    moved = project_dir / "meta_data" / name
    return moved if moved.exists() else project_dir / name


def _git(folder, *a):
    r = subprocess.run(["git", "-C", str(folder), *a], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def project_files_version(project_dir):
    """(commit, state) of the project's meta_data/ folder, which its own repository tracks:
    the last commit that changed it, and whether anything in it is uncommitted. (None, reason)
    before the manager has moved the files there, or where the project is no repository
    (MQ53)."""
    project_dir = Path(project_dir)
    if not (project_dir / "meta_data").is_dir():
        return None, "no meta_data/ folder yet"
    if _git(project_dir, "rev-parse", "--git-dir") is None:
        return None, "the project is not a Git repository"
    commit = _git(project_dir, "log", "-1", "--format=%H", "--", "meta_data")
    if not commit:
        return None, "meta_data/ has never been committed"
    return commit, ("dirty" if _git(project_dir, "status", "--porcelain", "--", "meta_data") else "clean")
