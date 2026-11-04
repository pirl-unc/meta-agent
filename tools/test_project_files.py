#!/usr/bin/env python3
"""project_file() returns a project's file from meta_data/ once it is there, and from the root before."""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import subprocess

from project_files import project_file, project_files_version  # noqa: E402

fails = 0


def check(what, got, want):
    global fails
    if got == want:
        print(f"ok    {what}")
    else:
        print(f"FAIL  {what}: {got} != {want}")
        fails += 1


with tempfile.TemporaryDirectory() as d:
    p = pathlib.Path(d)
    check("a file not yet moved is the root's", project_file(p, "contract.lock.yaml"), p / "contract.lock.yaml")
    (p / "contract.lock.yaml").write_text("root\n")
    (p / "meta_data").mkdir()
    check("an empty meta_data/ changes nothing", project_file(p, "contract.lock.yaml"), p / "contract.lock.yaml")
    (p / "meta_data" / "contract.lock.yaml").write_text("moved\n")
    check("a moved file is the one in meta_data/", project_file(str(p), "contract.lock.yaml"), p / "meta_data" / "contract.lock.yaml")
    check("another file of the three still comes from the root", project_file(p, "PROJECT_RULES.md"), p / "PROJECT_RULES.md")
with tempfile.TemporaryDirectory() as d:
    p = pathlib.Path(d)
    check("no folder yet is no commit", project_files_version(p)[0], None)
    (p / "meta_data").mkdir()
    check("a folder in a project that is no repository is no commit", project_files_version(p)[1], "the project is not a Git repository")
    g = lambda *a: subprocess.run(["git", "-C", str(p), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                                  capture_output=True, check=True)
    g("init", "-q")
    (p / "meta_data" / "contract.lock.yaml").write_text("a\n")
    check("a folder never committed has no commit", project_files_version(p)[1], "meta_data/ has never been committed")
    g("add", "-A"); g("commit", "-q", "-m", "first")
    commit, state = project_files_version(p)
    check("a committed folder is clean at its commit", (len(commit), state), (40, "clean"))
    (p / "elsewhere.txt").write_text("x\n")
    g("add", "-A"); g("commit", "-q", "-m", "a change outside meta_data/")
    check("a commit elsewhere in the project does not move it", project_files_version(p)[0], commit)
    (p / "scratch.txt").write_text("untracked and outside\n")
    check("an untracked file outside meta_data/ does not make it dirty", project_files_version(p)[1], "clean")
    (p / "meta_data" / "contract.lock.yaml").write_text("b\n")
    check("an edited file makes it dirty", project_files_version(p)[1], "dirty")
print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
