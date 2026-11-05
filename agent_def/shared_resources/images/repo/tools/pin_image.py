#!/usr/bin/env python3
"""Pin a built image in a project's contract.lock.yaml.

Reads the image's identity (name, version) from the .sif's /etc/agent_image.yaml,
computes the file's sha256, and writes the `image:` block of the lock:

    image:
      name: agent_r
      version: v0.1.0
      file: agent_r.sif
      sha256: <64 hex>
      path: /host/path/images/versions/v0.1.0/agent_r.sif
      software_sha256: <64 hex>

`software_sha256` is the checksum of the image's software record,
/etc/agent_software.yaml, read from the copy the build leaves beside the .sif
(<image>.software.yaml) or, where apptainer can open the image, from inside it.
An image built before the record existed gets no software_sha256, and the tool
says so.

Usage: pin_image.py <versions/vX.Y.Z/image.sif> <project>/contract.lock.yaml [--path HOST_PATH]
Where apptainer can open the image (the host) the identity is read from inside it;
elsewhere (the Meta-Agent container) from the worktree's VERSION file. --path records
the path the run command uses, when it differs from the .sif's location here.
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

import yaml


def image_identity(sif):
    """name and version: from /etc/agent_image.yaml inside the image where apptainer
    can open it; otherwise from the worktree the image was built in (its VERSION
    file and the .sif's name), which is what the build stamped into the image."""
    if shutil.which("apptainer"):
        out = subprocess.run(
            ["apptainer", "exec", str(sif), "cat", "/etc/agent_image.yaml"],
            check=True, capture_output=True, text=True,
        ).stdout
        return yaml.safe_load(out)
    version_file = sif.parent / "VERSION"
    if not version_file.exists():
        sys.exit(f"no apptainer on PATH and no {version_file} beside the image; run on the host")
    print(f"note: no apptainer here; identity from {version_file} and the file name", file=sys.stderr)
    return {"name": sif.stem, "version": version_file.read_text().strip()}


def software_record(sif):
    """The bytes of /etc/agent_software.yaml, from the copy beside the image or from
    inside it; None for an image built before the record existed."""
    beside = sif.with_name(sif.stem + ".software.yaml")
    if beside.exists():
        return beside.read_bytes()
    if shutil.which("apptainer"):
        r = subprocess.run(["apptainer", "exec", str(sif), "cat", "/etc/agent_software.yaml"],
                           capture_output=True)
        if r.returncode == 0:
            beside.write_bytes(r.stdout)
            return r.stdout
    return None


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sif")
    ap.add_argument("lock")
    ap.add_argument("--path", help="host path to record; default: the .sif's absolute path")
    args = ap.parse_args()

    sif = Path(args.sif).resolve()
    lock_path = Path(args.lock)
    identity = image_identity(sif)
    lock = yaml.safe_load(lock_path.read_text()) or {}
    lock["image"] = {
        "name": identity["name"],
        "version": "v" + str(identity["version"]).lstrip("v"),
        "file": sif.name,
        "sha256": sha256_of(sif),
        "path": args.path or str(sif),
    }
    record = software_record(sif)
    if record is None:
        print(f"note: {sif.name} has no software record; the lock pins the image without "
              "software_sha256, and the reproducibility verifier relies on its rerun alone",
              file=sys.stderr)
    else:
        lock["image"]["software_sha256"] = hashlib.sha256(record).hexdigest()
    lock_path.write_text(yaml.safe_dump(lock, sort_keys=False, default_flow_style=False))
    print(f"{lock_path}: image {identity['name']} {identity['version']} ({sif.name})"
          + ("" if record is None else f", software {lock['image']['software_sha256'][:12]}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
