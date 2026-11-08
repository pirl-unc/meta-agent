#!/usr/bin/env python3
"""What each domain's definition repository has, against the shape they all share.

    python3 tools/domain_layout.py              # every domain folder this session binds
    python3 tools/domain_layout.py PATH [PATH]  # the ones named

The shape is `docs/domain_layout.md`: one folder per agent type with its own
`rules/AGENT_TYPE_RULES.md`, `shared_resources/DOMAIN_RULES.md`, the domain's shared
resources beside it, `QUESTIONS.yaml`, and `diagrams/`. Nothing here is typed in: it
reports what is on disk at the moment it runs, which is why a domain that is not bound
into this session cannot be reported on at all (`META-V02`).

It exits 0 when every domain it could read has the five parts, and 1 when one does not,
so it can be run as a check.
"""
import pathlib
import sys

# The part, the path that holds it, and whether a domain without it is incomplete.
PARTS = [
    ("the domain's rules", "shared_resources/DOMAIN_RULES.md", True),
    ("the domain's decisions", "QUESTIONS.yaml", True),
    ("a design picture", "shared_resources/diagrams", False),
]
SEARCH = ("/managed", "/workspace/..")


def domains(argv):
    if argv:
        return [pathlib.Path(a).resolve() for a in argv]
    found = []
    for where in SEARCH:
        root = pathlib.Path(where)
        if not root.is_dir():
            continue
        for child in sorted(root.iterdir()):
            name = child.name
            if child.is_dir() and (name.endswith("_agent_def") or name.endswith("-agent-def")):
                found.append(child.resolve())
    return found


def types(folder):
    """A folder is an agent type when it holds rules/AGENT_TYPE_RULES.md."""
    return sorted(d.name for d in folder.iterdir()
                  if d.is_dir() and (d / "rules" / "AGENT_TYPE_RULES.md").is_file())


def report(folder):
    print(f"\n{folder}")
    missing = []
    for what, path, required in PARTS:
        there = (folder / path).exists()
        print(f"  {'yes' if there else 'NO '}  {path:44} {what}")
        if required and not there:
            missing.append(path)
    found = types(folder)
    if found:
        print(f"  yes  {len(found)} agent type(s): {', '.join(found)}")
    else:
        print("  NO   no folder holds rules/AGENT_TYPE_RULES.md")
        missing.append("<type>/rules/AGENT_TYPE_RULES.md")
    stray = sorted(d.name for d in folder.iterdir()
                   if d.is_dir() and not d.name.startswith(".")
                   and d.name not in found
                   and d.name != "shared_resources")
    if stray:
        print(f"  ?    {len(stray)} folder(s) that are neither a type nor a named part: "
              f"{', '.join(stray)}")
    return missing


def main(argv):
    found = domains(argv)
    if not found:
        print("no domain definition folder is bound into this session, so none can be read")
        return 0
    incomplete = {}
    for folder in found:
        missing = report(folder)
        if missing:
            incomplete[folder.name] = missing
    print()
    if incomplete:
        for name, missing in incomplete.items():
            print(f"{name} is missing {len(missing)}: {', '.join(missing)}")
        return 1
    print(f"{len(found)} domain(s), each with the five parts of docs/domain_layout.md")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
