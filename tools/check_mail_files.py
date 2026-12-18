#!/usr/bin/env python3
"""Check a project's `MAIL.md` and `MAIL_SUMMARY.md` against the shape both writers assume.

The two files sit at the root of a project's repository and have different
authors: the project manager writes `MAIL_SUMMARY.md`, and the mail exporter
writes `MAIL.md` from the mailbox. Neither writer sees the other's session, and
both write through the GitHub contents API, so nothing but this check stands
between a summary whose links point at entries that are no longer there and a
reader who follows one.

What it reports:

  * `MAIL.md` with no `project:`, `generated:` or `generated_by:` in its front
    matter, which leaves a reader unable to tell the file's age or what wrote it;
  * two entries carrying one `Message-ID`, which is the dedupe the export owes;
  * an entry with no `Message-ID:` line, which has no stable anchor to link to;
  * an entry whose message id is `none`, meaning the message was never exported,
    carrying no anchor built from its own heading;
  * an entry whose anchor is not the key its own message id gives, so a link
    built from the id reaches nothing;
  * entries out of date order, which a reader reads as the thread's order;
  * a link in `MAIL_SUMMARY.md` into `MAIL.md` whose anchor no entry carries;
  * the two files naming different projects.

The anchor of an entry is `m-` and the message id lowercased, with every run of
characters outside a to z and 0 to 9 written as one hyphen. A message that was
never exported says `Message-ID: none` and takes `m-` and the slug of its own
heading instead, which is as stable as the heading is. Either way the anchor sits
on its own line immediately above that entry's heading. A link is checked against
those anchors and against the slug GitHub makes of each heading, so either form
holds.

    python3 /workspace/tools/check_mail_files.py MAIL.md MAIL_SUMMARY.md
    python3 /workspace/tools/check_mail_files.py --root PROJECT_DIR
"""

import argparse
import pathlib
import re
import sys

import yaml

ANCHOR = re.compile(r"<a\s+(?:id|name)=\"([^\"]+)\"", re.I)
HEADING = re.compile(r"^(#{2,6})\s+(.*)$")
MESSAGE_ID = re.compile(r"^\*\*Message-ID:\*\*\s*`?([^`\s]+)`?", re.I | re.M)
DATE_LINE = re.compile(r"^\*\*Date:\*\*\s*(\d{4})-(\d{2})-(\d{2})", re.I | re.M)
LINK = re.compile(r"\]\(([^)]*MAIL\.md#[^)\s]+)\)")


def key_for(message_id):
    """The anchor a message id gives: `m-` and the id with one hyphen per run."""
    stripped = message_id.strip().strip("<>")
    return "m-" + re.sub(r"[^a-z0-9]+", "-", stripped.lower()).strip("-")


def slug_for(heading):
    """What GitHub makes of a heading's text, near enough for a link to resolve."""
    text = re.sub(r"`|\*|<[^>]*>", "", heading).strip().lower()
    return re.sub(r"[^a-z0-9 -]", "", text).replace(" ", "-")


def front_matter(text):
    """The file's front matter as a mapping, and the body after it."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    try:
        loaded = yaml.safe_load(text[3:end])
    except yaml.YAMLError:
        loaded = None
    body = text[end + 4:]
    return (loaded if isinstance(loaded, dict) else {}), body


def entries(body):
    """One record per heading in the mail file, in the order they are written."""
    found = []
    current = None
    pending_anchors = []
    for line in body.splitlines():
        anchor = ANCHOR.search(line)
        if anchor:
            pending_anchors.append(anchor.group(1))
            continue
        heading = HEADING.match(line)
        if heading:
            current = {"heading": heading.group(2), "anchors": list(pending_anchors),
                       "lines": []}
            pending_anchors = []
            found.append(current)
            continue
        if current is not None:
            current["lines"].append(line)
    for record in found:
        text = "\n".join(record["lines"])
        found_id = MESSAGE_ID.search(text)
        record["message_id"] = found_id.group(1) if found_id else None
        found_date = DATE_LINE.search(text)
        record["date"] = "".join(found_date.groups()) if found_date else None
    return [record for record in found
            if record["message_id"] or record["anchors"]]


def check_mail(path):
    """Faults in the mail file, and the anchors a summary may link to."""
    faults = []
    text = path.read_text(errors="replace")
    matter, body = front_matter(text)
    for field in ("project", "generated", "generated_by"):
        if not matter.get(field):
            faults.append(f"{path}: no `{field}:` in the front matter")

    anchors = set()
    seen = {}
    last_date = ""
    for record in entries(body):
        anchors.update(record["anchors"])
        anchors.add(slug_for(record["heading"]))
        message_id = record["message_id"]
        if not message_id:
            faults.append(f"{path}: the entry \"{record['heading']}\" carries no "
                          "`Message-ID:` line, so nothing can link to it")
            continue
        if message_id.lower().startswith("none"):
            wanted = "m-" + slug_for(record["heading"])
            if wanted not in record["anchors"]:
                faults.append(f"{path}: the entry \"{record['heading']}\" was never "
                              f"exported and carries no anchor `{wanted}`, which is "
                              "the key its heading gives")
            if record["date"]:
                if record["date"] < last_date:
                    faults.append(f"{path}: the entry \"{record['heading']}\" is out "
                                  f"of date order, after {last_date}")
                last_date = max(last_date, record["date"])
            continue
        if message_id in seen:
            faults.append(f"{path}: `{message_id}` is in two entries, "
                          f"\"{seen[message_id]}\" and \"{record['heading']}\"")
        seen[message_id] = record["heading"]
        wanted = key_for(message_id)
        if wanted not in record["anchors"]:
            faults.append(f"{path}: the entry \"{record['heading']}\" carries no "
                          f"anchor `{wanted}`, which is the key its message id gives")
        if record["date"]:
            if record["date"] < last_date:
                faults.append(f"{path}: the entry \"{record['heading']}\" is out of "
                              f"date order, after {last_date}")
            last_date = max(last_date, record["date"])
    return faults, anchors, matter.get("project")


def check_summary(path, anchors, project):
    """Faults in the summary: a link to no anchor, or another project's name."""
    faults = []
    text = path.read_text(errors="replace")
    matter, body = front_matter(text)
    if not matter.get("project"):
        faults.append(f"{path}: no `project:` in the front matter")
    elif project and matter["project"] != project:
        faults.append(f"{path}: names project `{matter['project']}` where the mail "
                      f"file names `{project}`")
    if not matter.get("as_of"):
        faults.append(f"{path}: no `as_of:` in the front matter, so a reader cannot "
                      "tell when the summary was last true")
    for target in LINK.findall(body):
        anchor = target.split("#", 1)[1]
        if anchor not in anchors:
            faults.append(f"{path}: links to `#{anchor}`, which no entry in the mail "
                          "file carries")
    return faults


def check(mail, summary):
    """Every fault in the pair, the mail file's first."""
    faults, anchors, project = check_mail(mail)
    if summary.is_file():
        faults += check_summary(summary, anchors, project)
    else:
        faults.append(f"{summary}: missing, so the project has mail and no summary")
    return faults


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=pathlib.Path,
                        help="the mail file and the summary, in that order")
    parser.add_argument("--root", type=pathlib.Path, default=None,
                        help="a project folder holding MAIL.md and MAIL_SUMMARY.md")
    args = parser.parse_args()

    if args.root:
        mail, summary = args.root / "MAIL.md", args.root / "MAIL_SUMMARY.md"
    elif len(args.files) == 2:
        mail, summary = args.files
    else:
        parser.error("give both files, or --root with the folder that holds them")

    if not mail.is_file():
        print(f"{mail}: missing")
        return 1
    faults = check(mail, summary)
    for fault in faults:
        print(fault)
    print(f"{len(faults)} fault(s) in the mail files")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
