#!/usr/bin/env python3
"""Point every path a start reads at this machine's tree, after the tree has moved.

When the tree is moved, by the user or by the people who run the filesystem, every
file that writes a host path in full still names where the tree was: this machine's
config, each project's registry and lock, the job system's site and mirror files, and
the scripts the user runs on the host. An agent then fails at container creation with
Apptainer's own message about a missing bind source, and the broker stops taking jobs.

This reads where it sits, which is the one thing a move cannot leave stale, and
repairs every path it can prove: a path that does not exist, whose leading part
replaced by this tree's own gives a path that does. It changes nothing it cannot
prove, and it leaves the container paths an agent reads its world through alone.

    python3 tools/repoint_after_a_move.py              # report, change nothing
    python3 tools/repoint_after_a_move.py --rewrite    # repair what it can prove
    python3 tools/repoint_after_a_move.py --unplaced    # also list what it cannot place

RUN IT ON THE HOST, not inside an agent's container: a container sees only its own
binds, so from inside one nearly every path of every other agent reads as missing.
AGENT_WORK_TREE names a tree other than this file's own, which is how the test beside
this file runs against a fixture.

A released copy of the job system is read-only on purpose, so a stale `site.yaml`
inside `versions/` is reported with the one command that installs the repaired one.

Exit status 1 when anything is still stale, which with --rewrite means anything it
could not place.
"""
import argparse
import os
import pathlib
import re
import sys

TREE = pathlib.Path(os.environ.get("AGENT_WORK_TREE")
                    or pathlib.Path(__file__).resolve().parents[2])

# An absolute path as it appears in YAML, in a comment or in a shell line. The path
# has to start the word: without that, the tail of `$tmp/system/homes` reads as a path
# of its own and is repaired to a folder that has nothing to do with it, and so
# does the tail of `~/agent_work/meta`, which names a folder on another machine.
TOKEN = re.compile(r"(?<![\w$}~./+-])/[A-Za-z0-9_][A-Za-z0-9_./+-]*")
# A registry row writes two paths: `from:` is a host path, `at:` is where the agent
# sees it, which is a container path and need not exist here. A row that binds
# something at its own host path writes the same path twice, and then both move.
ROW = re.compile(r"\{\s*at:\s*(?P<at>[^,}]+?)\s*,\s*from:\s*(?P<from>[^,}]+?)\s*(?:,|\})")


def files_of(tree):
    """Every file whose host paths a start, a job or a host command reads."""
    jobs = tree / "meta/agent_def/shared_resources/jobs"
    out = [tree / "system/config.yaml", tree / "meta/agent_registry.yaml",
           tree / "meta/docs/components.yaml"]
    out += sorted(tree.glob("analyses/*/meta_data/agent_registry.yaml"))
    out += sorted(tree.glob("analyses/*/agent_registry.yaml"))
    out += sorted(tree.glob("analyses/*/meta_data/contract.lock.yaml"))
    out += [jobs / n for n in ("repo/site.yaml", "repo/mirror.yaml", "repo/notify.yaml",
                               "mirror.yaml", "notify.yaml", "allocations.yaml")]
    out += sorted(jobs.glob("versions/v*/site.yaml"))
    out += sorted(tree.glob("meta/tools/*.sh"))
    out += sorted(tree.glob("meta/staged/*.sh"))
    out += sorted(tree.glob("meta/staged/*.sbatch"))
    out += sorted(tree.glob("meta/staged/tools/*.sbatch"))
    out += sorted(tree.glob("meta/staged/tools/*/*.sh"))
    return [p for p in out if p.is_file()]


def bases(tree):
    """This tree and each folder above it, longest first: what a repair may start at."""
    return [str(tree)] + [str(p) for p in tree.parents if str(p) != "/"]


def inside_a_folder_that_exists(token):
    """Whether what is missing from `token` is content inside a folder that is there.

    A move takes a whole tree somewhere else, so the part of the path that went
    missing starts at the top: `/proj/bgvincentlab/...` is gone from `/proj` down. A
    path whose missing part starts deep inside a folder that is still there lost its
    content rather than its location, and repointing it would send it somewhere that
    holds something else: an archived copy of a project is not the live project.
    """
    parts = token.strip("/").split("/")
    for i in range(len(parts) - 1, 0, -1):
        if pathlib.Path("/" + "/".join(parts[:i])).exists():
            return i > 2
    return False


def repair(token, tree):
    """The path this tree gives for `token`, or None when it cannot be placed.

    A move replaces some leading part of a path. The part that is kept is the longest
    trailing part that exists under this tree or under a folder above it, so the
    repair is proved by the filesystem rather than guessed from the words.
    """
    if inside_a_folder_that_exists(token):
        return None
    parts = token.strip("/").split("/")
    for i in range(1, len(parts)):          # drop one more leading segment each time
        suffix = "/".join(parts[i:])
        for base in bases(tree):
            candidate = f"{base}/{suffix}"
            if candidate == token or not pathlib.Path(candidate).exists():
                continue
            # One kept segment proves nothing: every tree has a `tools` and an
            # `inbox` somewhere. The tree's own path is the exception, because a
            # root is written as one name.
            if len(parts) - i >= 2 or candidate == str(tree):
                return candidate
    return None


def host_tokens(path, text):
    """Every token in `text` that names a host path, with the registry rows read."""
    if path.name == "agent_registry.yaml":
        found = []
        for row in ROW.finditer(text):
            at, frm = row.group("at").strip('"\' '), row.group("from").strip('"\' ')
            found += [frm] + ([at] if at == frm else [])
        return [t for t in found if t.startswith("/")]
    return TOKEN.findall(text)


def look(path, tree):
    """What this file needs: {token: repaired}, and the tokens it cannot place."""
    text = path.read_text(errors="replace")
    needed, unplaced = {}, []
    for token in dict.fromkeys(host_tokens(path, text)):
        if "{" in token or pathlib.Path(token).exists():
            continue
        fixed = repair(token, tree)
        if fixed:
            needed[token] = fixed
        else:
            unplaced.append(token)
    return needed, unplaced


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rewrite", action="store_true",
                    help="write the repairs; without it nothing is changed")
    ap.add_argument("--unplaced", action="store_true",
                    help="also list the paths it cannot place")
    args = ap.parse_args()

    stale = read_only = unplaced_total = 0
    for path in files_of(TREE):
        needed, unplaced = look(path, TREE)
        rel = path.relative_to(TREE)
        unplaced_total += len(unplaced)
        if needed:
            stale += len(needed)
            writable = os.access(path, os.W_OK)
            print(f"\n{rel}: {len(needed)} path(s) naming somewhere else")
            for token, fixed in needed.items():
                print(f"   {token}\n     -> {fixed}")
            if not writable:
                read_only += 1
                if "/jobs/versions/" in str(path):
                    print("   a released copy, read-only on purpose. Install the "
                          "repaired source copy over it:")
                    print(f"     cp {TREE}/meta/agent_def/shared_resources/jobs/repo/"
                          f"{path.name} {path}")
                else:
                    print("   read-only from here; run this on the host")
            elif args.rewrite:
                text = path.read_text()
                for token, fixed in needed.items():
                    text = text.replace(token, fixed)
                path.write_text(text)
                print("   rewritten")
        if unplaced and args.unplaced:
            print(f"\n{rel}: {len(unplaced)} path(s) it cannot place")
            for token in unplaced:
                print(f"   {token}")

    print(f"\n{stale} path(s) named somewhere else, in a tree at {TREE}")
    if unplaced_total and not args.unplaced:
        print(f"{unplaced_total} path(s) could not be placed; --unplaced lists them")
    if stale and not args.rewrite:
        print("nothing was changed; --rewrite writes the repairs")
    return 1 if (stale and not args.rewrite) or read_only else 0


if __name__ == "__main__":
    sys.exit(main())
