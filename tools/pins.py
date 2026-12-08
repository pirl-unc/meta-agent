#!/usr/bin/env python3
"""Which shared-resource versions do the projects pin, and which may go?

Reads docs/projects.yaml and every listed project's contract.lock.yaml, then
lists each resource's versions under versions/ with the projects that pin
them. A version is reported removable only when every listed project's lock
was readable in this session and none pins it. If any project is not mounted,
nothing is removable: an unmounted project is not an unused one.

The contract is pinned by no lock (MQ95): every project reads the newest release, which
is therefore counted as pinned by all of them, and an older one is removable unless a
Loki copy's lock names it.

Images are also pinned outside the locks: an agent that reads no project lock
names its version in its run command, in a setup's DSB_README.md or in a run
script beside it. image_names.py finds every such mention, in either form, and
each counts as a pin, named by the setup and the file. A version an agent still
starts from is therefore never reported removable.

The folder a project had before it moved into the one-folder-per-agent tree is
frozen, not archived: `frozen_originals` in docs/projects.yaml lists those, and each
one's lock counts as a pin here, because a frozen project must still reproduce. Every
other tool reads `projects`, which names the folder each project runs in today, and
does not see a frozen one at all.

The release of an image runs Git inside an image the job system names by checksum
(release_image.yaml), so that version counts as a pin too: removing it stops every
later release.

The skills collection is one checkout that nothing pins (D-39); it has no versions
to count.

Each tool in the shared store is its own versioned resource (D-132), so the store
contributes one resource per tool, `tools/<tool>`, read from the locks' `tools`
section (contract 0.1.49). A tool a lock names but the store does not hold is
reported as missing, as a missing pinned contract or image is. The store is not
inside the shared resources folder: it lives at `system/tools` in the tree, so
`--tools` names it and the default looks there before falling back to
`<resources>/tools`, which is where it was before the move. Read from the wrong
place it holds no tool at all, and every pinned tool reads as missing.

An agent of the one-folder-per-agent tree names its image version in its registry
entry instead of a run command, and `--meta-root` says where that registry is.

Usage: pins.py [--projects docs/projects.yaml] [--resources /managed/agent_resources]
                [--tools <tree>/system/tools] [--meta-root <tree>/meta]
Exit status 2 when a listed project is unreadable.
"""
import argparse
import re
import sys
from pathlib import Path

import yaml
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from work_area import read_yaml  # noqa: E402  '{root}' filled from system/config.yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import image_names  # noqa: E402
from project_files import project_file  # noqa: E402
from locks import LOKI_COPIES, loki_copy_locks, newest_release  # noqa: E402

RESOURCES = {
    "contract": "contracts",
    "image": "images",
    "software/agent_analysis_r": "agent_analysis_r",
    "software/agent_analysis_py": "agent_analysis_py",
    "software/agent_analysis_sh": "agent_analysis_sh",
}


def lock_entry(lock, key):
    """The lock's entry for a resource key; "software/<name>" is nested under software."""
    entry = lock
    for part in key.split("/"):
        entry = (entry or {}).get(part)
    return entry or {}



DEFAULT_RESOURCES = "/managed/agent_resources"


def tool_store(named, layout_roots, resources):
    """Where the shared tool store is: named by --tools, or system/tools in a layout
    root, or tools/ under the shared resources folder, which is where it was before it
    moved into the tree. The first that exists wins, and the last is returned when none
    does, so the report names a path rather than failing.

    `layout_roots` is empty when the caller named a resources folder of its own, so a
    run against a tree built for a test reads that tree's store and never this host's.
    """
    candidates = ([Path(named)] if named else
                  [Path(r) / "system" / "tools" for r in layout_roots])
    fallback = Path(resources) / "tools"
    for c in candidates:
        if c.is_dir():
            return c
    return fallback


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--projects", default=str(Path(__file__).resolve().parents[1] / "docs/projects.yaml"))
    ap.add_argument("--resources", default=None,
                    help=f"the shared resources folder; the default is {DEFAULT_RESOURCES}")
    ap.add_argument("--meta-root", default=None,
                    help="this agent's own folder, which holds the tree's agent_registry.yaml; "
                         "the default is the folder this tool is in")
    ap.add_argument("--tools", default=None,
                    help="the shared tool store; the default is system/tools in the "
                         "first layout root, or tools/ under --resources when that is absent")
    args = ap.parse_args()

    listed = read_yaml(args.projects)
    projects = listed["projects"]
    frozen = listed.get("frozen_originals") or []
    resources = dict(RESOURCES)
    components_file = Path(__file__).resolve().parents[1] / "docs/components.yaml"
    components = ((yaml.safe_load(components_file.read_text()) or {})
                  if components_file.exists() else {})
    # A named resources folder keeps the store under it: a test builds its own tree and
    # must not read this host's.
    roots = [] if args.resources else (components.get("layout_roots") or [])
    args.resources = args.resources or DEFAULT_RESOURCES
    store = tool_store(args.tools, roots, Path(args.resources))
    if store.is_dir():
        for d in sorted(store.iterdir()):
            if (d / "versions").is_dir():
                resources[f"tools/{d.name}"] = f"tools/{d.name}"
    pins = {key: {} for key in resources}
    unreadable = []
    runs = [Path(r) / "adversarial_runs" for r in (components.get("layout_roots") or [])]
    locks = ([(p["name"], project_file(p["mount"], "contract.lock.yaml")) for p in projects]
             + [(f"{f['name']} (its frozen folder in the older layout)",
                 project_file(f["mount"], "contract.lock.yaml")) for f in frozen]
             + loki_copy_locks(LOKI_COPIES, *runs))
    for name, lock_path in locks:
        try:
            lock = yaml.safe_load(lock_path.read_text()) or {}
        except OSError:
            unreadable.append(name)
            continue
        # A tool this lock pins that the store does not hold is still a pin to report.
        for tool in (lock.get("tools") or {}):
            key = f"tools/{tool}"
            resources.setdefault(key, f"tools/{tool}")
            pins.setdefault(key, {})
        for key in list(resources):
            version = lock_entry(lock, key).get("version")
            if version:
                pins[key].setdefault(str(version), []).append(name)

    # Nothing pins the contract (MQ95): every project reads the newest release, so that
    # one release is pinned by all of them at once and the rest are held only by a Loki
    # copy's lock, which records what an adversarial run was audited against.
    newest = newest_release(Path(args.resources) / "contracts" / "versions")
    if newest is not None:
        pins["contract"].setdefault(newest.name, []).append(
            "every project (the newest release, which no lock names)")

    # Run commands that name an image version: every setup's, every project's, in
    # either form and in a run script as well as a DSB_README.md (image_names.py).
    setups = {Path(__file__).resolve().parents[1]: "Meta-Agent"}
    components = Path(__file__).resolve().parents[1] / "docs/components.yaml"
    if components.exists():
        for c in (yaml.safe_load(components.read_text()) or {}).get("components", []):
            setup = c.get("setup")
            if setup and setup != "projects":
                setups.setdefault((Path("/managed") / setup).resolve(), c.get("name", setup))
    for project in projects:
        setups.setdefault(Path(project["mount"]), project["name"])
    for setup, name in setups.items():
        for path in image_names.files_naming_a_version(setup):
            named = image_names.mentions(path.read_text())
            for sif, version in named.items():
                where = path.name if len(named) == 1 else f"{path.name}, {sif}"
                pins["image"].setdefault(version, []).append(f"{name} ({where})")
    # An agent of the tree that reads no project lock names its image in its registry
    # entry rather than in a run command, and its folder holds neither of the files the
    # scan above reads (image_names.py).
    for path in image_names.registry_files(args.meta_root or Path(__file__).resolve().parents[1]):
        for agent, (sif, version) in image_names.registry_mentions(path.read_text()).items():
            pins["image"].setdefault(version, []).append(f"{agent} ({path.name}, {sif})")

    # The job system's mirror runs Git inside an image it names (mirror.yaml, gitignored,
    # beside the policy); removing that image silently stops the mirror.
    # The copy in use is in the jobs folder; the next release installs the source
    # folder's, which is repo/ since the fold of the nested repositories (D-105, MQ96).
    for label, mirror in (("in use", Path(args.resources) / "jobs" / "mirror.yaml"),
                          ("next release", Path(args.resources) / "jobs" / "repo" / "mirror.yaml")):
        if mirror.exists():
            m = re.search(r"images/versions/(v[0-9][0-9.]*)/", (yaml.safe_load(mirror.read_text()) or {}).get("image") or "")
            if m:
                pins["image"].setdefault(m.group(1), []).append(f"job system (mirror.yaml, {label})")

    # The release of an image runs its Git inside an image named by checksum in
    # release_image.yaml, read from the released job system, never from code under
    # review (D-105). A version only the release names is still pinned.
    for label, pin in (("in use", Path(args.resources) / "jobs" / "versions" / "current" / "release_image.yaml"),
                       ("next release", Path(args.resources) / "jobs" / "repo" / "release_image.yaml")):
        if pin.exists():
            version = (yaml.safe_load(pin.read_text()) or {}).get("version")
            if version:
                pins["image"].setdefault(str(version), []).append(
                    f"job system (release_image.yaml, {label})")

    # The job system's registry names an image version for each agent that has no project
    # lock (image_version in site.yaml): the released copy is what the broker runs today,
    # and the source folder's is what the next release will run (D-103, D-105).
    for label, site in (("released", Path(args.resources) / "jobs" / "versions" / "current" / "site.yaml"),
                        ("next release", Path(args.resources) / "jobs" / "repo" / "site.yaml")):
        if site.exists():
            for agent, entry in ((yaml.safe_load(site.read_text()) or {}).get("agents") or {}).items():
                if entry.get("image_version"):
                    pins["image"].setdefault(str(entry["image_version"]), []).append(f"{agent} (job system, {label})")

    print(f"{len(projects)} project(s) listed, "
          f"{len(projects) + len(frozen) - len(unreadable)} of "
          f"{len(projects) + len(frozen)} lock(s) readable, "
          f"{len(frozen)} of them a frozen folder in the older layout.")
    for name in unreadable:
        print(f"  NOT MOUNTED: {name}")

    for key, directory in resources.items():
        # Every resource but the tools sits under --resources; the tool store moved out
        # of that folder, so a tools/<tool> key is resolved under the store itself.
        base = store.parent if key.startswith("tools/") else Path(args.resources)
        versions_dir = base / directory / "versions"
        if not versions_dir.is_dir():
            if key.startswith("software/") and not versions_dir.parent.is_dir():
                continue  # a shared software repository not yet set up on this host
            print(f"\n{key}: {versions_dir} not present")
            for v, by in pins[key].items():
                print(f"  {v}: pinned by {', '.join(by)} but MISSING: the store holds no such tool")
            continue
        print(f"\n{key} ({versions_dir}):")
        for v in sorted(p.name for p in versions_dir.iterdir() if p.is_dir()):
            by = pins[key].get(v, [])
            if by:
                state = "pinned by " + ", ".join(by)
            elif unreadable:
                state = "unpinned by the mounted projects; NOT removable while a project is unmounted"
            else:
                state = "REMOVABLE: no listed project pins it"
            print(f"  {v}: {state}")
        for v, by in pins[key].items():
            if not (versions_dir / v).is_dir():
                print(f"  {v}: pinned by {', '.join(by)} but MISSING under versions/")

    return 2 if unreadable else 0


if __name__ == "__main__":
    sys.exit(main())
