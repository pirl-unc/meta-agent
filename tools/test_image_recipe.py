#!/usr/bin/env python3
"""What it pins: a project's recipe copy holds the `.def` and the files its `%files`
section installs and nothing else, its `.sif` link points into the release the lock
names, and what install() writes is what check_image_recipe.py accepts. Run with
`python3 test_image_recipe.py`."""
import hashlib
import pathlib
import tempfile

import yaml

import check_image_recipe
import image_recipe

RECIPE = """\
Bootstrap: docker
From: debian:12

%files
    agent_layer.sh /opt/agent/agent_layer.sh
    # a comment inside the section
    pins/r.txt /opt/agent/requirements.txt

%post
    echo not a file
"""


def build(root, images=("agent_r",)):
    release = root / "versions" / "v1"
    (release / "pins").mkdir(parents=True)
    (release / "agent_layer.sh").write_text("layer\n")
    (release / "pins" / "r.txt").write_text("pkg==1\n")
    for image in images:
        (release / f"{image}.def").write_text(RECIPE)
        (release / f"{image}.sif").write_bytes(f"image {image}".encode())
    project = root / "project"
    (project / "meta_data").mkdir(parents=True)
    sif = release / "agent_r.sif"
    lock = {"image": {"name": "agent_r", "file": "agent_r.sif", "path": str(sif),
                      "sha256": hashlib.sha256(sif.read_bytes()).hexdigest()}}
    (project / "meta_data" / "contract.lock.yaml").write_text(yaml.safe_dump(lock))
    registry = {"agents": [{"name": "analysis"}, {"name": "manager", "image": "agent_base"}]}
    (project / "meta_data" / "agent_registry.yaml").write_text(yaml.safe_dump(registry))
    return project, release


def report(name, ok, why=""):
    print(("ok  " if ok else "FAIL"), name, why if not ok else "")
    return ok


def files_named():
    with tempfile.TemporaryDirectory() as d:
        project, release = build(pathlib.Path(d))
        named = image_recipe.installed_files(release / "agent_r.def")
        return report("%files gives the sources and not the destinations or the %post lines",
                      named == ["agent_layer.sh", "pins/r.txt"], named)


def images_from_lock_and_registry():
    with tempfile.TemporaryDirectory() as d:
        project, _ = build(pathlib.Path(d))
        found = image_recipe.images_of(project)
        return report("the images are the lock's and every one the registry names",
                      found == ["agent_base", "agent_r"], found)


def copy_matches_the_release():
    with tempfile.TemporaryDirectory() as d:
        project, release = build(pathlib.Path(d), images=("agent_r", "agent_base"))
        image_recipe.install(project)
        folder = project / "meta_data" / "image" / "agent_r"
        held = sorted(str(p.relative_to(folder)) for p in folder.rglob("*") if not p.is_dir())
        ok = held == ["agent_layer.sh", "agent_r.def", "agent_r.sif", "pins/r.txt"]
        ok = ok and (folder / "agent_r.sif").resolve() == (release / "agent_r.sif").resolve()
        ok = ok and not check_image_recipe.faults(project)
        return report("the copy holds the recipe, its files and the link, and the check passes",
                      ok, (held, check_image_recipe.faults(project)))


def stale_file_goes():
    with tempfile.TemporaryDirectory() as d:
        project, release = build(pathlib.Path(d), images=("agent_r", "agent_base"))
        image_recipe.install(project)
        folder = project / "meta_data" / "image" / "agent_r"
        (folder / "dropped.sh").write_text("from an older release\n")
        (folder / "old").mkdir()
        (folder / "old" / "gone.txt").write_text("x\n")
        image_recipe.install(project)
        ok = (not (folder / "dropped.sh").exists() and not (folder / "old").exists()
              and not check_image_recipe.faults(project))
        return report("a file the recipe no longer installs is removed, so the check passes",
                      ok, check_image_recipe.faults(project))


def link_follows_a_repin():
    with tempfile.TemporaryDirectory() as d:
        root = pathlib.Path(d)
        project, release = build(root, images=("agent_r", "agent_base"))
        image_recipe.install(project)
        later = root / "versions" / "v2"
        (later / "pins").mkdir(parents=True)
        for name in ("agent_layer.sh", "pins/r.txt", "agent_r.def", "agent_base.def"):
            (later / name).write_text((release / name).read_text() + "# v2\n")
        (later / "agent_r.sif").write_bytes(b"image v2")
        (later / "agent_base.sif").write_bytes(b"base v2")
        lock_file = project / "meta_data" / "contract.lock.yaml"
        lock = yaml.safe_load(lock_file.read_text())
        lock["image"]["path"] = str(later / "agent_r.sif")
        lock["image"]["sha256"] = hashlib.sha256(b"image v2").hexdigest()
        lock_file.write_text(yaml.safe_dump(lock))
        image_recipe.install(project)
        folder = project / "meta_data" / "image" / "agent_r"
        ok = ((folder / "agent_r.sif").resolve() == (later / "agent_r.sif").resolve()
              and not check_image_recipe.faults(project))
        return report("a copy taken again after a repin names the new release",
                      ok, check_image_recipe.faults(project))


def unbuilt_image_gets_no_link():
    with tempfile.TemporaryDirectory() as d:
        project, release = build(pathlib.Path(d), images=("agent_r", "agent_base"))
        (release / "agent_base.sif").unlink()
        lines = image_recipe.install(project)
        folder = project / "meta_data" / "image" / "agent_base"
        ok = (not (folder / "agent_base.sif").exists()
              and any("not built" in line for line in lines)
              and not check_image_recipe.faults(project))
        return report("an image nobody built leaves the recipe with no link", ok, lines)


def ignore_line_written_once():
    with tempfile.TemporaryDirectory() as d:
        project, _ = build(pathlib.Path(d), images=("agent_r", "agent_base"))
        image_recipe.install(project)
        first = (project / "meta_data" / ".gitignore").read_text()
        image_recipe.install(project)
        second = (project / "meta_data" / ".gitignore").read_text()
        ok = first == second and first.count(image_recipe.IGNORE_LINE) == 1
        return report("the ignore line for the link is written once", ok, second)


def missing_recipe_refused():
    with tempfile.TemporaryDirectory() as d:
        project, release = build(pathlib.Path(d))
        (release / "agent_r.def").unlink()
        try:
            image_recipe.install(project, images=["agent_r"])
        except ValueError as why:
            return report("a release with no recipe for an image is refused",
                          "holds no agent_r.def" in str(why), why)
        return report("a release with no recipe for an image is refused", False, "it wrote one")


results = [
    files_named(),
    images_from_lock_and_registry(),
    copy_matches_the_release(),
    stale_file_goes(),
    link_follows_a_repin(),
    unbuilt_image_gets_no_link(),
    ignore_line_written_once(),
    missing_recipe_refused(),
]
raise SystemExit(0 if all(results) else 1)
