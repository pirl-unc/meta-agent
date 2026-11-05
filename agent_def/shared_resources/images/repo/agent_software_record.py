#!/usr/bin/env python3
"""Write /etc/agent_software.yaml: the image's software layer.

The software layer is what determines a computed result: every interpreter and
every package installed for it, each with its version. The harness layer (Claude
Code, the guard, the hook, the managed settings) is not in it, so an image rebuilt
for a harness change has the same record, and the same checksum, as before. The
record is written once, at the end of %post, after the last package is installed;
it carries no time, so two builds from the same sources give identical bytes.
Usage: agent_software_record.py <image name> [output path]; the output path is
for tests, the image writes /etc/agent_software.yaml.

The project lock and each artifact's generated_by.image carry the record's
sha256; the reproducibility verifier compares those (the Analysis Contract,
versioning.md and reproducibility.md).
"""
import json
import shutil
import subprocess
import sys


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def python_packages():
    out = run(["/opt/agent/venv/bin/pip", "freeze", "--all"])
    return sorted(line.strip() for line in out.splitlines() if line.strip())


def node_packages():
    out = run(["npm", "ls", "--prefix", "/opt/agent/node", "--depth=0", "--json"])
    deps = json.loads(out).get("dependencies", {})
    return sorted(f"{name}@{info.get('version', '?')}" for name, info in deps.items())


def r_packages():
    out = run(["Rscript", "-e",
               "ip <- installed.packages()[, c('Package', 'Version')]; "
               "cat(sprintf('%s %s\\n', ip[, 1], ip[, 2]), sep = '')"])
    return sorted(line.strip() for line in out.splitlines() if line.strip())


def main():
    image = sys.argv[1] if len(sys.argv) > 1 else "unknown"
    out = sys.argv[2] if len(sys.argv) > 2 else "/etc/agent_software.yaml"
    lines = [f"image: {image}"]
    lines.append("python: " + run(["/opt/agent/venv/bin/python", "--version"]).split()[1])
    lines.append("python_packages:")
    lines += [f"  - '{p}'" for p in python_packages()]
    lines.append("node: " + run(["node", "--version"]).strip().lstrip("v"))
    lines.append("node_packages:")
    lines += [f"  - '{p}'" for p in node_packages()]
    if shutil.which("Rscript"):
        lines.append("r: " + run(["Rscript", "-e", "cat(as.character(getRversion()))"]).strip())
        lines.append("r_packages:")
        lines += [f"  - '{p}'" for p in r_packages()]
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"{out}: {len(lines)} lines")


if __name__ == "__main__":
    main()
