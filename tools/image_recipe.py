#!/usr/bin/env python3
"""The copy of an image recipe a project keeps, and what belongs in it.

Every project keeps a copy of each image recipe its agents run, under
`meta_data/image/<image>/`: the `<image>.def` and every file that recipe's `%files`
section installs, copied from the release the project's lock names rather than from
the working folder (MQ95). The copy is tracked in the project, so what built the
image a result was computed in is readable beside that result and recorded in the
project's own history.

Beside each recipe sits `<image>.sif`, a symlink to the built image in that release,
so an apptainer command or a run by hand needs no long path. It names a host path, so
it is ignored rather than tracked, by `image/*/*.sif` in `meta_data/.gitignore`.

The recipes go under `meta_data/` rather than in a worker's folder because a worker
sees its own folder read-write and could otherwise edit the recipe that installs its
deny hook and guard.

    import image_recipe
    image_recipe.install(project)                 # the release the lock names

`tools/check_image_recipe.py` compares each copy with its release at every start, and
`tools/repin_image.py` calls install() in the run that edits the lock, so a lock and
the recipes beside it never name different releases.

    python3 tools/image_recipe.py <project> [--release DIR] [--image NAME ...]
"""
import argparse
import shutil
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project_files import project_file  # noqa: E402

IGNORE_LINE = "image/*/*.sif"


def installed_files(def_file):
    """The files a recipe's `%files` section installs, each relative to the release.

    An apptainer definition names a source and a destination on each line of the
    section, and the source is what the project keeps a copy of.
    """
    out, in_files = [], False
    for line in Path(def_file).read_text().splitlines():
        if line.startswith("%"):
            in_files = line.split()[0] == "%files"
            continue
        if in_files and line.strip() and not line.strip().startswith("#"):
            out.append(line.split()[0])
    return out


def images_of(project):
    """Every image name a project runs: those its registry gives an agent, and the
    one its lock names, which is what an agent with no `image` of its own runs."""
    names = set()
    lock = yaml.safe_load(project_file(project, "contract.lock.yaml").read_text()) or {}
    named = (lock.get("image") or {}).get("name")
    if named:
        names.add(named)
    registry_file = project_file(project, "agent_registry.yaml")
    if registry_file.exists():
        registry = yaml.safe_load(registry_file.read_text()) or {}
        names |= {a["image"] for a in registry.get("agents", []) if a.get("image")}
    return sorted(names)


def release_of(project):
    """The release folder beside the image the project's lock names."""
    lock = yaml.safe_load(project_file(project, "contract.lock.yaml").read_text()) or {}
    path = (lock.get("image") or {}).get("path")
    if not path:
        return None
    return Path(path).parent


def install(project, release=None, images=None, link_to=None):
    """Copy each image recipe into the project and point its `.sif` link at the release.

    `release` is the folder the files are read from, which is where this process can see
    them; `link_to` is the folder the `.sif` link names, which is where they are on the
    host. The two differ when a tool reads a release through a mount of its own, and the
    link is for a person running apptainer on the host, so both default to the release
    the project's lock names.

    Returns a line per recipe saying what was written. A file that the recipe no longer
    installs is dropped from the copy, because `check_image_recipe.py` refuses a copy
    holding anything the release does not have at the same path.
    """
    project = Path(project)
    release = Path(release) if release else release_of(project)
    link_to = Path(link_to) if link_to else release
    if release is None:
        raise ValueError(f"{project} has no image path in its lock, so no release to copy from")
    if not release.is_dir():
        raise ValueError(f"{release} does not exist; release the image version first")
    written = []
    for image in (images if images is not None else images_of(project)):
        recipe = release / f"{image}.def"
        if not recipe.is_file():
            raise ValueError(f"{release} holds no {image}.def")
        folder = project / "meta_data" / "image" / image
        folder.mkdir(parents=True, exist_ok=True)
        wanted = {f"{image}.def", *installed_files(recipe)}
        for name in sorted(wanted):
            destination = folder / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(release / name, destination)
        link = folder / f"{image}.sif"
        for stale in sorted(p for p in folder.rglob("*") if p.is_file() or p.is_symlink()):
            if str(stale.relative_to(folder)) not in wanted and stale != link:
                stale.unlink()
        for empty in sorted((p for p in folder.rglob("*") if p.is_dir()), reverse=True):
            if not any(empty.iterdir()):
                empty.rmdir()
        built = release / f"{image}.sif"
        if link.is_symlink() or link.exists():
            link.unlink()
        if built.exists():
            link.symlink_to(link_to / f"{image}.sif")
        written.append(f"{folder}: {len(wanted)} file(s) from {release.name}"
                       + ("" if built.exists() else f", and {built.name} is not built, so no link"))
    ignore = project / "meta_data" / ".gitignore"
    lines = ignore.read_text().splitlines() if ignore.exists() else []
    if IGNORE_LINE not in lines:
        lines += ["# The link to the built image names a host path, so it is this machine's.",
                  IGNORE_LINE]
        ignore.write_text("\n".join(lines) + "\n")
        written.append(f"{ignore}: {IGNORE_LINE}")
    return written


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", help="the project folder")
    ap.add_argument("--release", help="the image release to copy from; "
                                      "the default is the one the project's lock names")
    ap.add_argument("--image", action="append", metavar="NAME",
                    help="copy only this image's recipe; repeat it for several")
    args = ap.parse_args(argv)
    try:
        for line in install(args.project, args.release, args.image):
            print(line)
    except (ValueError, OSError) as why:
        print(why, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
