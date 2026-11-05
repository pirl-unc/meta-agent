#!/usr/bin/env python3
"""What it pins: an image and a recipe that disagree stop a start, and a matching
pair does not. Run with `python3 test_check_image_recipe.py`."""
import hashlib
import pathlib
import tempfile

import yaml

import check_image_recipe as c


def build(root):
    release = root / "versions" / "v1"
    (release / "pins").mkdir(parents=True)
    (release / "agent_r.def").write_text("recipe\n")
    (release / "pins" / "r.txt").write_text("pkg==1\n")
    sif = release / "agent_r.sif"
    sif.write_bytes(b"image")
    project = root / "project"
    recipe = project / "meta_data" / "image" / "agent_r"
    (recipe / "pins").mkdir(parents=True)
    (recipe / "agent_r.def").write_text("recipe\n")
    (recipe / "pins" / "r.txt").write_text("pkg==1\n")
    lock = {"image": {"path": str(sif), "sha256": hashlib.sha256(b"image").hexdigest()}}
    (project / "meta_data" / "contract.lock.yaml").write_text(yaml.safe_dump(lock))
    return project, sif, recipe


def lock_points_elsewhere(project):
    f = project / "meta_data" / "contract.lock.yaml"
    lock = yaml.safe_load(f.read_text())
    lock["image"]["path"] += ".absent"
    f.write_text(yaml.safe_dump(lock))


def case(name, change, expect):
    with tempfile.TemporaryDirectory() as d:
        project, sif, recipe = build(pathlib.Path(d))
        change(project, sif, recipe)
        found = c.faults(project)
        ok = (not found) if expect is None else any(expect in f for f in found)
        print(("ok  " if ok else "FAIL"), name, found if not ok else "")
        return ok


def stamp_reused():
    with tempfile.TemporaryDirectory() as d:
        project, sif, _ = build(pathlib.Path(d))
        stamp = pathlib.Path(d) / "stamp.json"
        first = c.faults(project, stamp)
        real = c.sha256
        hashed = []
        c.sha256 = lambda p: (hashed.append(str(p)), real(p))[1]
        try:
            second = c.faults(project, stamp)
        finally:
            c.sha256 = real
        ok = first == [] and second == [] and not any(p.endswith(".sif") for p in hashed)
        print(("ok  " if ok else "FAIL"), "an unchanged image is not hashed twice")
        return ok


results = [
    case("a matching pair passes", lambda p, s, r: None, None),
    case("an edited recipe is refused", lambda p, s, r: (r / "agent_r.def").write_text("edited\n"), "differs from release"),
    case("an edited pin file is refused", lambda p, s, r: (r / "pins" / "r.txt").write_text("pkg==2\n"), "differs from release"),
    case("an extra file is refused", lambda p, s, r: (r / "extra.sh").write_text("x\n"), "not in release"),
    case("a swapped image is refused", lambda p, s, r: s.write_bytes(b"other"), "does not match"),
    case("a locked image that is absent is refused", lambda p, s, r: lock_points_elsewhere(p), "does not exist"),
    case("a folder with no def is refused", lambda p, s, r: (r / "agent_r.def").rename(r / "renamed.txt"), "has no agent_r.def"),
    case("a link to the locked release passes", lambda p, s, r: (r / "agent_r.sif").symlink_to(s), None),
    case("a link to another release is refused", lambda p, s, r: (r / "agent_r.sif").symlink_to("/other/v9/agent_r.sif"), "does not point at release"),
    case("a built image copied in is refused", lambda p, s, r: (r / "agent_r.sif").write_bytes(b"image"), "is a built image"),
    stamp_reused(),
]
raise SystemExit(0 if all(results) else 1)
