#!/usr/bin/env python3
"""Self-test for pins.py: which versions count as pinned, and which may go.

The hazard is a version reported removable that something still binds. Two pins
are easy to miss, and both are checked here against a tree built for the test: the
folder a project had before it moved into the one-folder-per-agent tree, which is
frozen and still has a lock, and the image the job system runs an image release
inside, named by checksum in release_image.yaml.

    python3 /workspace/tools/test_pins.py
"""
import pathlib
import subprocess
import sys
import tempfile

TOOL = pathlib.Path(__file__).resolve().parent / "pins.py"
FAILED = []


def expect(ok, what, detail=""):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)
        if detail:
            print("      " + detail.strip().replace("\n", " | ")[:300])


def tree(frozen=True, release_version=None, frozen_lock=True):
    """A resources tree and a projects.yaml, with three image versions."""
    root = pathlib.Path(tempfile.mkdtemp())
    res = root / "agent_resources"
    for v in ("v0.1.1", "v0.1.2", "v0.1.3"):
        (res / "images" / "versions" / v).mkdir(parents=True)
    (res / "contracts" / "versions" / "v0.1.1").mkdir(parents=True)

    def lock(at, image):
        at.mkdir(parents=True, exist_ok=True)
        (at / "contract.lock.yaml").write_text(
            "contract:\n  version: v0.1.1\nimage:\n  name: agent_r\n"
            f"  version: {image}\n")

    project = root / "agent_work" / "analyses" / "A_Project"
    lock(project, "v0.1.1")
    text = ("projects:\n"
            f"  - name: A_Project\n    mount: {project}\n    host: {project}\n"
            "    status: active\n")
    if frozen:
        older = root / "analyses" / "A_Project"
        if frozen_lock:
            lock(older, "v0.1.2")
        else:
            older.mkdir(parents=True, exist_ok=True)
        text += ("frozen_originals:\n"
                 f"  - name: A_Project\n    mount: {older}\n    host: {older}\n")
    (root / "projects.yaml").write_text(text)
    if release_version:
        d = res / "jobs" / "versions" / "current"
        d.mkdir(parents=True)
        (d / "release_image.yaml").write_text(
            f"version: {release_version}\nfile: agent_base.sif\nsha256: abc\n")
    return root, res


def run(root, res, tools=None, meta_root=None):
    cmd = [sys.executable, str(TOOL), "--projects", str(root / "projects.yaml"),
           "--resources", str(res)]
    if tools:
        cmd += ["--tools", str(tools)]
    if meta_root:
        cmd += ["--meta-root", str(meta_root)]
    return subprocess.run(cmd, capture_output=True, text=True)


def with_tree_registry(root, version="v0.1.2"):
    """A tree registry naming an image version for the two agents that read no project
    lock. Their folders hold no run command, so nothing else names what they run, and a
    report that misses the file calls the version removable while they start from it."""
    meta = root / "agent_work" / "meta"
    meta.mkdir(parents=True, exist_ok=True)
    (meta / "agent_registry.yaml").write_text(
        "agents:\n"
        "\n- name: resource_audit\n  image: agent_r\n"
        f"  image_version: {version}\n"
        "\n- name: meta\n  image: agent_base\n"
        f"  image_version: {version}\n")
    return meta


def with_tool_store(root, store, tool="picard", version="v2.27.5", pinned=True):
    """A store outside the resources folder, holding one version of one tool, and the
    project's lock pinning that version when `pinned`. The store moved to system/tools
    in the tree, so a report that reads it under the resources folder finds no tool at
    all and calls every pinned one missing."""
    (store / tool / "versions" / version).mkdir(parents=True)
    if pinned:
        lock = root / "agent_work" / "analyses" / "A_Project" / "contract.lock.yaml"
        lock.write_text(lock.read_text() + f"tools:\n  {tool}:\n    version: {version}\n")


def main():
    print("what counts as a pin")
    root, res = tree()
    out = run(root, res).stdout
    expect("v0.1.1: pinned by A_Project" in out,
           "a listed project's lock pins its image")
    expect("v0.1.2: pinned by A_Project (its frozen folder in the older layout)" in out,
           "a frozen folder in the older layout pins its own image", out)
    expect("v0.1.3: REMOVABLE" in out,
           "a version nothing names is removable", out)

    root, res = tree(release_version="v0.1.3")
    out = run(root, res).stdout
    expect("v0.1.3: pinned by job system (release_image.yaml, in use)" in out,
           "the image an image release runs inside is pinned", out)
    expect("REMOVABLE" not in out,
           "and nothing is removable once every version is named", out)

    print("\nwhen no lock pins a contract (MQ95)")
    root, res = tree()
    for v in ("v0.1.9", "v0.1.12"):
        (res / "contracts" / "versions" / v).mkdir()
    for lock in root.rglob("contract.lock.yaml"):
        lock.write_text("image:\n  name: agent_r\n  version: v0.1.1\n")
    out = run(root, res).stdout
    expect("v0.1.12: pinned by every project (the newest release, which no lock names)" in out,
           "the newest contract release is pinned by every project, read by version number", out)
    expect("v0.1.9: REMOVABLE" in out,
           "and a release no project reads and no Loki copy names is removable", out)

    print("\nwhen an agent names its image in the tree's registry")
    root, res = tree()
    meta = with_tree_registry(root, "v0.1.3")
    out = run(root, res, meta_root=meta).stdout
    expect("v0.1.3: pinned by" in out and "meta (agent_registry.yaml" in out,
           "the entry of an agent that reads no lock counts as a pin", out)
    expect("resource_audit (agent_registry.yaml, agent_r.sif)" in out,
           "and the image each entry names is the one its own image key gives", out)
    expect("v0.1.3: REMOVABLE" not in out,
           "so the version those agents start from is not called removable", out)
    out = run(root, res).stdout
    expect("v0.1.3: REMOVABLE" in out,
           "while a report that reads no such registry calls it removable", out)

    print("\nwhen the tool store is not under the resources folder")
    root, res = tree()
    store = root / "agent_work" / "system" / "tools"
    with_tool_store(root, store)
    out = run(root, res, tools=store).stdout
    expect(f"tools/picard ({store}/picard/versions):" in out,
           "the store named by --tools is where the tool's versions are read", out)
    expect("v2.27.5: pinned by A_Project" in out,
           "and the version that project's lock names reads as pinned", out)
    expect("MISSING: the store holds no such tool" not in out,
           "and no pinned tool reads as missing", out)

    root, res = tree()
    store = root / "agent_work" / "system" / "tools"
    with_tool_store(root, store, pinned=True)
    out = run(root, res).stdout
    expect("MISSING: the store holds no such tool" in out,
           "while reading it under the resources folder calls that tool missing", out)

    print("\nwhen a lock cannot be read")
    root, res = tree(frozen_lock=False)
    r = run(root, res)
    expect(r.returncode == 2, "an unreadable lock is exit status 2", r.stdout)
    expect("REMOVABLE" not in r.stdout,
           "and no version is called removable while one lock is unread", r.stdout)
    expect("NOT MOUNTED: A_Project (its frozen folder in the older layout)" in r.stdout,
           "the frozen folder whose lock is missing is named", r.stdout)

    print("\nwith no frozen folder listed at all")
    root, res = tree(frozen=False)
    out = run(root, res).stdout
    expect("0 of them a frozen folder in the older layout" in out,
           "a projects.yaml with no frozen_originals reads as before", out)
    expect("v0.1.2: REMOVABLE" in out,
           "and the version only a frozen folder pinned is then removable", out)

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("all passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
