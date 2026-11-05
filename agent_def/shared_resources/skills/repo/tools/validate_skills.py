#!/usr/bin/env python3
"""Check that every skill in the collection is well formed.

Usage: python3 tools/validate_skills.py [collection_root]

A skill is a directory <category>/<name>/ containing SKILL.md. The SKILL.md must
open with a YAML front-matter block that declares `name` (equal to the directory
name) and a non-empty `description`. Skill names must be unique across all
categories, because they are installed flat into an agent's .claude/skills/.

Only the standard library is used so the check runs in any agent image.
"""

import re
import sys
from pathlib import Path

from skills_common import CATEGORIES, list_skills, read_front_matter


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1])
    problems = []
    seen = {}

    for category_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        category = category_dir.name
        if category.startswith(".") or category in {"tools", "tests"}:
            continue
        if category not in CATEGORIES:
            problems.append(f"{category}/ is not a recognised category ({', '.join(CATEGORIES)})")
            continue
        for skill_dir in sorted(p for p in category_dir.iterdir() if p.is_dir()):
            rel = f"{category}/{skill_dir.name}"
            skill_md = skill_dir / "SKILL.md"
            if not skill_md.exists():
                problems.append(f"{rel}: SKILL.md missing")
                continue
            try:
                meta = read_front_matter(skill_md)
            except ValueError as exc:
                problems.append(f"{rel}: {exc}")
                continue
            name = meta.get("name", "")
            if name != skill_dir.name:
                problems.append(f"{rel}: front-matter name {name!r} does not match directory name")
            if not meta.get("description", "").strip():
                problems.append(f"{rel}: description is empty")
            # The em dash. Every agent loads these files and writes the way
            # they are written, so a rule against one cannot ship inside a
            # file that uses it (COM-F11).
            dash = chr(8212)
            body = skill_md.read_text(encoding="utf-8")
            # "The lab" names nobody to a reader who works with several, and a
            # skill that writes it teaches every agent to write it (COM-V12).
            # A line that quotes the phrase is naming it, not using it, which
            # is how the rule forbidding it is written; quoted spans are cut
            # before looking.
            bare = [str(i) for i, ln in enumerate(body.split(chr(10)), 1)
                    if re.search(r"(?i)\bthe lab\b",
                                 re.sub(r"[\"\u201c\u201d`][^\"\u201c\u201d`]*"
                                        r"[\"\u201c\u201d`]", "", ln))]
            if bare:
                problems.append(
                    f"{rel}: \"the lab\" on line(s) {', '.join(bare)}; name it, "
                    "\"the Vincent lab\" or \"the Hess lab\" (COM-V12)")
            if dash in body:
                where = [str(i) for i, ln in enumerate(body.split("\n"), 1)
                         if dash in ln]
                problems.append(
                    f"{rel}: em dash on line(s) {', '.join(where)}; use a "
                    "colon, a comma, parentheses or a full stop (COM-F11)")
            if name in seen:
                problems.append(f"{rel}: name {name!r} already used by {seen[name]}")
            seen[name] = rel

    skills = list_skills(root)
    if not skills:
        problems.append("no skills found")

    for problem in problems:
        print(f"FAIL {problem}")
    if problems:
        raise SystemExit(1)
    print(f"PASS {len(skills)} skill(s) in {root} are well formed:")
    for name, path in sorted(skills.items()):
        print(f"  {name:32s} {path.relative_to(root)}")


if __name__ == "__main__":
    main()
