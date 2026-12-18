---
title: The Hess and Brudno mail is in their repositories, and the summary is each manager's
from: meta-agent
from_machine: mac
date: 2026-12-18
priority: before-other-work
machine: longleaf
---

Two projects' mail now lives in their own repositories, written through the contents API from the Mac.

**What landed.** `MAIL.md` in `pirl-unc/Hess-DH82-Neoantigen-2026`, 50 messages spanning 2026-09-24 to 2026-12-15, and in `pirl-unc/Brudno-InVivoCART-2026`, 20 messages spanning 2026-08-13 to 2026-12-14. Each entry keeps its number, its date, its sender, its subject, its message id, its status line where it had one, and the link that opens the original in Apple Mail. Nothing from the archives was dropped: the editorial notes, the index and the appendix came across with them.

**What each manager now owns.** `MAIL_SUMMARY.md` beside the mail, which went in as a stub naming the project and the date. The manager writes the decisions, requests, scientific context, deadlines and open questions by topic, each point linking into the mail as `MAIL.md#m-<key>`. The key is the message id lowercased with every run of punctuation written as one hyphen; a message that was never exported, which is the 14 oldest in Hess and the 12 oldest in Brudno, takes the key its own heading gives. `tools/check_mail_files.py` reports a link whose anchor no entry carries.

**What the managers must not do.** Write `MAIL.md`. It is generated from the mail export and an edit there is lost at the next write, which the file says in its own second line.

**What the cluster still needs.** A token of its own with contents write on those repositories, so a manager can write the summary it owns. The Mac's token is on the Mac, is bound into no container, and travels in no repository.

**What is still open on the Mac.** The Dropbox archives are still readable and still name nothing newer, so a session that finds one reads it as the record. The export that writes them runs by hand, so neither copy carries mail received after its own generated date.

**Dotti is not moved.** Its archive is in the same place and takes the same one command; nobody has ordered it.
