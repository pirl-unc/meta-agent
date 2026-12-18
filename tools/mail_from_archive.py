#!/usr/bin/env python3
"""Turn a project's generated mail archive into the `MAIL.md` its repository holds.

The archive assembled in Dropbox is the only copy of the mail a project had
before the Apple Mail export existed, and the export reaches back 60 days, so
the oldest messages survive nowhere else. This writes that archive into the
shape `docs/project_correspondence.md` states, and a stub summary beside it for
the project manager to fill.

Nothing in the archive is reshaped or dropped. What is added is the front
matter, the notice that the file is generated, and one anchor line above each
entry's heading, which is what a summary links to. An entry's anchor is `m-` and
its message id, lowercased, with every run of characters outside a to z and 0 to
9 written as one hyphen; an entry whose message id reads `none`, meaning the
message was never exported, takes `m-` and the slug of its own heading.

It reads nothing but the standard library, so it runs on the Mac, where both the
archive and the token are.

    python3 /workspace/tools/mail_from_archive.py --project Hess_DH82_Neoantigen_2026
"""

import argparse
import datetime
import pathlib
import re
import sys

DROPBOX = ("Library", "CloudStorage", "Dropbox", "DSB_Notes", "Arc", "Claude_Work",
           "Agent_State", "Analyses")
ENTRY = re.compile(r"^## (E\d+) \| ", re.M)
HEADING = re.compile(r"^## (.*)$")
MESSAGE_ID = re.compile(r"^\*\*Message-ID:\*\*\s*`?([^`\s]+)`?", re.M)

NOTICE = ("> Generated file. It is written from the project's mail export; an edit "
          "made here is lost at the next write. The project manager writes "
          "`MAIL_SUMMARY.md` beside it.")
OLD_NOTICE = re.compile(r"^> Generated file\..*?(?=\n\n)", re.S | re.M)

SUMMARY_STUB = """---
project: {project}
as_of: {today}
---
# Mail summary

The project manager writes this file: the decisions, requests, scientific context,
deadlines and open questions the mail carries, by topic rather than by thread, each
point linking to the messages it rests on as `MAIL.md#m-<key>`.

It is empty because the mail moved into this repository before the manager had read
it here.
"""


def slug(text):
    """What GitHub makes of a heading, which is what an anchor has to match."""
    cleaned = re.sub(r"`|\*|<[^>]*>", "", text).strip().lower()
    return re.sub(r"[^a-z0-9 -]", "", cleaned).replace(" ", "-")


def key_for(message_id):
    """The anchor a message id gives."""
    stripped = message_id.strip().strip("<>")
    return "m-" + re.sub(r"[^a-z0-9]+", "-", stripped.lower()).strip("-")


def split(text):
    """The archive's head, then one (heading, body) for each entry, then the tail."""
    pieces = ENTRY.split(text)
    head = pieces[0]
    entries = []
    for index in range(1, len(pieces), 2):
        body = pieces[index + 1]
        first, _, rest = body.partition("\n")
        entries.append((f"{pieces[index]} | {first}", rest))
    return head, entries


def anchor_for(heading, body):
    """The anchor an entry takes, from its message id or from its own heading."""
    found = MESSAGE_ID.search(body)
    if found and not found.group(1).lower().startswith("none"):
        return key_for(found.group(1))
    return "m-" + slug(f"## {heading}".removeprefix("## "))


def convert(text, project, supersedes, generated_by, today):
    """The mail file's whole content, and the entries it carries."""
    head, entries = split(text)
    dates = re.findall(r"^\*\*Date:\*\*\s*(\d{4})-(\d{2})-(\d{2})", text, re.M)
    span = f"{''.join(dates[0])}-{''.join(dates[-1])}" if dates else ""

    lines = ["---", f"project: {project}", f"generated: {today}",
             f"generated_by: {generated_by}", f"messages: {len(entries)}"]
    if span:
        lines.append(f"span: {span}")
    if supersedes:
        lines.append("supersedes:")
        lines.append(f"  - {supersedes}")
    lines += ["---", ""]

    without_matter = re.sub(r"^---\n.*?\n---\n", "", head, flags=re.S).lstrip()
    without_notice = OLD_NOTICE.sub("", without_matter, count=1).replace("\n\n\n", "\n\n")
    first, _, rest = without_notice.partition("\n")
    body = [f"{first}\n\n{NOTICE}\n{rest}" if first.startswith("# ")
            else NOTICE + "\n\n" + without_notice]
    for heading, rest in entries:
        body.append(f'<a id="{anchor_for(heading, rest)}"></a>\n## {heading}\n{rest}')
    return "\n".join(lines) + "\n".join(body), entries


def archive_path(project):
    """Where the Dropbox archive sits on the Mac."""
    return (pathlib.Path.home().joinpath(*DROPBOX) / project / "Email"
            / f"{project}_email_archive.md")


def dropbox_relative(project):
    """The archive's path as the mail file names what it supersedes."""
    return (f"Agent_State/Analyses/{project}/Email/"
            f"{project}_email_archive.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, help="the project's folder name")
    parser.add_argument("--archive", type=pathlib.Path, default=None,
                        help="default: the project's archive in Dropbox")
    parser.add_argument("--out", type=pathlib.Path, default=pathlib.Path("."),
                        help="where to write MAIL.md (default: here)")
    parser.add_argument("--today", default=datetime.date.today().strftime("%Y%m%d"))
    args = parser.parse_args()

    archive = args.archive or archive_path(args.project)
    if not archive.is_file():
        print(f"no archive at {archive}")
        return 1

    content, entries = convert(archive.read_text(), args.project,
                               dropbox_relative(args.project),
                               "tools/mail_from_archive.py", args.today)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "MAIL.md").write_text(content)
    print(f"wrote {args.out / 'MAIL.md'}: {len(entries)} entries, "
          f"{len(content)} characters")

    summary = args.out / "MAIL_SUMMARY.md"
    if summary.is_file():
        print(f"left {summary} as it is")
    else:
        summary.write_text(SUMMARY_STUB.format(project=args.project, today=args.today))
        print(f"wrote {summary}, for the project manager to fill")
    return 0


if __name__ == "__main__":
    sys.exit(main())
