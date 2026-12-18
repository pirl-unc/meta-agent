#!/usr/bin/env python3
"""Checks for tools/check_mail_files.py: which mail-file faults are reported.

What this pins:

* a pair that follows the shape passes;
* a message id in two entries is reported, which is the dedupe the export owes;
* an entry whose anchor is not the key its message id gives is reported, because
  a link built from the id would reach nothing;
* an entry with no `Message-ID:` line is reported;
* entries out of date order are reported;
* a summary link to an anchor no entry carries is reported;
* a summary naming another project is reported;
* a mail file with no `generated:` line is reported, so no reader has to guess
  the file's age;
* a message that was never exported passes on the anchor its heading gives, and
  several of them do not read as one message id repeated.

    python3 /workspace/tools/test_check_mail_files.py
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_mail_files as c  # noqa: E402

FAILED = 0


def expect(name, got, want):
    global FAILED
    if got == want:
        print(f"ok   {name}")
    else:
        FAILED += 1
        print(f"FAIL {name}: got {got!r}, want {want!r}")


FIRST_ID = "CAGmzsju0fFh5b8@mail.gmail.com"
SECOND_ID = "20E33A70-429C@ad.unc.edu"
FIRST_KEY = c.key_for(FIRST_ID)
SECOND_KEY = c.key_for(SECOND_ID)

HEAD = """---
project: Hess_DH82_Neoantigen_2026
generated: 20261218
generated_by: exporter/update_archive.js
---
# Mail

Generated file. Edit the sidecar and run the exporter again.

"""


def entry(anchor, date, who, message_id):
    return (f'<a id="{anchor}"></a>\n'
            f"## {date} | {who}\n\n"
            f"**Date:** {date}\n"
            f"**From:** {who}\n"
            f"**Message-ID:** `{message_id}`\n\n"
            "The body.\n\n")


SUMMARY = f"""---
project: Hess_DH82_Neoantigen_2026
as_of: 20261218
---
# Mail summary

* The clone the exome came from: answered in [the reply of October 29](MAIL.md#{FIRST_KEY}).
"""


def write(tmp, mail_body, summary=SUMMARY):
    root = pathlib.Path(tmp)
    (root / "MAIL.md").write_text(mail_body)
    (root / "MAIL_SUMMARY.md").write_text(summary)
    return root / "MAIL.md", root / "MAIL_SUMMARY.md"


GOOD = (HEAD
        + entry(FIRST_KEY, "2026-10-29", "Jennifer Holmes", FIRST_ID)
        + entry(SECOND_KEY, "2026-11-05", "Dante Bortone", SECOND_ID))

with tempfile.TemporaryDirectory() as tmp:
    mail, summary = write(tmp, GOOD)
    expect("a pair that follows the shape passes", c.check(mail, summary), [])

    twice = (HEAD
             + entry(FIRST_KEY, "2026-10-29", "Jennifer Holmes", FIRST_ID)
             + entry(FIRST_KEY, "2026-11-05", "Jennifer Holmes", FIRST_ID))
    mail, summary = write(tmp, twice)
    faults = c.check(mail, summary)
    expect("a message id in two entries is reported", len(faults), 1)
    expect("and the fault names the id", FIRST_ID in faults[0], True)

    wrong_anchor = (HEAD
                    + entry("m-whatever", "2026-10-29", "Jennifer Holmes", FIRST_ID))
    mail, summary = write(tmp, wrong_anchor)
    faults = c.check(mail, summary)
    expect("an anchor that is not the message id's key is reported, with the link",
           len(faults), 2)

    no_id = HEAD + '<a id="m-x"></a>\n## 2026-10-29 | Jennifer Holmes\n\nThe body.\n'
    mail, summary = write(tmp, no_id)
    faults = c.check(mail, summary)
    expect("an entry with no message id is reported",
           any("no `Message-ID:` line" in fault for fault in faults), True)

    out_of_order = (HEAD
                    + entry(SECOND_KEY, "2026-11-05", "Dante Bortone", SECOND_ID)
                    + entry(FIRST_KEY, "2026-10-29", "Jennifer Holmes", FIRST_ID))
    mail, summary = write(tmp, out_of_order)
    expect("entries out of date order are reported",
           any("out of date order" in fault for fault in c.check(mail, summary)), True)

    mail, summary = write(tmp, GOOD, SUMMARY.replace(FIRST_KEY, "m-gone"))
    faults = c.check(mail, summary)
    expect("a summary link to no entry is reported", len(faults), 1)
    expect("and the fault names the anchor", "#m-gone" in faults[0], True)

    mail, summary = write(tmp, GOOD,
                          SUMMARY.replace("project: Hess_DH82_Neoantigen_2026",
                                          "project: Dotti_B7H3CART_2026"))
    expect("a summary naming another project is reported",
           any("names project" in fault for fault in c.check(mail, summary)), True)

    mail, summary = write(tmp, GOOD.replace("generated: 20261218\n", ""))
    expect("a mail file with no generated date is reported",
           any("no `generated:`" in fault for fault in c.check(mail, summary)), True)

    (pathlib.Path(tmp) / "MAIL_SUMMARY.md").unlink()
    expect("mail with no summary beside it is reported",
           any("and no summary" in fault for fault in c.check(mail, summary)), True)

    not_exported = (HEAD
                    + '<a id="m-2026-09-24--project-introduction"></a>\n'
                      "## 2026-09-24 | Project introduction\n\n"
                      "**Date:** 2026-09-24\n"
                      "**Message-ID:** none - this email was not exported\n\n"
                      "The body.\n\n"
                    + '<a id="m-2026-09-25--line-1-peptide-follow-up"></a>\n'
                      "## 2026-09-25 | LINE-1 peptide follow-up\n\n"
                      "**Date:** 2026-09-25\n"
                      "**Message-ID:** none - this email was not exported\n\n"
                      "The body.\n")
    mail, summary = write(tmp, not_exported, SUMMARY.replace(
        f"MAIL.md#{FIRST_KEY}", "MAIL.md#m-2026-09-24--project-introduction"))
    expect("two messages that were never exported pass, on their headings' keys",
           c.check(mail, summary), [])

    wrong = not_exported.replace('<a id="m-2026-09-25--line-1-peptide-follow-up"></a>',
                                 '<a id="m-something-else"></a>')
    mail, summary = write(tmp, wrong, SUMMARY.replace(
        f"MAIL.md#{FIRST_KEY}", "MAIL.md#m-2026-09-24--project-introduction"))
    expect("and one whose anchor is not its heading's key is reported",
           any("was never exported" in fault for fault in c.check(mail, summary)), True)

print(f"{FAILED} expectation(s) failed")
sys.exit(1 if FAILED else 0)
