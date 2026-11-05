#!/usr/bin/env python3
"""Make the stop hook hand over a note or an item that arrived after its first stop.

    python3 apply_stop_hook_later_arrivals.py [TOOLS_DIR]   # default /workspace/tools

Two guards in the hook that runs when a session would otherwise stop read something
the user or another agent wrote while the session worked: `notes_guard` reads
`comms/NOTES.md`, and `inbox_arrived` names the inbox items written since the session
started. Both block through `block_once`, which fires at most once in a session, so
the first note or item is handed over and anything that arrives after that is never
seen: the session ends with it unread, and nothing else will tell it.

`block_new_message`, already in the same hook for the message check, blocks once per
new content instead. This rewrites both guards to use it, keyed by a digest of what
they read, so each new note and each newly arrived item stops the session once and
unchanged content stays quiet.

The replacements are exact and this script refuses to guess. It changes
`tools/inbox.py`, which generates the hooks; every agent's hook is rewritten at that
agent's next start, which is what installs the change. It is idempotent.
"""
from __future__ import annotations

import pathlib
import sys

NOTES_OLD = '''if _notes.strip():
    block_once("notes_guard",'''

NOTES_NEW = '''if _notes.strip():
    import hashlib
    # Once per note, not once per session. A note written after this session's first
    # stop would otherwise never be handed over, and the session would end with it
    # unread. The digest is of the notes themselves, so an unchanged file is quiet
    # and each new note stops the session once; the cap keeps a session that cannot
    # deal with a note from being held by it.
    _note_digest = hashlib.sha1(
        _notes.strip().encode("utf-8", "replace")).hexdigest()[:12]
    block_new_message("notes_guard", _note_digest,'''

NOTES_TAIL_OLD = '''               "again. Say in your reply what the notes were and what you did.")'''

NOTES_TAIL_NEW = '''               "again. Say in your reply what the notes were and what you did.",
               limit=8)'''

INBOX_OLD = '''    block_once("inbox_arrived",
               "AN INBOX ITEM ARRIVED WHILE YOU WERE WORKING, AND YOU HAVE NOT READ IT.\\n\\n"'''

INBOX_NEW = '''    import hashlib
    # Once per set of items, not once per session, for the same reason as the notes
    # above: an item written after the first stop is one nothing else will mention.
    _fresh_digest = hashlib.sha1(
        "\\n".join(_fresh).encode("utf-8", "replace")).hexdigest()[:12]
    block_new_message("inbox_arrived", _fresh_digest,
               "AN INBOX ITEM ARRIVED WHILE YOU WERE WORKING, AND YOU HAVE NOT READ IT.\\n\\n"'''

PAIRS = ((NOTES_OLD, NOTES_NEW), (NOTES_TAIL_OLD, NOTES_TAIL_NEW),
         (INBOX_OLD, INBOX_NEW))


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    tools = pathlib.Path(argv[0]) if argv else pathlib.Path("/workspace/tools")
    path = tools / "inbox.py"
    text = path.read_text(encoding="utf-8")
    if NOTES_NEW in text and INBOX_NEW in text:
        print(f"already applied: {path}")
        return 0
    for old, _ in PAIRS:
        if text.count(old) != 1:
            print(f"{path}: expected one copy of this text and found "
                  f"{text.count(old)}, so nothing was changed. Apply it by "
                  f"hand:\n{old}", file=sys.stderr)
            return 1
    for old, new in PAIRS:
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    print(f"patched: {path}")
    print("Every agent's hook is rewritten at its next start, which is what "
          "installs it; a session already running keeps the hook it started with.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
