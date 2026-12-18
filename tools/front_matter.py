#!/usr/bin/env python3
"""Read a Markdown file's front matter without PyYAML.

The checks that read these files run on the user's Mac as well as inside a
session, and the Mac's own python carries no PyYAML. Installing one there would
put the tools at the mercy of whichever python is first on the path, so the
front matter is read by hand instead.

What it reads is what these files hold: `key: value` lines, and a key whose
value is a list written as indented `- item` lines. A value keeps its own text,
quotes stripped, and nothing is converted to a number or a date, because every
caller compares these as strings.

    import front_matter
    matter, body = front_matter.read(path.read_text())
"""

import re

LIST_ITEM = re.compile(r"^\s+-\s+(.*)$")
PAIR = re.compile(r"^([A-Za-z_][\w .-]*):\s*(.*)$")


def read(text):
    """The front matter as a mapping, and the body after it.

    A file with no front matter gives an empty mapping and the whole text.
    """
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    matter = {}
    key = None
    for raw in text[3:end].splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        item = LIST_ITEM.match(line)
        if item and key is not None:
            if not isinstance(matter.get(key), list):
                matter[key] = []
            matter[key].append(strip_quotes(item.group(1)))
            continue
        pair = PAIR.match(line.lstrip())
        if pair:
            key = pair.group(1)
            value = strip_quotes(pair.group(2))
            matter[key] = value if value else None
    return matter, text[end + 4:]


def strip_quotes(value):
    """The value's own text, without the quotes YAML would have removed."""
    value = value.strip()
    if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value
