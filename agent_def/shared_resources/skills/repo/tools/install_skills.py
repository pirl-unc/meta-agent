#!/usr/bin/env python3
"""Install the skills a project has selected from the shared collection.

Usage:
  python3 install_skills.py --lock contract.lock.yaml [--collection /skills] [--into .claude/skills]
  python3 install_skills.py --select update-readme write-commit-message ...
  python3 install_skills.py --lock contract.lock.yaml --check

The project lock names the skills selected for the agent:

  skills:
    selected:
      - write-commit-message
      - scientific-slide-refinement

The collection is the one checkout, `agent_resources/skills/repo`, mounted
read-only (default /skills); it is not versioned or pinned. Each selected skill
becomes <into>/<name>, a symlink to its directory in the collection, so the
selection is visible in the project repository while the content comes from the
mount. `--mode copy` copies instead, for hosts where symlinks cannot be followed.

The links are written for the agent that will use them. When the installer runs
somewhere the collection is mounted at a different path (the project host, or
the Meta-Agent, which sees `agent_resources/skills/repo` rather than `/skills`),
give `--mount-path /skills` and the links point there; they dangle where the
installer runs and resolve inside the agent's container.

Directories under <into> that are not symlinks into the collection are treated
as project-local skills and left alone. A project-local skill may not share a
name with a selected shared skill.

Exit status is non-zero when the mounted path is not the collection, a selected
skill does not exist, or (with --check) the installed set diverges.
"""

import argparse
import filecmp
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skills_common import CATEGORIES, list_skills  # noqa: E402


def read_lock(path):
    text = Path(path).read_text()
    try:
        import yaml
        return yaml.safe_load(text) or {}
    except ImportError:
        return _minimal_yaml(text)


def _minimal_yaml(text):
    """Parse the two-level mapping / list subset used by contract.lock.yaml."""
    root, section, key = {}, None, None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        body = line.strip()
        if indent == 0 and body.endswith(":"):
            section = body[:-1]
            root[section] = {}
        elif indent > 0 and section is not None and body.startswith("- "):
            root[section].setdefault(key, []).append(body[2:].strip().strip("\"'"))
        elif indent > 0 and section is not None and ":" in body:
            key, _, value = body.partition(":")
            key, value = key.strip(), value.strip().strip("\"'")
            root[section][key] = value if value else []
        else:
            raise ValueError(f"cannot parse lock line: {raw!r}")
    return root


def fail(msg):
    print(f"FAIL {msg}")
    raise SystemExit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lock", help="project contract.lock.yaml with a skills: section")
    ap.add_argument("--select", nargs="+", metavar="NAME", help="skill names, instead of a lock")
    ap.add_argument("--collection", default="/skills", help="mounted collection (default /skills)")
    ap.add_argument("--into", default=".claude/skills", help="agent skills directory (default .claude/skills)")
    ap.add_argument("--mount-path", metavar="PATH",
                    help="where the agent will see the collection; links are written relative to it "
                         "(default: the resolved --collection path)")
    ap.add_argument("--mode", choices=["symlink", "copy"], default="symlink")
    ap.add_argument("--check", action="store_true", help="verify only; change nothing")
    args = ap.parse_args()

    if bool(args.lock) == bool(args.select):
        ap.error("give exactly one of --lock or --select")

    collection = Path(args.collection).resolve()
    if not any((collection / c).is_dir() for c in CATEGORIES):
        fail(f"{collection} does not look like a skills collection (no category directory)")
    mount_path = Path(args.mount_path) if args.mount_path else collection
    if not mount_path.is_absolute():
        ap.error("--mount-path must be absolute")

    def link_target(src):
        """The path of a collection skill as the agent will see it."""
        return mount_path / src.resolve().relative_to(collection)

    if args.lock:
        lock = read_lock(args.lock)
        selected = list((lock.get("skills") or {}).get("selected") or [])
        if not selected:
            fail(f"{args.lock} has no skills.selected entries")
    else:
        selected = args.select

    # 1. Every selected skill must exist exactly once.
    available = list_skills(collection)
    missing = [s for s in selected if s not in available]
    if missing:
        fail(f"selected skill(s) not in collection {collection}: {', '.join(missing)}")
    if len(set(selected)) != len(selected):
        fail("skills.selected lists a skill more than once")

    into = Path(args.into)
    into.mkdir(parents=True, exist_ok=True)

    def is_shared(entry):
        """True when <into>/<entry> is a link into the collection as the agent sees it.

        Judged on the link text rather than by resolving it, because links written
        with --mount-path dangle where the installer runs.
        """
        if entry.is_symlink():
            target = Path(os.readlink(entry))
            return target == mount_path or mount_path in target.parents
        return False

    problems, actions = [], []

    # 3. Remove shared installs that are no longer selected; never touch project-local dirs.
    for entry in sorted(into.iterdir()):
        if is_shared(entry) and entry.name not in selected:
            actions.append(("remove", entry, None))

    # 4. Install each selected skill.
    for name in selected:
        src = available[name]
        dst = into / name
        if dst.exists() or dst.is_symlink():
            if dst.is_symlink():
                if Path(os.readlink(dst)) == link_target(src):
                    continue  # already correct
                if is_shared(dst):
                    actions.append(("relink", dst, src))
                    continue
                problems.append(f"{dst} is a symlink outside the collection; refusing to replace it")
            elif args.mode == "copy" and dst.is_dir():
                cmp = filecmp.dircmp(src, dst)
                if not (cmp.left_only or cmp.right_only or cmp.diff_files or cmp.funny_files):
                    continue
                actions.append(("recopy", dst, src))
            else:
                problems.append(f"{dst} exists as a project-local directory but {name} is a selected shared skill")
        else:
            actions.append((args.mode, dst, src))

    for problem in problems:
        print(f"FAIL {problem}")
    if problems:
        raise SystemExit(1)

    if args.check:
        for what, dst, src in actions:
            print(f"DIFF {what:7s} {dst}" + (f" <- {src}" if src else ""))
        if actions:
            fail(f"{len(actions)} change(s) needed to match the lock")
        print(f"PASS {len(selected)} skill(s) installed in {into} from {collection}")
        return

    for what, dst, src in actions:
        if what in ("remove", "relink", "recopy"):
            if dst.is_symlink() or dst.is_file():
                dst.unlink()
            else:
                shutil.rmtree(dst)
        if what in ("symlink", "relink"):
            dst.symlink_to(link_target(src), target_is_directory=True)
        elif what in ("copy", "recopy"):
            shutil.copytree(src, dst)
        print(f"{what.upper():7s} {dst}" + (f" <- {src}" if src else ""))

    print(f"PASS {len(selected)} skill(s) installed in {into} from {collection}"
          + (f" (links point at {mount_path})" if mount_path != collection else ""))


if __name__ == "__main__":
    main()
