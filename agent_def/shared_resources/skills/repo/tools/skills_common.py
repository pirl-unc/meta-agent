"""Shared helpers for the skills-collection tools. Standard library only."""

import re
from pathlib import Path

# Source-tree categories. Add a category here before creating its directory.
CATEGORIES = (
    "core",
    "bioinformatics",
    "presentation",
    "audit",
    "adversarial",
    "scientific_context",
)


def read_front_matter(skill_md):
    """Return the YAML front-matter of a SKILL.md as a flat dict of strings.

    Handles the subset Claude Code skills use: `key: value` and folded/literal
    block scalars (`key: >` / `key: |`) whose continuation lines are indented.
    """
    lines = skill_md.read_text().splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md does not start with a '---' front-matter block")
    meta = {}
    key = None
    for line in lines[1:]:
        if line.strip() == "---":
            return meta
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
        if m and not line.startswith((" ", "\t")):
            key, value = m.group(1), m.group(2).strip()
            meta[key] = "" if value in (">", "|", ">-", "|-") else value
        elif key is not None and line.startswith((" ", "\t")):
            meta[key] = (meta[key] + " " + line.strip()).strip()
        elif line.strip():
            raise ValueError(f"unparseable front-matter line: {line!r}")
    raise ValueError("front-matter block is not closed with '---'")


def list_skills(root):
    """Map skill name -> skill directory for every <category>/<name>/SKILL.md."""
    root = Path(root)
    skills = {}
    for category in CATEGORIES:
        category_dir = root / category
        if not category_dir.is_dir():
            continue
        for skill_dir in sorted(p for p in category_dir.iterdir() if p.is_dir()):
            if (skill_dir / "SKILL.md").exists():
                skills.setdefault(skill_dir.name, skill_dir)
    return skills
