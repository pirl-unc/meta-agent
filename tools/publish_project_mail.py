#!/usr/bin/env python3
"""Put a project's mail and its summary into that project's own repository.

One command for the whole path: it reads which repository holds the project,
checks that a token reaches it and may write it, writes the archive into the
shape the repository expects, holds the result to that shape, and sends it.

It never overwrites a summary the project manager has already written: where
`MAIL_SUMMARY.md` is in the repository, the stub is left behind and only the
mail is sent.

It reads nothing but the standard library, so it runs wherever `python3` and
`curl` do, which is the Mac, where the token and the mail archive both are.

    python3 /workspace/tools/publish_project_mail.py --project Hess_DH82_Neoantigen_2026
    python3 /workspace/tools/publish_project_mail.py --project NAME --dry-run
"""

import argparse
import datetime
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import check_github_access as access  # noqa: E402
import check_mail_files as shape  # noqa: E402
import mail_from_archive as archive  # noqa: E402
import put_repo_file as writer  # noqa: E402

MAPPING = pathlib.Path(__file__).resolve().parent.parent / "docs" / "project_repositories.yaml"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, help="the project's folder name")
    parser.add_argument("--archive", type=pathlib.Path, default=None,
                        help="default: the project's archive in Dropbox")
    parser.add_argument("--mapping", type=pathlib.Path, default=MAPPING)
    parser.add_argument("--token-file", type=pathlib.Path,
                        default=writer.default_token_file())
    parser.add_argument("--dry-run", action="store_true",
                        help="do everything but the two writes")
    args = parser.parse_args()

    mapping = access.load_mapping(args.mapping)
    entry = (mapping.get("projects") or {}).get(args.project)
    if not entry:
        print(f"{args.project}: no repository stated in {args.mapping}")
        return 1
    repository = entry["repository"]
    branch = entry.get("default_branch", "master")

    token = writer.read_token(args.token_file)
    if not token:
        print(f"no token at {args.token_file}: write one there, or set GITHUB_TOKEN")
        return 1

    status, body = access.fetch(repository, token)
    line, ready = access.describe(args.project, repository, status, body)
    print(line)
    if not ready:
        return 1
    branch = (body or {}).get("default_branch", branch)

    source = args.archive or archive.archive_path(args.project)
    if not source.is_file():
        print(f"no archive at {source}")
        return 1
    today = datetime.date.today().strftime("%Y%m%d")

    with tempfile.TemporaryDirectory() as staging:
        out = pathlib.Path(staging)
        content, entries = archive.convert(
            source.read_text(), args.project, archive.dropbox_relative(args.project),
            "tools/mail_from_archive.py", today)
        (out / "MAIL.md").write_text(content)
        (out / "MAIL_SUMMARY.md").write_text(
            archive.SUMMARY_STUB.format(project=args.project, today=today))
        print(f"{args.project}: {len(entries)} entries read from {source.name}")

        faults = shape.check(out / "MAIL.md", out / "MAIL_SUMMARY.md")
        for fault in faults:
            print(fault)
        if faults:
            print("nothing sent: the mail file does not hold its own shape")
            return 1
        print("the mail file holds its shape")

        have_summary = writer.current_sha(repository, "MAIL_SUMMARY.md", branch, token)
        if args.dry_run:
            print(f"would write MAIL.md ({len(content)} bytes) to "
                  f"{repository} on {branch}")
            print("would leave MAIL_SUMMARY.md as it is" if have_summary
                  else "would write MAIL_SUMMARY.md, the manager's to fill")
            return 0

        message = (f"The project's mail moves into this repository, {len(entries)} "
                   "messages")
        line, landed = writer.put(repository, "MAIL.md", content.encode(), message,
                                  branch, token)
        print(line)
        if not landed:
            return 1
        if have_summary:
            print("left MAIL_SUMMARY.md as it is, which is the manager's to write")
            return 0
        line, landed = writer.put(
            repository, "MAIL_SUMMARY.md",
            (out / "MAIL_SUMMARY.md").read_bytes(),
            "A summary page for the project's mail, for the manager to fill",
            branch, token)
        print(line)
        return 0 if landed else 1


if __name__ == "__main__":
    sys.exit(main())
