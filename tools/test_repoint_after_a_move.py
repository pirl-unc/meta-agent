#!/usr/bin/env python3
"""Checks for tools/repoint_after_a_move.py, against a fixture tree.

What this pins:

* a bind's `from:` path that the move left behind is repaired to this tree's own, and
  the `at:` beside it, which is the container path the agent sees, is left alone;
* a row that binds something at its own host path, writing the path twice, moves both;
* a lock's image path and a dataset outside the tree are repaired through the folders
  above it, not only through the tree itself;
* a path that exists, and a path written with a name the launcher fills, are untouched;
* a path that cannot be placed is reported and never guessed at, and so is one whose
  missing part sits inside a folder that is still there, such as an archived copy of a
  project, which must never be repointed at the live project;
* without --rewrite no file changes.

    python3 /workspace/tools/test_repoint_after_a_move.py
"""
import os
import pathlib
import subprocess
import sys
import tempfile

TOOL = pathlib.Path(__file__).resolve().parent / "repoint_after_a_move.py"
FAILED = 0


def expect(name, got, want):
    global FAILED
    if got == want:
        print(f"ok   {name}")
    else:
        FAILED += 1
        print(f"FAIL {name}\n       got  {got!r}\n       want {want!r}")


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def fixture(place):
    """A tree at <place>/agent_work whose files all name a tree at /gone/agent_work."""
    tree = place / "agent_work"
    (tree / "system/tools").mkdir(parents=True)
    (tree / "meta/agent_def/shared_resources/images/versions/v0.1.1").mkdir(parents=True)
    (tree / "meta/agent_def/shared_resources/images/versions/v0.1.1/agent_r.sif").touch()
    (place / "datasets/P").mkdir(parents=True)
    write(tree / "system/config.yaml",
          "root: /gone/agent_work\n"
          "projects:\n  P:\n    data: /gone/datasets/P\n")
    write(tree / "meta/agent_registry.yaml",
          "agents:\n"
          "- name: one\n"
          "  binds:\n"
          "  - {at: /project, from: /gone/agent_work/system/tools, mode: ro}\n"
          "  - {at: /gone/agent_work/system/tools, from: /gone/agent_work/system/tools, mode: ro}\n"
          '  - {at: /skills, from: "{root}/meta/agent_def", mode: ro}\n'
          f"  - {{at: /data, from: {tree}/system, mode: ro}}\n"
          "  - {at: /nowhere, from: /vanished/entirely/for/good, mode: ro}\n"
          f"  - {{at: /archived, from: {tree}/archive/was_here/system/tools, mode: ro}}\n")
    (tree / "archive").mkdir()
    write(tree / "analyses/P/meta_data/contract.lock.yaml",
          "image:\n  version: v0.1.1\n"
          "  path: /gone/agent_work/meta/agent_def/shared_resources/images/"
          "versions/v0.1.1/agent_r.sif\n")
    write(tree / "meta/tools/start.sh",
          "# bash /gone/agent_work/meta/tools/start.sh\nTREE=/gone/agent_work\n")
    return tree


def run(tree, *args):
    env = dict(os.environ, AGENT_WORK_TREE=str(tree))
    return subprocess.run([sys.executable, str(TOOL), *args], env=env,
                          capture_output=True, text=True)


def test_reports_then_rewrites():
    with tempfile.TemporaryDirectory() as tmp:
        tree = fixture(pathlib.Path(tmp))
        before = (tree / "meta/agent_registry.yaml").read_text()
        out = run(tree).stdout
        expect("the report names the tree it would write into", str(tree) in out, True)
        expect("the report changes no file",
               (tree / "meta/agent_registry.yaml").read_text(), before)
        expect("the report says what writes the repairs", "--rewrite" in out, True)

        res = run(tree, "--rewrite")
        registry = (tree / "meta/agent_registry.yaml").read_text()
        expect("a bind's from: path is repaired to this tree",
               f"from: {tree}/system/tools" in registry, True)
        expect("the container path beside it is left alone",
               "{at: /project, from:" in registry, True)
        expect("a path bound at its own host path moves on both sides",
               f"{{at: {tree}/system/tools, from: {tree}/system/tools" in registry, True)
        expect("a path written with a name the launcher fills is untouched",
               '"{root}/meta/agent_def"' in registry, True)
        expect("a path that exists is untouched",
               f"from: {tree}/system," in registry, True)
        expect("a path that cannot be placed is left as it was",
               "/vanished/entirely/for/good" in registry, True)
        expect("a path missing from inside a folder that is there is left as it was",
               f"from: {tree}/archive/was_here/system/tools" in registry, True)

        lock = (tree / "analyses/P/meta_data/contract.lock.yaml").read_text()
        expect("a lock's image path is repaired", f"path: {tree}/meta" in lock, True)
        config = (tree / "system/config.yaml").read_text()
        expect("the root in this machine's config is repaired",
               f"root: {tree}" in config, True)
        expect("a dataset above the tree is repaired through the folder above it",
               f"data: {tree.parent}/datasets/P" in config, True)
        script = (tree / "meta/tools/start.sh").read_text()
        expect("a host command in a comment is repaired",
               f"bash {tree}/meta/tools/start.sh" in script, True)
        expect("it exits 0 once it has written every repair it can prove",
               res.returncode, 0)

        again = run(tree, "--rewrite")
        expect("a second run finds nothing left to repair",
               "0 path(s) named somewhere else" in again.stdout, True)


def test_unplaced_is_listed_only_when_asked():
    with tempfile.TemporaryDirectory() as tmp:
        tree = fixture(pathlib.Path(tmp))
        quiet = run(tree).stdout
        expect("the report does not list what it cannot place",
               "/vanished/entirely/for/good" in quiet, False)
        expect("it says how many it could not place",
               "could not be placed" in quiet, True)
        asked = run(tree, "--unplaced").stdout
        expect("--unplaced lists them",
               "/vanished/entirely/for/good" in asked, True)


def test_a_stale_release_copy_is_reported_not_written():
    with tempfile.TemporaryDirectory() as tmp:
        tree = fixture(pathlib.Path(tmp))
        jobs = tree / "meta/agent_def/shared_resources/jobs"
        write(jobs / "repo/site.yaml", "paths:\n  tools: /gone/agent_work/system/tools\n")
        released = jobs / "versions/v0.1.1/site.yaml"
        write(released, "paths:\n  tools: /gone/agent_work/system/tools\n")
        released.chmod(0o444)
        res = run(tree, "--rewrite")
        expect("the source copy is repaired",
               f"tools: {tree}/system/tools" in (jobs / "repo/site.yaml").read_text(), True)
        expect("a read-only release copy is not written",
               "/gone/agent_work" in released.read_text(), True)
        expect("it hands over the command that installs the repaired copy",
               f"cp {tree}/meta/agent_def/shared_resources/jobs/repo/site.yaml" in res.stdout,
               True)
        expect("it exits 1 while a release copy is still stale", res.returncode, 1)


if __name__ == "__main__":
    for fn in list(globals().values()):
        if callable(fn) and getattr(fn, "__name__", "").startswith("test_"):
            fn()
    print(f"\n{FAILED} expectation(s) failed")
    sys.exit(1 if FAILED else 0)
