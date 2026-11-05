#!/usr/bin/env python3
"""Does a project's image recipe match the release its lock names?

    python3 check_image_recipe.py <project> [--stamp FILE]

Each folder under <project>/meta_data/image/ must hold one <image>.def, and every
file in it must equal the same path in the release folder beside the lock's
image.path. A link <image>.sif beside the recipe, where there is one, must point
into that release. The built image must match the lock's sha256. Hashing an image takes
about 30 seconds, so with --stamp the hash is reused while the file's size and
modification time are unchanged. Exits 0 when all match, 1 and a line per fault
when not.
"""
import hashlib
import json
import pathlib
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from project_files import project_file  # noqa: E402


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def image_hash(sif, stamp):
    st = sif.stat()
    key = [str(sif), st.st_size, st.st_mtime_ns]
    if stamp and stamp.exists():
        seen = json.loads(stamp.read_text())
        if seen.get("key") == key:
            return seen["sha256"]
    digest = sha256(sif)
    if stamp:
        stamp.write_text(json.dumps({"key": key, "sha256": digest}))
    return digest


def faults(project, stamp=None):
    image = yaml.safe_load(project_file(project, "contract.lock.yaml").read_text())["image"]
    sif = pathlib.Path(image["path"])
    release = sif.parent
    out = []
    if not sif.exists():
        return [f"the locked image {sif} does not exist"]
    if image_hash(sif, stamp) != image["sha256"]:
        out.append(f"{sif} does not match the lock's sha256")
    recipes = project / "meta_data" / "image"
    folders = sorted(p for p in recipes.iterdir() if p.is_dir()) if recipes.is_dir() else []
    if not folders:
        out.append(f"{recipes} holds no recipe folder")
    for folder in folders:
        if not (folder / f"{folder.name}.def").is_file():
            out.append(f"{folder} has no {folder.name}.def")
        link = folder / f"{folder.name}.sif"
        if link.is_symlink() and link.resolve() != (release / link.name).resolve():
            out.append(f"{link} does not point at release {release.name}")
        elif link.exists() and not link.is_symlink():
            out.append(f"{link} is a built image, not a link to one")
        for copy in sorted(p for p in folder.rglob("*") if p.is_file() and p != link):
            rel = copy.relative_to(folder)
            original = release / rel
            if not original.is_file():
                out.append(f"{copy} is not in release {release.name}")
            elif sha256(copy) != sha256(original):
                out.append(f"{copy} differs from release {release.name}")
    return out


def main(argv):
    stamp = pathlib.Path(argv[argv.index("--stamp") + 1]) if "--stamp" in argv else None
    found = faults(pathlib.Path(argv[0]), stamp)
    for line in found:
        print(line)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
