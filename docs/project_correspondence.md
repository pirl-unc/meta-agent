# A project's mail in its own repository

Each project's correspondence lives in two files at the root of that project's GitHub repository: `MAIL.md`, every message the mail export produces, and `MAIL_SUMMARY.md`, what the project manager makes of it. They replace the archive that was mirrored through Dropbox. This page is the shape both writers work to and the protocol they write by; `tools/check_mail_files.py` holds a pair to it, and its self-test is beside it.

## Why two files and not one

The two have different authors, different lifetimes and different sizes. The manager writes the summary; the mail exporter writes the mail. A single file would need a marker between the halves and a splice in whichever program rewrites it, and the summary would survive only as long as that splice stayed correct. Two files need neither: each write through the GitHub contents API addresses one path, so neither writer's write is ever refused because the other one moved, and the summary keeps a history of its own instead of churning with every export.

## `MAIL.md`, written by the mail export

* Front matter carries `project:` (the project's own folder name), `generated:` (the date the file was written), `generated_by:` (the program that wrote it), and `supersedes:` naming every path this file replaced, which is what the general rules ask of every record a program writes (`GEN-R01` to `GEN-R04`).
* A line in the body says the file is generated and names what to edit instead, because a reader who edits it loses the edit at the next export.
* One entry per message, oldest first, each entry being an anchor on its own line, then a heading, then the message.
* The anchor is `m-` followed by the message id, lowercased, with every run of characters outside a to z and 0 to 9 written as one hyphen. It goes immediately above the entry's heading, and it is what the summary links to, so it survives a re-export that renumbers or retitles anything.
* The entry's lines name the date, the sender, the recipients, the subject or thread, the message id, and the link that opens the original in Apple Mail where there is one. Attachments are named with their sizes and, where they have been promoted into the project, the path they landed at.
* The body keeps the message's own words and its redactions. Quoted tails are stripped where the parent message is in the file above, since the file is chronological and the quotation is redundant there.
* Messages are deduplicated by message id: one id, one entry.
* Originals and attachment bytes stay in the mailbox. This file is the readable record, not the archive of record for the bytes.

## `MAIL_SUMMARY.md`, written by the project manager

* Front matter carries `project:`, matching the mail file's, and `as_of:`, the date the summary was last true.
* The content is by topic, not by thread: decisions, requests, scientific context, deadlines and open questions.
* Each point links to the messages it rests on, as a relative link into the mail file, `MAIL.md#m-<key>`. The check reports a link whose anchor no entry carries, which is what a reader otherwise finds by following it.
* The manager writes nothing into `MAIL.md`, and the export writes nothing into `MAIL_SUMMARY.md`.

## Writing them from a session

No agent image carries ssh, so no session can clone or push a project repository. What a session can do is write one file through the GitHub contents API over HTTPS, which needs no clone.

* A write carries the blob hash the session read. Where the file has moved since, GitHub refuses the write rather than taking it, and the session reads the file again and reapplies its change to the new content. Both writers do this, so neither needs a lock.
* A write needs a token with contents write on that repository alone. Widening a permission boundary is the user's decision (`META-X01`), so the token's scope, where it is kept, and which agents' containers see it are settled before the first write and not by the session that wants to write.
* What reaches these files cannot be taken back out: a repository keeps what a commit held, and history is never rewritten in a shared repository (`META-V06b`). The protection on who reads a project's mail is therefore the reach of the repository itself.

## Which repository holds which project

`docs/project_repositories.yaml` states it, one entry per project, each stated by the machine that mounts that project's checkout and can read its remote. A project with no remote takes no mail files, because a write needs somewhere to go.

Before any session is asked to write, `tools/check_github_access.py` reports for each repository whether the token reaches it, whether GitHub calls it private, and whether that token may write it. GitHub answers a caller with no rights to a private repository exactly as it answers a caller asking after a repository that does not exist, so a 404 settles nothing on its own and the check says both readings rather than one.

## Retiring what these files replace

A project's mail was readable in the mirrored archive under `Agent_State/Analyses/<project>/Email/`. When `MAIL.md` becomes the record for a project, that archive is deleted or keeps a first line naming the new path, and `MAIL.md` lists it under `supersedes:`. `tools/check_supersedes.py` reports the pair where neither has happened.

## The programs

`tools/publish_project_mail.py` does the whole path for one project: it reads which repository holds it, checks that the token reaches it and may write it, writes the archive into the shape above, holds the result to that shape, and sends it. It leaves a summary the manager has already written alone, sending only the mail. `--dry-run` does everything but the two writes. Under it sit `mail_from_archive.py`, which reshapes without dropping anything, `check_mail_files.py`, which holds a pair to the shape, and `put_repo_file.py`, which writes one file through the contents API. Each has its own self-test beside it.

```bash
python3 /workspace/tools/publish_project_mail.py --project NAME --dry-run
python3 /workspace/tools/publish_project_mail.py --project NAME
python3 /workspace/tools/check_mail_files.py --root PROJECT_DIR
```
