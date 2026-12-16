#!/usr/bin/env python3
"""Start-up instructions for an agent: the Meta-Agent writes, the agent consumes.

An agent's writable workspace holds `comms/inbox/`. `--install` also denies the
`Task` and `Agent` tools in the workspace's `.claude/settings.json` (D-54: no subagent
fan-out; unattended sessions get the same rule from the broker's allow list). Each file there is one instruction
the agent has not finished. A SessionStart hook in the workspace's
`.claude/settings.json` runs `.claude/hooks/session_start.sh`, which first says when
another session of the agent was active in the last 30 minutes (two sessions on one
subtree race; the second must not write) and then prints every pending file into the
agent's context. Claude Code still waits for a first prompt, so the image's guard
(v0.1.2) starts Claude with a prompt to do the items when any are pending; until a
project pins that image, its run command passes the same prompt. When the agent finishes
one, it appends an `## Outcome` section and moves the file to `comms/inbox/done/`.

The reverse direction is `comms/outbox/` in the same workspace: the agent writes
issues for the Meta-Agent there, and the Meta-Agent reads them with outbox.py.
`--install` creates both.

One inbox is shared between machines: the Meta-Agent's own, which is tracked in a
repository every machine clones, so an item committed on one machine reaches the
others. `--machine NAME` addresses an item to one of them, and the three hooks print in
full only the items for the machine the session is on, which it learns from
`AGENT_MACHINE`. An item that names no machine is for any of them. An item that names
another machine is listed on every machine, with the machine it is for, so a name no
machine answers to is visible rather than hiding the work from everyone. An item
records the machine it was written on as `from_machine:`, which is where an answer
goes: an answer travels as a new item addressed back to that machine, because the
item it answers is moved into `done/` by the machine that did it and nobody reads a
closed item.

    inbox.py WORKSPACE --install                 # create comms/{inbox,outbox,clones}, the hook
    inbox.py WORKSPACE --add "Title" [--body-file F | < body] [--priority P]
                                                 [--machine NAME]
    inbox.py WORKSPACE --list                    # pending and done
    inbox.py --all                               # every agent's pending items

WORKSPACE is the directory the agent binds read-write at /workspace, as seen from
this container (for example /managed/projects/<project>/workspace).
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from comms import comms_dir, inbox_dir, outbox_dir, NEW, OLD

# The hook commands name the agent's own folder through Claude Code's own variable for
# it, which is the directory the session started in: /workspace for an agent whose
# setup is its workspace, and /project/<agent> for an agent whose folder sits inside
# the project it works on. The fallback keeps a session whose harness sets nothing
# working as it did.
HOOK_COMMAND = 'bash "${CLAUDE_PROJECT_DIR:-/workspace}/.claude/hooks/session_start.sh"'

STYLE_COMMAND = 'bash "${CLAUDE_PROJECT_DIR:-/workspace}/.claude/hooks/session_style.sh"'

# The communication-style skill, printed into every session as its own hook.
#
# The Meta-Agent's CLAUDE.md imported it with `@.claude/skills/communication-style/
# SKILL.md` and the line arrived in the session as that literal text: the import is
# not expanded through the symlink into the pinned skills copy. The skill was also
# listed as loadable, which leaves the loading to a decision, and on 2026-10-16 the
# user read two replies written without it and asked whether it was in use. A rule
# that reaches an agent only when the agent chooses to fetch it is not installed
# (META-R04), so the text is put in front of every session by the harness.
#
# It is a hook of its own rather than another section of session_start.sh: hook
# outputs are separate blocks, so the skill and the pending inbox items do not
# compete for one block's room.
#
# WHY THE FIRST LINES ARE WHAT THEY ARE. A hook's output is truncated when it is
# long: the harness keeps a short preview, saves the rest to a file and says so.
# The skill is 14 KB, and on 2026-10-17 a Meta-Agent session received the first
# 2 KB of it and wrote a whole session of replies that broke two of its rules. So
# the block opens with what must survive that cut: the order to read the file,
# and the two rules that shape every reply. The full text still follows, for the
# session that receives all of it.
STYLE_SCRIPT = r"""#!/bin/bash
# Installed by the Meta-Agent's tools/inbox.py --install; edit there, not here.
# This agent's own folder, whatever path the run command bound it at: Claude Code's
# own name for the directory the session started in, and the directory two levels
# above this script where nothing names one.
AGENT="${CLAUDE_PROJECT_DIR:-}"
[ -n "$AGENT" ] || AGENT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
f=${COMMUNICATION_STYLE_SKILL:-$AGENT/.claude/skills/communication-style/SKILL.md}
if [ -r "$f" ]; then
    echo "THE COMMUNICATION-STYLE SKILL GOVERNS EVERY REPLY, DOCUMENT AND REPORT"
    echo "THIS SESSION WRITES, INCLUDING THE FIRST ONE."
    echo
    echo "IF THIS BLOCK IS CUT SHORT, READ $f"
    echo "IN FULL BEFORE YOUR FIRST REPLY. A long hook message is truncated to a"
    echo "preview and saved to a file, which is how a session once wrote every"
    echo "reply it sent without most of these rules. One tool call, and required."
    echo
    echo "Five rules shape every reply and are the ones lost when this is cut."
    echo "The middle three are what the Stop hook refuses a reply for, and almost"
    echo "every refusal is one of them:"
    echo "  COM-R01: begin every reply with your short name and enough = to bring"
    echo "           the line to 69 characters, before any other text or tool call."
    echo "  COM-L06: name a thing in words before its id, every time. \"The"
    echo "           collaborators-deck rule (PRE-U17)\", never \"PRE-U17\" alone."
    echo "           An id with no words before it is refused, and this one finding"
    echo "           is two thirds of every reply written twice."
    echo "  COM-L10: never point at an item by its position: say what \"requirement"
    echo "           7\" or \"the third change\" actually says."
    echo "  COM-T01: every time in US Eastern with am or pm, converted from"
    echo "           whatever a tool, a log or another agent reported."
    echo "  COM-F11: never write an em dash, anywhere: replies, documents, commit"
    echo "           messages, and the text a program prints. Use a colon, a comma,"
    echo "           parentheses or a full stop."
    echo
    echo "Run the check on the draft before sending a reply that names any of"
    echo "those (COM-L17): one tool call against a whole reply written again."
    echo
    echo "The full text follows."
    echo
    cat "$f"
else
    echo "THE COMMUNICATION-STYLE SKILL IS NOT INSTALLED AT $f, so this session has"
    echo "no copy of the rules every reply must follow. Say so in your first reply."
fi
"""

# The hook script. Two checks, both deterministic: another session of this agent
# active in the last 30 minutes (Claude Code's session files, the same ones
# live_sessions.py reads), then the pending inbox.
HOOK_SCRIPT = r"""#!/bin/bash
# Installed by the Meta-Agent's tools/inbox.py --install; edit there, not here.
# This agent's own folder, whatever path the run command bound it at: Claude Code's
# own name for the directory the session started in, and the directory two levels
# above this script where nothing names one. Every path below that belongs to this
# agent is derived from it, so one installer serves an agent bound at /workspace and
# an agent whose folder sits inside the project it works on.
AGENT="${CLAUDE_PROJECT_DIR:-}"
[ -n "$AGENT" ] || AGENT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export AGENT
# 1. Another session of this agent, on the same project, that was active in the last
#    30 minutes: it holds the same binds and the same inbox, so two writers would
#    race. A session of the same agent type on another project shares this Claude
#    home and nothing else, so it is no collision: each session writes the project it
#    is bound to beside its session id, and a session whose project is recorded and
#    different is passed over. A session with no project recorded is still reported.
python3 - <<'PY'
import glob, json, os, re, time
# This hook's own session: its process is an ancestor of this one. The id Claude Code
# writes on stdin cannot be read here, because `python3 -` has already taken stdin to
# read this program, so the process tree is what identifies it.
ancestors, pid = set(), os.getpid()
while pid > 1:
    try:
        m = re.search(r"^PPid:\s+(\d+)", open(f"/proc/{pid}/status").read(), re.M)
    except OSError:
        break
    if not m:
        break
    pid = int(m.group(1)); ancestors.add(pid)
SESSIONS = os.environ.get("CLAUDE_SESSIONS_DIR") or "/claude_home/.claude/sessions"
MARKS = os.environ.get("AGENT_PROJECT_MARKS") or "/claude_home/.claude/agent_projects"


# The project this session is bound to, by the short name its registry gives it. An
# agent that works on no project has none, and neither has one whose project keeps no
# registry: the check then reports every recent session, as it did before any project
# was recorded.
def my_project():
    regs = [os.environ.get("AGENT_PROJECT_REGISTRY"),
            "/project/meta_data/agent_registry.yaml", "/project/agent_registry.yaml"]
    for reg in [r for r in regs if r]:
        try:
            m = re.search(r"^short:\s*(\S+)", open(reg).read(), re.M)
        except OSError:
            continue
        if m:
            return m.group(1)
    return ""


def project_of(session_id):
    try:
        return open(os.path.join(MARKS, session_id)).read().strip()
    except OSError:
        return ""


sessions = []
for f in glob.glob(SESSIONS + "/*.json"):
    try:
        sessions.append(json.load(open(f)))
    except Exception:
        continue
me = next((d.get("sessionId") for d in sessions if d.get("pid") in ancestors), None)
mine = my_project()
# A file of a few bytes per session, which is what lets the next session tell a
# collision from a session of the same type on another project. It is written under the
# session id where Claude Code has already written the session's own file, and under
# each ancestor process in any case, because at session start that file may not be
# there yet and the session's process is one of these.
if mine:
    try:
        os.makedirs(MARKS, exist_ok=True)
        for key in ([me] if me else []) + [f"pid-{p}" for p in sorted(ancestors)]:
            with open(os.path.join(MARKS, key), "w") as fh:
                fh.write(mine)
    except OSError:
        pass
now = time.time()
live = []
for d in sessions:
    if (me and d.get("sessionId") == me) or d.get("pid") in ancestors:
        continue
    theirs = project_of(d.get("sessionId") or "") or project_of(f"pid-{d.get('pid')}")
    if mine and theirs and theirs != mine:
        continue      # the same agent type on another project: another inbox, other binds
    age = (now - d.get("updatedAt", 0) / 1000) / 60
    if age < 30:
        started = time.strftime("%H:%M UTC", time.gmtime(d.get("startedAt", 0) / 1000))
        live.append(f"pid {d.get('pid')}, {d.get('status')}, active {age:.0f} min ago, started {started}"
                    + (f", project {theirs}" if theirs else ", project not recorded"))
if live:
    print("ANOTHER SESSION OF THIS AGENT MAY BE RUNNING: " + "; ".join(live)
          + ". It has the same binds and the same inbox. Do not write a result or take an "
          "inbox item until its file under " + SESSIONS + " has stopped "
          "updating for 30 minutes; verify its work instead, or stop and say so.")
PY
# 2. An item whose subjects the bound project does not have. A session request may
#    name the project it runs against, and the inbox is read by whichever session
#    starts next, so an item written for one project can be read by a session with
#    another bound: it happened twice on 2026-10-15, and both times the agent had to
#    work out from the subject ids that the item was not for the project in front of
#    it (D-236). Subjects that exist nowhere in the bound project are a fact the agent
#    should meet, not infer, so the hook states it.
python3 - <<'SUBJ'
import glob, os, re
have = set()
# The analysis agent's subjects as a reader of the project sees them: under
# workspace/ where the project keeps one, and under <agent>/output/ where it keeps one
# folder per agent.
for sub in ("artifacts", "figures"):
    for pattern in ("/project/workspace/" + sub + "/*",
                    "/project/*/output/" + sub + "/*"):
      for d in glob.glob(pattern):
        name = os.path.basename(d)
        have.add(name)
        m = re.match(r"([AF]\d{2,3})", name)
        if m:
            have.add(m.group(1))
if have:
    _a = os.environ.get("AGENT") or "/workspace"
    _c = os.environ.get("AGENT_COMMS") or (
        _a + "/comms" if os.path.isdir(_a + "/comms") else _a + "/meta_comms")
    for f in sorted(glob.glob(_c + "/inbox/*.md")):
        try:
            text = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        named = set(re.findall(r"\b([AF]\d{2,3})(?:_[a-z0-9_]+)?\b", text))
        if len(named) >= 3 and not (named & have):
            print("THE SUBJECTS THIS ITEM NAMES ARE NOT IN THE PROJECT BOUND AT "
                  "/project: " + os.path.basename(f) + " names "
                  + ", ".join(sorted(named)[:8])
                  + ", and this project has none of them. The item may have been "
                  "written for another project. Do not write a result or a baseline "
                  "for subjects that are not here: say so and leave the item pending.")
SUBJ
# 3. The user's notes. Written straight into the agent's own folder while it was
#    busy, read by the Stop hook the moment a session would end, and read here too
#    for a note left while nothing was running (D-246).
# Where this agent's channels are. An agent that serves one project keeps them in its
# own folder; an agent that serves the domain has one pair for every project it works
# on, bound where the run command says (AGENT_COMMS).
C="${AGENT_COMMS:-}"
if [ -z "$C" ]; then
    C="$AGENT/comms"; [ -d "$C" ] || C="$AGENT/meta_comms"
fi
if [ -s "$C/NOTES.md" ]; then
    echo "THE USER LEFT NOTES FOR YOU, in $C/NOTES.md. A note is"
    echo "not an inbox item: it is something the user thought of while you were busy,"
    echo "and its decisions are not made for you. Deal with each one where it falls"
    echo "inside what you were already asked and allowed to do; ask the user when you"
    if [ -d "$C/outbox" ]; then
        echo "can, and write what you would need to $C/outbox/ when you cannot."
    else
        echo "can, and say in your reply what you would need when you cannot: this"
        echo "agent has no outbox, because nothing is above it (D-84)."
    fi
    echo "Move every note you have dealt with into $C/NOTES.done.md under the"
    echo "date, with one line saying what you did. Whatever stays in NOTES.md is still"
    echo "open, and you will be shown it again when this session ends."
    echo
    cat "$C/NOTES.md"
    echo
fi
# 2a. The decisions this agent put to the user: the ones they have answered, which this
#     session acts on and closes, and the ones still open, which it does not ask again.
#     The tool prints nothing where the agent has no asks folder.
if [ -f "$AGENT/.claude/hooks/asks.py" ]; then
    python3 "$AGENT/.claude/hooks/asks.py" --mine || true
fi
# 3. Where this agent's reading of its own past sessions is kept: the digests and the
#    roll-up in the agent's folder, which its repository tracks, and the conversation
#    copies and the transcripts in its Claude home, which no repository holds
#    (session-digest SDG-W13). The agent's folder is looked in first, so an agent
#    whose digests have not moved out of its Claude home still finds them.
DIGESTS=""
WORDS=""
# Claude Code names a home's project folder after the directory the session started
# in, with every slash a dash, so that name is tried before any glob: a home can hold
# the folders of several directories, and the first glob match is not always this one.
SLUG="${AGENT//\//-}"
for d in "$AGENT"/digests \
         "$AGENT"/claude_home/.claude/projects/"$SLUG"/digests \
         /claude_home/.claude/projects/"$SLUG"/digests \
         "$AGENT"/claude_home/.claude/projects/*/digests \
         /claude_home/.claude/projects/*/digests; do
    if ls "$d"/*.md >/dev/null 2>&1; then DIGESTS="$d"; break; fi
done
for w in "$AGENT"/claude_home/.claude/projects/"$SLUG"/words \
         /claude_home/.claude/projects/"$SLUG"/words \
         "$AGENT"/claude_home/.claude/projects/*/words \
         /claude_home/.claude/projects/*/words; do
    if [ -d "$w" ]; then WORDS="$w"; break; fi
done
[ -n "$WORDS" ] || WORDS="$(dirname "${DIGESTS:-$AGENT/digests}")/words"
# 3a. The roll-up: the one page this agent keeps over every digest of every session
#     of it, rewritten at each sleep. It is printed in full rather than pointed at,
#     because the whole of it is about two thousand tokens and it is what a session
#     would otherwise learn by reading pages of its own past (D-319).
for r in "$AGENT"/rollup.md \
         "$AGENT"/claude_home/.claude/projects/"$SLUG"/rollup.md \
         /claude_home/.claude/projects/"$SLUG"/rollup.md \
         "$AGENT"/claude_home/.claude/projects/*/rollup.md \
         /claude_home/.claude/projects/*/rollup.md; do
    [ -s "$r" ] || continue
    echo "WHAT YOUR PAST SESSIONS HAVE SETTLED, AND WHAT KEEPS CATCHING THEM"
    echo "One page over every digest of every session of this agent, kept at $r."
    echo "Every point ends with the digest and the turn it came from, so the way back runs"
    echo "from a point here, to that digest, to the conversation of the same name. Read a"
    echo "point's source before acting against it, and leave what a skill or a rule file"
    echo "already states out of it when you rewrite it."
    echo
    head -c 12000 "$r"
    if [ "$(wc -c < "$r")" -gt 12000 ]; then
        echo
        echo "(cut here: the rest is in $r)"
    fi
    echo
    break
done
# 3a-ii. An agent with digests and no roll-up has the habit available and has never
#        been told it is its. The line is printed where every session looks, rather
#        than written into seventeen rule files, and it stops being printed the moment
#        the page exists (D-321).
if [ -n "$DIGESTS" ] && [ ! -s "$(dirname "$DIGESTS")/rollup.md" ]; then
    echo "YOU KEEP NO ROLL-UP YET, AND YOU HAVE $(ls "$DIGESTS"/*.md | wc -l) DIGEST(S) TO MAKE ONE FROM."
    echo "A roll-up is the one page your next session reads instead of your digests: what"
    echo "your work has settled, what keeps catching you, and what is open, each point"
    echo "labelled with the digest and turn it came from. The session-digest skill says how"
    echo "to write it and what to leave out of it; write it at $(dirname "$DIGESTS")/rollup.md"
    echo "when the user tells you to go to sleep, or when the digest pass asks you to."
    echo
fi
# 3b. Where a past session of this agent is read. Nothing loads a conversation
#     into a session (D-274), so the one thing printed here is the order to look
#     in, and only once there is something to find.
if [ -n "$DIGESTS" ]; then
    echo "TO CATCH UP ON A PAST SESSION OF YOURS, READ THE DIGESTS FIRST: $DIGESTS"
    echo "holds one page per session, named <date>_<session>.md. The conversation it"
    echo "was written from is in $WORDS"
    echo "under the same name, and the full transcript is the .jsonl beside it. Read in"
    echo "that order and stop at the first that answers you; the transcript is the"
    echo "record, not the thing to read."
    echo
fi
# 3c. The agent's own ordered work, where it keeps one. A session asked what comes
#     next answers from this page rather than working the answer out again from the
#     repositories, which takes minutes and comes out slightly different each time.
if [ -s "$AGENT/WORKLIST.md" ]; then
    echo "WHAT YOU DO NEXT, IN ORDER, kept at $AGENT/WORKLIST.md."
    echo "Answer \"what's next\" from this page, and rewrite the item you finish before the"
    echo "session ends; an item it does not hold is one the next session cannot find."
    echo
    cat "$AGENT/WORKLIST.md"
    echo
fi
# 3d. How far this clone is from the origin it last saw. No agent image carries ssh,
#     so no session can fetch or push: the exchange between the machines is the user's
#     in both directions, and a session that says nothing about it leaves a change to a
#     shared file sitting until the user thinks of the push. A repository whose branch
#     has no upstream, which is every project's, prints nothing.
if git -C "$AGENT" rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1; then
    _counts="$(git -C "$AGENT" rev-list --left-right --count '@{u}...HEAD' 2>/dev/null)"
    _behind="$(printf '%s' "$_counts" | cut -f1)"
    _ahead="$(printf '%s' "$_counts" | cut -f2)"
    _gitdir="$(git -C "$AGENT" rev-parse --git-dir 2>/dev/null)"
    case "$_gitdir" in /*) ;; *) _gitdir="$AGENT/$_gitdir" ;; esac
    _fetched="unknown"
    if [ -f "$_gitdir/FETCH_HEAD" ]; then
        _fetched="$(date -r "$_gitdir/FETCH_HEAD" '+%-I:%M %p on %b %-d' 2>/dev/null \
                    | sed 's/AM/am/; s/PM/pm/' || echo unknown)"
    fi
    echo "THIS CLONE AND THE ORIGIN IT LAST SAW: ${_ahead:-0} commit(s) ahead, ${_behind:-0} behind, fetched $_fetched."
    if [ "${_ahead:-0}" != "0" ]; then
        echo "Nothing here can push: the image carries no ssh. Where you change a file another"
        echo "machine's clone also writes, say so in your reply and name the push, which is"
        echo "the user's to run."
        if [ -f "$AGENT/staged/push_repositories.sh" ]; then
            echo "On a login node: bash $AGENT/staged/push_repositories.sh"
        fi
    fi
    if [ "${_behind:-0}" != "0" ]; then
        echo "This clone is behind what it last saw of the origin: read what arrived before"
        echo "writing a shared file, and say in your reply that a pull is owed."
    fi
    echo
fi
# 4. Pending inbox items: an index of every item first, so a display that cuts the
#    output short still shows that each item exists and its priority; then each in full.
#
#    An item carrying a `machine:` line is for that machine alone. The Meta-Agent's
#    inbox is tracked in a repository every machine clones, so one queue reaches every
#    machine, and an item only one of them can do was printed in full to all of them:
#    two items for the cluster printed into every Mac session, which could do neither.
#    An item for another machine is listed with the machine it is for and not printed,
#    which is also what makes a name no machine answers to visible. An item that names
#    no machine is for any of them.
#
#    Where this machine has no name, which is AGENT_MACHINE unset, every item is printed
#    and the missing name is reported: an unnamed machine must not silently hide work.
d="$C/inbox"
ls "$d"/*.md >/dev/null 2>&1 || exit 0
HERE="$(printf '%s' "${AGENT_MACHINE:-}" | tr '[:upper:]' '[:lower:]')"
mine=()
elsewhere=()
for f in "$d"/*.md; do
    m=$(sed -n 's/^machine: *//p' "$f" | head -1 | tr -d '[:space:]' | tr '[:upper:]' '[:lower:]')
    if [ -z "$m" ] || [ -z "$HERE" ] || [ "$m" = "$HERE" ]; then
        mine+=("$f")
    else
        elsewhere+=("$f")
    fi
done
if [ "${#elsewhere[@]}" -gt 0 ]; then
    echo "${#elsewhere[@]} INBOX ITEM(S) ARE ADDRESSED TO ANOTHER MACHINE, and this machine is $HERE. They are named here so that none is invisible, and none is yours: leave each file where it is, do not take one, and do not append an outcome to one. Say so if one of them is work this machine could do after all."
    for f in "${elsewhere[@]}"; do
        m=$(sed -n 's/^machine: *//p' "$f" | head -1)
        t=$(sed -n 's/^title: *//p' "$f" | head -1)
        echo "  [for $m] $(basename "$f"): $t"
    done
    echo
fi
if [ -z "$HERE" ] && grep -q "^machine:" "$d"/*.md 2>/dev/null; then
    echo "THIS MACHINE HAS NO NAME, so every item below is printed whether or not it is for this machine, and an item for another machine is one you cannot do. The name reaches a session as AGENT_MACHINE, which the launcher sets from the machine: line of system/config.yaml. Say in your first reply that it did not."
    echo
fi
if [ "${#mine[@]}" -eq 0 ]; then
    exit 0
fi
echo "Meta-Agent inbox: ${#mine[@]} item(s) pending for this machine, listed here and then printed in full. Do those marked before-other-work first. If the text below is cut short, read each file in $d yourself. When one is done, append a \"## Outcome\" section to its file and move the file to $d/done/."
for f in "${mine[@]}"; do
    p=$(sed -n 's/^priority: *//p' "$f" | head -1)
    t=$(sed -n 's/^title: *//p' "$f" | head -1)
    echo "  [${p:-no priority}] $(basename "$f"): $t"
done
for f in "${mine[@]}"; do echo; echo "--- $f"; cat "$f"; done
"""


STOP_COMMAND = 'python3 "${CLAUDE_PROJECT_DIR:-/workspace}/.claude/hooks/session_stop.py"'

PROMPT_COMMAND = 'bash "${CLAUDE_PROJECT_DIR:-/workspace}/.claude/hooks/session_prompt.sh"'

# The prompt-time half of inbox delivery: every item that has arrived since this
# session started, named with its path and its title, alongside whatever the user has
# just typed. Each is named once per session, so a long conversation is not told twice.
PROMPT_SCRIPT = r'''#!/bin/bash
# Installed by the Meta-Agent's tools/inbox.py --install; edit there, not here.
# An item that lands while a session is already running is read by nobody: the
# session-start hook has run, a message sent into a running session is recorded nowhere, and there is no
# timer in a session. So the two moments a session can be told are the next prompt and
# the moment it would stop. This is the first.
AGENT="${CLAUDE_PROJECT_DIR:-}"
[ -n "$AGENT" ] || AGENT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
C="${AGENT_COMMS:-}"
if [ -z "$C" ]; then
    C="$AGENT/comms"; [ -d "$C" ] || C="$AGENT/meta_comms"
fi
# Claude Code sends this hook its JSON on stdin, and a heredoc below would replace
# stdin, so the JSON is read here and handed over as an argument.
INPUT="$(cat)"
python3 - "$C" "$INPUT" <<'INBOXPY'
import glob, hashlib, json, os, sys, tempfile
comms = sys.argv[1]
try:
    sid = (json.loads(sys.argv[2]) or {}).get("session_id") or "nosession"
except Exception:
    sid = "nosession"
safe = "".join(c for c in str(sid) if c.isalnum() or c in "-_")
seen_file = os.path.join(tempfile.gettempdir(), ".claude_inbox_named_" + safe)
try:
    seen = set(open(seen_file).read().split())
except OSError:
    seen = set()
# When this session began, so an item older than that is one the session-start hook
# already printed. Saying "arrived since this session started" of those was wrong, and
# an item the hook has already shown does not need the banner a new one needs.
started = 0.0
try:
    tp = (json.loads(sys.argv[2]) or {}).get("transcript_path") or ""
    started = os.path.getmtime(tp) if tp and os.path.exists(tp) else 0.0
    if started:
        with open(tp, encoding="utf-8", errors="replace") as fh:
            first = fh.readline()
        stamp = (json.loads(first) or {}).get("timestamp") if first.strip() else None
        if stamp:
            import datetime
            started = datetime.datetime.fromisoformat(
                stamp.replace("Z", "+00:00")).timestamp()
except Exception:
    started = 0.0
# The machine this session is on, and the machine an item is for. One inbox is shared
# between machines, the Meta-Agent's own, because it is tracked in a repository every
# machine clones; an item naming another machine is named once and is not this session's
# to take. An item naming no machine is for any of them.
HERE = (os.environ.get("AGENT_MACHINE") or "").strip().lower()


def machine_of(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for i, line in enumerate(fh):
                if i > 12:
                    break
                if line.startswith("machine:"):
                    return line.split(":", 1)[1].strip().lower()
    except OSError:
        pass
    return ""


fresh, older, elsewhere = [], [], []
for path in sorted(glob.glob(os.path.join(comms, "inbox", "*.md"))):
    key = hashlib.sha256(path.encode()).hexdigest()[:12]
    if key in seen:
        continue
    seen.add(key)
    named = machine_of(path)
    if HERE and named and named != HERE:
        elsewhere.append(path)
        continue
    try:
        when = os.path.getmtime(path)
    except OSError:
        when = 0.0
    (fresh if not started or when >= started else older).append(path)
if elsewhere:
    print(f"{len(elsewhere)} inbox item(s) here are addressed to another machine and are "
          f"not yours to take: " + ", ".join(os.path.basename(p) for p in elsewhere))
if older:
    print(f"{len(older)} inbox item(s) are still pending from before this session; the "
          "session-start hook printed them in full:")
    for path in older:
        print("  " + path)
if fresh:
    print("AN INBOX ITEM HAS ARRIVED SINCE THIS SESSION STARTED. It is an instruction "
          "from the Meta-Agent, and nothing else will tell you about it:")
    for path in fresh:
        title = ""
        try:
            for line in open(path, encoding="utf-8", errors="replace"):
                if line.startswith("title:"):
                    title = line.split(":", 1)[1].strip()
                    break
        except OSError:
            pass
        print("  " + path + ": " + title)
    print("Read each one in full, do what it asks before other work if it says so, then "
          "append an \"## Outcome\" section and move the file to inbox/done/.")
    try:
        with open(seen_file, "w") as fh:
            fh.write("\n".join(sorted(seen)) + "\n")
    except OSError:
        pass
INBOXPY
'''


# The Stop hook. Work a session started in the background dies when the session
# ends, because the container ends with it: on 2026-10-15 the Hess analysis
# agent authored its mutant-protein build, started it as a background task,
# said it would wait for the completion notification, and ended. An unattended
# session gets no further turn, so the run was killed in its first minutes and
# the job system recorded the session as COMPLETED. The prompt already said not
# to wait, which is why this is a guard and not another sentence (META-J10).
#
# A live background task is a process whose stdout or stderr is one of the
# session's own `tasks/*.output` files, and which is not this hook or a child
# of it. Claude's other children — MCP servers, the shell snapshot — do not
# write there, so there is nothing to special-case.
STOP_SCRIPT = r'''#!/usr/bin/env python3
# Installed by the Meta-Agent's tools/inbox.py --install; edit there, not here.
# Run by Claude Code directly, not through a shell: a heredoc would take the
# session id that arrives on this hook's stdin.
import glob
import json
import os
import re
import sys
import tempfile

# Claude Code gives this hook the session id on stdin, and stdin can be read
# once, so it is read here and both guards below use it.
try:
    _stdin = json.load(sys.stdin)
except Exception:
    _stdin = {}
SID = _stdin.get("session_id") or "nosession"
TRANSCRIPT = _stdin.get("transcript_path") or ""
SAFE = re.sub(r"[^A-Za-z0-9_-]", "", str(SID))
UNATTENDED = bool(os.environ.get("SLURM_JOB_ID"))


def block_once(name, text):
    """Hand the session `text` and give it one more turn. Once only: blocking
    twice is a loop no unattended session can leave."""
    mark = os.path.join(tempfile.gettempdir(), f".claude_{name}_{SAFE}")
    if os.path.exists(mark):
        return
    try:
        open(mark, "w").close()
    except OSError:
        pass
    print(text, file=sys.stderr)
    sys.exit(2)


def block_new_message(name, digest, text, limit=3):
    """Hand the session `text` once per message it sends, not once per session.

    This hook runs at the end of every turn, and in a conversation the reader
    reads every reply, not only the last one. Blocking the same message twice
    would be a loop, so the message that was blocked is remembered by its
    digest and let through on its second arrival; `limit` caps how many times
    one session can be stopped, so a session that cannot satisfy the check
    still finishes."""
    mark = os.path.join(tempfile.gettempdir(), f".claude_{name}_{SAFE}")
    seen = []
    try:
        seen = open(mark).read().split()
    except OSError:
        pass
    if digest in seen or len(seen) >= limit:
        return
    try:
        with open(mark, "a") as fh:
            fh.write(digest + "\n")
    except OSError:
        pass
    print(text, file=sys.stderr)
    sys.exit(2)


# The user's notes. They are written while this session is busy and are read
# the moment it would otherwise stop, which is the whole point: nothing
# forwards them and nothing waits for a restart (D-246).
# This agent's own folder, whatever path the run command bound it at: Claude Code's
# own name for the directory the session started in, then this script's own place
# under .claude/hooks/, then /workspace.
AGENT = os.environ.get("CLAUDE_PROJECT_DIR") or ""
if not AGENT:
    try:
        _here = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        _here = ""
    AGENT = (os.path.dirname(os.path.dirname(_here))
             if _here.endswith(os.sep + ".claude" + os.sep + "hooks") else "/workspace")
COMMS = os.environ.get("AGENT_COMMS") or (
    AGENT + "/comms" if os.path.isdir(AGENT + "/comms") else AGENT + "/meta_comms")
# An inbox item that arrived after this session started. Nothing can prompt a running
# session from outside and there is no timer in one, so the moment it would stop is the
# last chance to do an item written while it worked: otherwise the item waits for a
# session that may be hours away, and today three items waited that way. Only items
# newer than this session are named, so one left pending on purpose at the start is not
# handed back, and each is named once.
INBOX = COMMS + "/inbox"


def _session_started():
    """When this session started, from Claude Code's own session files; 0 when unknown."""
    import glob as _glob
    _dir = os.environ.get("CLAUDE_SESSIONS_DIR") or "/claude_home/.claude/sessions"
    for f in _glob.glob(_dir + "/*.json"):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        if d.get("sessionId") == SID:
            return (d.get("startedAt") or 0) / 1000
    return 0


# The machine this session is on. One inbox is shared between machines, the
# Meta-Agent's own, because it is tracked in a repository every machine clones, and an
# item for another machine must not hold this session open over work it cannot do.
_HERE = (os.environ.get("AGENT_MACHINE") or "").strip().lower()


def _machine_of(path):
    """The machine an item names, lowercased; empty where it names none."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for _i, _line in enumerate(fh):
                if _i > 12:
                    break
                if _line.startswith("machine:"):
                    return _line.split(":", 1)[1].strip().lower()
    except OSError:
        pass
    return ""


_started = _session_started()
_fresh = []
if _started:
    import glob as _g
    for _item in sorted(_g.glob(INBOX + "/*.md")):
        _named = _machine_of(_item)
        if _HERE and _named and _named != _HERE:
            continue
        try:
            if os.path.getmtime(_item) > _started:
                _fresh.append(_item)
        except OSError:
            continue
if _fresh:
    _titles = []
    for _item in _fresh:
        _title = ""
        try:
            for _line in open(_item, encoding="utf-8", errors="replace"):
                if _line.startswith("title:"):
                    _title = _line.split(":", 1)[1].strip()
                    break
        except OSError:
            pass
        _titles.append(f"  {_item}: {_title}")
    import hashlib
    # Once per set of items, not once per session, for the same reason as the notes
    # above: an item written after the first stop is one nothing else will mention.
    _fresh_digest = hashlib.sha1(
        "\n".join(_fresh).encode("utf-8", "replace")).hexdigest()[:12]
    block_new_message("inbox_arrived", _fresh_digest,
               "AN INBOX ITEM ARRIVED WHILE YOU WERE WORKING, AND YOU HAVE NOT READ IT.\n\n"
               + "\n".join(_titles)
               + "\n\nNothing else will tell you: the session-start hook ran before it was "
                 "written, and a message sent into a running session is recorded nowhere "
                 "and lost if the session ends first. Read each one in "
                 "full now and do what it asks, before this session ends. When one is done, "
                 "append an \"## Outcome\" section and move the file to inbox/done/. If it "
                 "asks for work this session cannot finish, say so in your reply and leave "
                 "the file where it is.")

# Whether this agent can start again. Only an agent that ships tools/check_restart.py
# has the check (the Meta-Agent does): it runs the launcher's own view of the binds, the
# image and the guard, because a start that fails after a change this session made is
# found by the user at the next start and not by anyone before it. Once per session.
_RESTART = AGENT + "/tools/check_restart.py"
if os.path.exists(_RESTART):
    import subprocess
    try:
        _r = subprocess.run([sys.executable, "-I", _RESTART], capture_output=True,
                            text=True, timeout=60)
        _bad = _r.stdout.strip() if _r.returncode else ""
    except Exception as _exc:
        _bad = f"the restart check itself failed: {_exc}"
    if _bad:
        block_once("restart_check",
                   "THIS AGENT WOULD NOT START AGAIN. The restart check found:\n\n" + _bad
                   + "\n\nFix it before this session ends, or say in your reply what is "
                     "broken and what the user must do. It runs once; the next stop is "
                     "allowed.")

NOTES = COMMS + "/NOTES.md"
try:
    _notes = open(NOTES, encoding="utf-8", errors="replace").read()
except OSError:
    _notes = ""
if _notes.strip():
    import hashlib
    # Once per note, not once per session. A note written after this session's first
    # stop would otherwise never be handed over, and the session would end with it
    # unread. The digest is of the notes themselves, so an unchanged file is quiet
    # and each new note stops the session once; the cap keeps a session that cannot
    # deal with a note from being held by it.
    _note_digest = hashlib.sha1(
        _notes.strip().encode("utf-8", "replace")).hexdigest()[:12]
    block_new_message("notes_guard", _note_digest,
               "THE USER LEFT NOTES FOR YOU WHILE YOU WERE WORKING, in "
               + NOTES + ". They are not instructions with their decisions "
               "already made, the way an inbox item is: they are things the "
               "user thought of and wants you to deal with when you are free. "
               "Read them now.\n\n" + _notes.strip() + "\n\n"
               "For each one: do it if it falls inside what this session was "
               "already asked and allowed to do"
               + ((": this session is unattended, so it cannot stop to ask "
                   "the user anything; for anything else, write what you would "
                   "need into " + COMMS + "/outbox/ and say so"
                   if os.path.isdir(COMMS + "/outbox") else
                   ": this session is unattended, so it cannot stop to ask the "
                   "user anything; for anything else, say in your final message "
                   "what you would need, which is this agent's only channel back "
                   "(D-84)")
                  if UNATTENDED else
                  ": this session is interactive, so ask the user when "
                  "something is unclear")
               + ". Then move every note you have dealt with out of NOTES.md "
               "into " + COMMS + "/NOTES.done.md, under the date, with one line "
               "saying what you did about it. A note left in NOTES.md is one "
               "you have not dealt with, and the next session will see it "
               "again. Say in your reply what the notes were and what you did.",
               limit=8)

# The ids in the message this session is about to send. The reader of a report
# wrote: "i can't ever know what those numbers refer to and i'll never have time
# to look them up." The rule is the communication-style skill's COM-L06 to
# COM-L11, and a rule alone did not hold: the report that drew that sentence was
# written by a session that had the skill in front of it. So the message is read
# before the reader gets it, by the checker that ships with the skill, and a
# message that cannot be resolved is handed back once (D-262).
STYLE = os.environ.get(
    "COMMUNICATION_STYLE_SKILL",
    AGENT + "/.claude/skills/communication-style/SKILL.md")
CHECKER = os.path.join(os.path.dirname(STYLE), "check_identifiers.py")
if TRANSCRIPT and os.path.exists(CHECKER):
    import hashlib
    import time

    def last_message():
        """The newest message text in the transcript, or ''."""
        out = ""
        try:
            with open(TRANSCRIPT, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    try:
                        entry = json.loads(line)
                    except Exception:
                        continue
                    if entry.get("type") != "assistant":
                        continue
                    body = (entry.get("message") or {}).get("content")
                    if isinstance(body, str):
                        text = body
                    else:
                        text = "".join(
                            b.get("text", "") for b in (body or [])
                            if isinstance(b, dict) and b.get("type") == "text")
                    if text.strip():
                        out = text
        except OSError:
            return ""
        return out

    # The message this turn produced reaches the transcript around the time this
    # hook runs, not before it: on 2026-10-17 a reply with a bare id was passed
    # and the same fault was reported a turn later, against text the reader had
    # already read. So the hook waits for a message it has not seen, up to two
    # seconds, and records what it has seen so a clean message is not waited for
    # again.
    SEEN = os.path.join(tempfile.gettempdir(), f".claude_id_seen_{SAFE}")

    def seen_digests():
        try:
            return open(SEEN).read().split()
        except OSError:
            return []

    _msg = ""
    for _attempt in range(9):
        _msg = last_message()
        _digest = hashlib.sha256(_msg.encode("utf-8", "replace")).hexdigest()[:16]
        if _msg.strip() and _digest not in seen_digests():
            break
        time.sleep(0.25)
    if _msg.strip():
        try:
            with open(SEEN, "a") as fh:
                fh.write(hashlib.sha256(
                    _msg.encode("utf-8", "replace")).hexdigest()[:16] + "\n")
        except OSError:
            pass
        # Only the guidance for what was found. Printing all eight every time made
        # the retry read like a rulebook, and the reader pays for a resent reply
        # already (COM-L17).
        GUIDANCE = [
            ("an id with no words",
             "- An id: the reader does not have the document it comes from and "
             "will not open it. Name the thing in a few words, then put the id "
             "in parentheses after them if it is any use at all (COM-L06).\n"),
            ("number that points into a list",
             "- A position in a list, such as 'requirement 7': say what that "
             "item actually says, because a position cannot be searched for.\n"),
            ("a time the reader has to convert",
             "- A time: give it in US Eastern with am or pm. A timestamp quoted "
             "as a record writes it keeps that form, in backticks or a block.\n"),
            ("formulaic phrase",
             "- A formulaic phrase: delete it, and give the measurement, the "
             "mechanism or the consequence in its place.\n"),
            ("a British spelling",
             "- A British spelling: write the American form. An identifier, a "
             "value a tool writes or a title quoted from a paper keeps its own "
             "spelling and sits in backticks (COM-V15, COM-V16).\n"),
            ("with no block to paste",
             "- Something to run with no block: put the whole thing in one "
             "fenced block, filled in, ready to paste, with one line above it "
             "saying what it does and where it runs.\n"),
            ("no place named",
             "- A block with no place named: say where it runs in bold above "
             "it, as on a login node, in an interactive session, as a batch "
             "job, in an agent session, or on your Mac.\n"),
            ("allocation the reader has to hold",
             "- Work in an allocation the reader holds: write it as a script "
             "and give the one sbatch line that submits it.\n"),
            ("too long for the terminal",
             "- A line too long for the terminal: shorten it, by changing "
             "directory first or putting the long path in a variable above.\n"),
            ("continuation the paste will not survive",
             "- A trailing backslash: the paste does not survive it. Shorten "
             "the line instead.\n"),
            ("message going on after it",
             "- A block with the message going on after it: move the block to "
             "the end. The reader acts from the bottom of the reply.\n"),
        ]

        def guidance_for(found):
            out = [g for key, g in GUIDANCE if key in found]
            return "".join(out) if out else "".join(g for _, g in GUIDANCE)

        import subprocess
        try:
            r = subprocess.run([sys.executable, CHECKER, "-"], input=_msg,
                               capture_output=True, text=True, timeout=30)
        except Exception:
            r = None
        if r is not None and r.returncode == 1 and r.stdout.strip():
            block_new_message(
                       "id_guard",
                       hashlib.sha256(_msg.encode("utf-8", "replace")).hexdigest()[:16],
                       "THE MESSAGE YOU ARE ABOUT TO SEND HAS PLACES THE "
                       "READER CANNOT FOLLOW.\n\n" + r.stdout.strip()
                       + "\n\nSend the message again with each one rewritten, "
                       "and keep everything else it said.\n"
                       + guidance_for(r.stdout)
                       + "If a place it names is a quotation of the fault "
                       "itself, which a report of a repair has to show, it is "
                       "the content rather than a reference to it (COM-L09) "
                       "and the check cannot tell the two apart: send the same "
                       "message again and it passes.\n"
                       "Next time, run " + CHECKER + " on the draft before "
                       "sending (COM-L17): one tool call, against a whole "
                       "reply the reader otherwise reads twice.")

    # Which session of this agent is speaking. Several can be open at once, one
    # writing and the rest reading, and a reply that signs with the agent's
    # plain name leaves the reader unable to tell which one answered. The slot
    # name and the role are both set when the session starts, so this is a
    # check, not a guess. The role is what decides: the primary holds a named
    # slot too, and signs with the agent's short name alone (COM-R03), so a
    # guard that compared the name with "primary" stopped every reply the
    # primary sent.
    _slot = os.environ.get("CLONE_NAME", "")
    _role = os.environ.get("CLONE_ROLE", "")
    if _msg.strip() and _slot and _role and _role != "primary":
        _first = _msg.strip().splitlines()[0]
        if _slot not in _first:
            block_new_message(
                "clone_name_guard",
                hashlib.sha256(_msg.encode("utf-8", "replace")).hexdigest()[:16],
                "THIS SESSION IS " + _slot + ", AND THE MESSAGE DOES NOT SAY "
                "SO.\n\nSeveral sessions of this agent can be open at once, and "
                "the reader cannot tell which one answered unless the first "
                "line says it. Send the message again with " + _slot + " in the "
                "opening line, after the agent's short name and before the "
                "run of = characters that brings the line to 69, and keep "
                "everything else it said.")

# The decision records of the agent whose folder this is, where it keeps them as
# one file of mappings. Two machines clone that file and each takes the highest
# number in it plus one, so the same number can be written twice on one day and
# neither session can see the other's (META-D16). Nothing else reads this file,
# so a malformed record is found by whoever next needs it. Said, never refused:
# the fault is in the repository rather than in the message, and a reply held
# back over it would be the wrong thing handed to the reader.
_records = os.path.join(AGENT, "QUESTIONS.yaml")
_records_check = os.path.join(AGENT, "tools", "questions_check.py")
if os.path.exists(_records) and os.path.exists(_records_check):
    import subprocess
    try:
        _r = subprocess.run([sys.executable, _records_check, "--records", _records],
                            capture_output=True, text=True, timeout=30)
    except Exception:
        _r = None
    if _r is not None and _r.returncode == 1 and _r.stdout.strip():
        print("THIS AGENT'S DECISION RECORDS HAVE A FAULT IN THEM:\n\n"
              + _r.stdout.strip()
              + "\n\nAn id two records carry is what two machines produce when "
              "neither has pulled: the record already pushed keeps the number and "
              "the one arriving second is renumbered, keeping its text, before it "
              "is pushed (META-D16). Fix it in QUESTIONS.yaml and say in your "
              "reply what you changed.", file=sys.stderr)

# Every process this hook is part of: itself, its ancestors (Claude, the
# session wrapper) and its own children. Anything else still writing into the
# session's tasks/ directory is background work the session started and has
# not finished.
me = os.getpid()
chain = {me}          # this hook and the processes it hangs from
pid = me
while pid > 1:
    try:
        m = re.search(r"^PPid:\s+(\d+)", open(f"/proc/{pid}/status").read(), re.M)
    except OSError:
        break
    if not m:
        break
    pid = int(m.group(1))
    chain.add(pid)

parent_of = {}
for p in glob.glob("/proc/[0-9]*"):
    q = int(p.split("/")[-1])
    try:
        m = re.search(r"^PPid:\s+(\d+)", open(f"{p}/status").read(), re.M)
    except OSError:
        continue
    if m:
        parent_of[q] = int(m.group(1))


def descends_from_me(q):
    # Only this hook's own subtree. Walking up to a *shared* ancestor would
    # exclude every background task too, since Claude is the parent of both.
    seen = 0
    while q in parent_of and seen < 64:
        q = parent_of[q]
        seen += 1
        if q == me:
            return True
    return False


try:
    hz = os.sysconf("SC_CLK_TCK")
except Exception:
    hz = 100
try:
    uptime = float(open("/proc/uptime").read().split()[0])
except OSError:
    uptime = 0.0

live = []
for p in sorted(glob.glob("/proc/[0-9]*"), key=lambda s: int(s.split("/")[-1])):
    q = int(p.split("/")[-1])
    if q in chain or descends_from_me(q):
        continue
    out = None
    for fd in ("1", "2"):
        try:
            tgt = os.readlink(f"{p}/fd/{fd}")
        except OSError:
            continue
        if "/tasks/" in tgt and tgt.endswith(".output"):
            out = tgt
            break
    if out is None:
        continue
    try:
        cmd = open(f"{p}/cmdline", "rb").read().replace(b"\0", b" ").decode(
            "utf-8", "replace").strip()
    except OSError:
        continue
    # the shell wrapper and the command it runs are one task; keep the command
    if cmd.startswith("/bin/bash -c source") and "shell-snapshots" in cmd:
        continue
    try:
        fields = open(f"{p}/stat").read().rsplit(") ", 1)[1].split()
        mins = max(0.0, (uptime - float(fields[19]) / hz)) / 60
    except (OSError, IndexError, ValueError):
        mins = 0.0
    live.append((q, mins, cmd[:160], out))

if not live:
    sys.exit(0)

lines = [f"  pid {q}, running {m:.0f} min: {c}  [output: {o}]"
         for q, m, c, o in live]
body = ("BACKGROUND WORK IS STILL RUNNING AND THIS SESSION IS ABOUT TO END:\n"
        + "\n".join(lines) + "\n"
        "When the session ends its container ends, and every process above is "
        "killed mid-run. Nothing it has not already written to disk survives, "
        "and the job system will record this session as COMPLETED, so the loss "
        "is silent.\n"
        "Heavy or long work belongs in the job system, which outlives the "
        "session that submits it; an unattended session never gets another turn "
        "in which to receive a result, so it must not wait for one. Either "
        "submit the work there and end, or stop the processes above deliberately "
        "and say in your report what you did and why. Do not poll and do not "
        "wait for a notification.")

unattended = UNATTENDED
if unattended:
    # Block once: the session gets one more turn to put the work where it
    # belongs.
    block_once("stop_guard", body)

# Second time, or an interactive session where a person can see the tasks:
# let it end, and leave a record the Meta-Agent reads.
print(body, file=sys.stderr)
ws = AGENT
outbox = os.path.join(ws, os.path.basename(COMMS), "outbox")
if unattended and os.path.isdir(outbox):
    import datetime as dt
    day = dt.date.today().isoformat()
    path = f"{outbox}/{day}_session_ended_with_background_work_running.md"
    if not os.path.exists(path):
        try:
            with open(path, "w") as fh:
                fh.write(
                    f"---\ntitle: A session ended while background work was "
                    f"still running\nfrom: session-stop guard\ndate: {day}\n"
                    f"kind: tooling\n---\n\n"
                    "The `Stop` guard asked this session once to put the work "
                    "below in the job system or stop it, and the session ended "
                    "with it still running. Whatever it had not written to disk "
                    "is lost.\n\n"
                    + "\n".join(lines) + "\n")
        except OSError:
            pass
sys.exit(0)
'''


# The shared skills every agent holds, whatever it does (`META-W06`): the way it
# writes to the user, how a session that is not the primary works, and how it digests
# its own sessions, which the job system's digest pass asks of each agent in turn.
# They are links into the skills collection, and an agent that gained one between
# sessions carried it untracked for five days, which is half of what stopped the
# Brudno trust loop on 2026-10-20 (D-318). `evaluator-conventions` is not here: it
# goes to evaluators only.
EVERY_AGENT_SKILLS = ("communication-style", "reader-clone", "session-checkouts", "session-digest")


def link_core_skills(ws: pathlib.Path):
    """Link the skills every agent holds, and say which paths to commit.

    The target root is taken from a link the repository already has, rather than
    written in here: an agent reads the collection at `/skills/core/`, this agent's
    own workspace reads it where its mounts put it, and a tool that assumed one of
    them would write a broken link into the other.
    """
    skills = ws / ".claude" / "skills"
    if not skills.is_dir():
        return [], "no .claude/skills/ here, so no skill was linked"
    root = None
    for link in sorted(skills.iterdir()):
        if link.is_symlink():
            target = pathlib.Path(os.readlink(link))
            if target.name == link.name and target.parent.name == "core":
                root = target.parent
                break
    if root is None:
        return [], "no link into a skills collection here, so none was added"
    made = []
    for name in EVERY_AGENT_SKILLS:
        at = skills / name
        if at.is_symlink() or at.exists():
            made.append(at)
            continue
        at.symlink_to(root / name)
        made.append(at)
    return made, f"skills every agent holds, linked from {root}"


def session_open_for(ws: pathlib.Path) -> str:
    """The job system's name for a session of this agent that is open, or "".

    A session of an agent reads its repository live, so a commit made underneath one
    changes what that session reports as its own code. The trust loop records each
    auditor's commit before its sessions start and reads any other commit in a result
    as the auditor having changed its code after it saw the copy, which turns a
    held-out run into a development record. This agent installed hooks into five
    auditors while exactly that loop was running (2026-10-20, D-319).

    The signal is the job system's spool rather than a live Claude home: a trust run
    gives each auditor a fresh home under the scratch root, so `live_sessions.py` sees
    nothing in the setup itself.
    """
    jobs = pathlib.Path(os.environ.get("JOBS_ROOT", "/managed/agent_resources/jobs"))
    site = jobs / "versions" / "current" / "site.yaml"
    if not site.is_file():
        return ""
    try:
        doc = yaml.safe_load(site.read_text()) or {}
    except (OSError, ValueError):
        return ""
    # A setup is matched by its directory name, and every agent that shares that name
    # is consulted rather than the first one found. The host's paths are not this
    # container's, so the whole path cannot be compared and neither can the parent
    # directory: the host keeps a project under `analyses/` where this container mounts
    # it under `projects/`. A project and its manager are both named after the project,
    # so this errs towards refusing while the other one of the pair is running, which
    # costs a commit at the next install and never a commit under a live session.
    target = pathlib.Path(str(ws).rstrip("/")).resolve().name
    for name, a in (doc.get("agents") or {}).items():
        setup = str((a or {}).get("setup") or "")
        if not setup:
            continue
        if pathlib.Path(setup.rstrip("/")).name != target:
            continue
        spool = jobs / "spool" / name
        for d in sorted(spool.glob("*/")) if spool.is_dir() else []:
            st = d / "status.yaml"
            if not (d / "job.yaml").is_file():
                continue
            try:
                state = (yaml.safe_load(st.read_text()) or {}).get("state") if st.is_file() else None
            except (OSError, ValueError):
                state = None
            if state in (None, "WAITING", "PENDING", "RUNNING"):
                return f"{name}/{d.name} is {state or 'queued'}"
    return ""


def commit_installed(ws: pathlib.Path, paths, what: str) -> str:
    """Commit exactly the paths this tool wrote, in the agent's own repository.

    What an installer writes into another agent's repository sits uncommitted until
    that agent's next session notices it, and some things read a tracked tree rather
    than the files: the trust loop refuses to start while an auditor's tree is dirty,
    because an auditor's code is held at its commit for the length of a run (D-62).
    Seven repositories carried this tool's own hooks uncommitted for five days, and
    the Brudno loop of 2026-10-20 stopped on them (D-318).

    Only these paths: `git add` and `git commit` are given them explicitly, so an
    agent's own unfinished work is neither staged nor committed. A repository that
    is not a Git tree, or a commit that will not go through, is reported and not
    raised: installing is the job, and the commit is how it is kept.
    """
    inside = subprocess.run(["git", "-C", str(ws), "rev-parse", "--show-toplevel"],
                            capture_output=True, text=True)
    if inside.returncode != 0:
        return f"not a Git repository, so nothing committed: {ws}"
    open_session = session_open_for(ws)
    if open_session and not os.environ.get("INBOX_COMMIT_ANYWAY"):
        return (f"a session of this agent is open ({open_session}), so the install is "
                f"left uncommitted: a commit under a running session changes the code "
                f"that session reports as its own. Install again when it has ended, or "
                f"set INBOX_COMMIT_ANYWAY=1 if you know this one does not care")
    rel = []
    for q in paths:
        q = pathlib.Path(q)
        try:
            rel.append(str(q.relative_to(ws)))
        except ValueError:
            rel.append(str(q))
    # A path the repository ignores is not this tool's to force in: the comms folder
    # is runtime state and stays out of Git under either name, and `git add` on an
    # ignored path fails the whole call rather than skipping it.
    keep = []
    for q in rel:
        ignored = subprocess.run(["git", "-C", str(ws), "check-ignore", "-q", "--", q],
                                 capture_output=True, text=True).returncode == 0
        if not ignored:
            keep.append(q)
    rel = keep
    if not rel:
        return "every path installed here is one the repository ignores; nothing to commit"
    add = subprocess.run(["git", "-C", str(ws), "add", "--", *rel],
                         capture_output=True, text=True)
    if add.returncode != 0:
        return f"git add refused, so nothing committed: {add.stderr.strip()[:200]}"
    staged = subprocess.run(["git", "-C", str(ws), "diff", "--cached", "--quiet", "--", *rel],
                            capture_output=True, text=True)
    if staged.returncode == 0:
        return "nothing to commit: the repository already holds what was installed"
    msg = (f"{what}\n\n"
           "Written by the Meta-Agent's tools/inbox.py and committed in the same\n"
           "action, so no tracked tree is left dirty by an install. Only the paths\n"
           "the tool wrote are in this commit.\n")
    done = subprocess.run(["git", "-C", str(ws), "commit", "-q", "-m", msg, "--", *rel],
                          capture_output=True, text=True)
    if done.returncode != 0:
        return f"git commit refused, so the install is uncommitted: {(done.stderr or done.stdout).strip()[:200]}"
    head = subprocess.run(["git", "-C", str(ws), "rev-parse", "--short", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    return f"committed {len(rel)} path(s) as {head}"


def install(ws: pathlib.Path, outbox: bool = True) -> None:
    """Create the comms folders and the SessionStart hook.

    `outbox` is False for the Meta-Agent's own workspace (D-84): an outbox exists so
    the agent above can read it, and nothing is above the Meta-Agent. `outbox.py`
    only ever globs the outbox of an agent under oversight, so one at the
    Meta-Agent's own root would have no reader at all.
    """
    c = comms_dir(ws)
    dirs = [c / "inbox" / "done", c / "clones"]
    if outbox:
        dirs.append(c / "outbox" / "resolved")
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
        (d / ".gitkeep").touch()
    settings = ws / ".claude" / "settings.json"
    settings.parent.mkdir(exist_ok=True)
    hook = ws / ".claude" / "hooks" / "session_start.sh"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text(HOOK_SCRIPT)
    stop_hook = ws / ".claude" / "hooks" / "session_stop.py"
    stop_hook.write_text(STOP_SCRIPT)
    style_hook = ws / ".claude" / "hooks" / "session_style.sh"
    style_hook.write_text(STYLE_SCRIPT)
    prompt_hook = ws / ".claude" / "hooks" / "session_prompt.sh"
    prompt_hook.write_text(PROMPT_SCRIPT)
    # The check-out hook and its tool go in beside the others, because an agent of a
    # project binds none of this folder. Both do nothing until `comms/checkouts/` exists.
    checkout_hook = ws / ".claude" / "hooks" / "session_checkout.py"
    checkout_tool = ws / ".claude" / "hooks" / "checkouts.py"
    checkout_hook.write_text((pathlib.Path(__file__).resolve().parent / "session_checkout.py").read_text())
    checkout_tool.write_text((pathlib.Path(__file__).resolve().parent / "checkouts.py").read_text())
    # The ask tool goes the same way, for the same reason: an agent of a project binds
    # none of this folder, and `--ask` and `--mine` are all it needs of the tool, each
    # reading only that agent's own folder.
    asks_tool = ws / ".claude" / "hooks" / "asks.py"
    asks_tool.write_text((pathlib.Path(__file__).resolve().parent / "asks.py").read_text())
    data = json.loads(settings.read_text()) if settings.exists() else {}
    hooks = data.setdefault("hooks", {})
    entries = hooks.setdefault("SessionStart", [])
    # One hook of each kind: an entry that runs the same script under an older path is
    # replaced rather than left beside the new one. Both scripts are named here,
    # because a command that changed is a command this installer no longer recognises
    # as its own, and an agent ran both the old and the new style hook when only the
    # start-up hook was matched.
    _ours = (HOOK_COMMAND, STYLE_COMMAND)
    _mine = ("Meta-Agent inbox", "session_start.sh", "session_style.sh")
    for e in entries:
        e["hooks"] = [h for h in e.get("hooks", [])
                      if not (any(k in h.get("command", "") for k in _mine)
                              and h.get("command") not in _ours)]
    entries[:] = [e for e in entries if e.get("hooks")]
    if not any(h.get("command") == HOOK_COMMAND
               for e in entries for h in e.get("hooks", [])):
        entries.append({"hooks": [{"type": "command", "command": HOOK_COMMAND}]})
    # the style hook first, so the rules are in front of the agent before the work is
    if not any(h.get("command") == STYLE_COMMAND
               for e in entries for h in e.get("hooks", [])):
        entries.insert(0, {"hooks": [{"type": "command", "command": STYLE_COMMAND}]})
    # An item that arrives mid-session is named with the next prompt the user types.
    prompts = hooks.setdefault("UserPromptSubmit", [])
    for e in prompts:
        e["hooks"] = [h for h in e.get("hooks", [])
                      if "session_prompt" not in h.get("command", "")
                      or h.get("command") == PROMPT_COMMAND]
    prompts[:] = [e for e in prompts if e.get("hooks")]
    if not any(h.get("command") == PROMPT_COMMAND
               for e in prompts for h in e.get("hooks", [])):
        prompts.append({"hooks": [{"type": "command", "command": PROMPT_COMMAND}]})

    stops = hooks.setdefault("Stop", [])
    for e in stops:
        e["hooks"] = [h for h in e.get("hooks", [])
                      if "session_stop" not in h.get("command", "")
                      or h.get("command") == STOP_COMMAND]
    stops[:] = [e for e in stops if e.get("hooks")]
    if not any(h.get("command") == STOP_COMMAND
               for e in stops for h in e.get("hooks", [])):
        stops.append({"hooks": [{"type": "command", "command": STOP_COMMAND}]})
    install_checkout_hooks(hooks)
    # No subagent fan-out in an interactive session either (D-54): an agent does its work in
    # one session and sends heavy compute to the job system. Unattended sessions get the same
    # rule from the broker's allow list; a re-grant for one agent is a deliberate edit here.
    deny = data.setdefault("permissions", {}).setdefault("deny", [])
    for tool in ("Task", "Agent"):
        if tool not in deny:
            deny.append(tool)
    settings.write_text(json.dumps(data, indent=2) + "\n")
    made = [str(inbox_dir(ws))]
    if outbox:
        made.append(str(outbox_dir(ws)))
    made += [str(hook), str(stop_hook), str(style_hook), str(prompt_hook)]
    print("installed: " + ", ".join(made)
          + f", and the SessionStart, UserPromptSubmit and Stop hooks in {settings}")
    linked, how = link_core_skills(ws)
    print(f"  {how}")
    print("  " + commit_installed(
        # Not the comms folders: they are runtime state and the repository ignores
        # them. What is committed is the code and the links this tool wrote.
        ws, [hook, stop_hook, style_hook, prompt_hook, checkout_hook, checkout_tool,
             asks_tool, settings, *linked],
        "The inbox folders, the session hooks and the shared skills, installed by the Meta-Agent"))


def install_checkout_hooks(hooks: dict) -> None:
    """Register the check-out hook for every event it answers, once each."""
    command = 'python3 "${CLAUDE_PROJECT_DIR:-/workspace}/.claude/hooks/session_checkout.py" '
    rows = (("PreToolUse", "Write|Edit|NotebookEdit", "edit"), ("PreToolUse", "Bash", "before"),
            ("PostToolUse", "Bash", "after"), ("Stop", None, "stop"),
            ("UserPromptSubmit", None, "prompt"))
    for event, matcher, word in rows:
        entries = hooks.setdefault(event, [])
        if any(h.get("command") == command + word for e in entries for h in e.get("hooks", [])):
            continue
        entry = {"hooks": [{"type": "command", "command": command + word}]}
        if matcher:
            entry = {"matcher": matcher, **entry}
        entries.append(entry)


def migrate(ws: pathlib.Path) -> None:
    """Move one agent from `meta_comms/` to `comms/`, and rewrite its hooks.

    One agent at a time, and never while a session of it is live: the hooks it
    is running hold the old path, and an agent whose folder moved under a live
    session stops seeing its own items. The tools read both names during the
    move (`comms.py`), so an agent that has not been moved is unaffected.
    """
    old_dir, new_dir = ws / OLD, ws / NEW
    if new_dir.is_dir() and old_dir.is_dir():
        sys.exit(f"both {old_dir} and {new_dir} exist: merge them by hand, "
                 "because which one the agent has been reading is not a guess "
                 "this tool should make")
    if new_dir.is_dir():
        print(f"already moved: {new_dir}")
    elif not old_dir.is_dir():
        sys.exit(f"neither {old_dir} nor {new_dir} exists: nothing to move")
    else:
        tracked = subprocess.run(
            ["git", "-C", str(ws), "ls-files", "--error-unmatch", OLD],
            capture_output=True, text=True).returncode == 0
        if tracked:
            subprocess.run(["git", "-C", str(ws), "mv", OLD, NEW], check=True)
        else:
            shutil.move(str(old_dir), str(new_dir))
        print(f"moved: {old_dir} -> {new_dir}")
    (new_dir / "clones").mkdir(parents=True, exist_ok=True)
    (new_dir / "clones" / ".gitkeep").touch()
    # The folder is runtime state and stays out of Git under either name. An
    # ignore list that still names only the old one would put every item, every
    # claim and every reader's workspace into the agent's next commit.
    ignore = ws / ".gitignore"
    if ignore.exists():
        text = ignore.read_text()
        if f"{NEW}/" not in text.split():
            lines = text.splitlines()
            for i, line in enumerate(lines):
                if line.strip() == f"{OLD}/":
                    lines[i] = f"{NEW}/"
                    break
            else:
                lines.append(f"{NEW}/")
            ignore.write_text("\n".join(lines) + "\n")
            print(f"ignored: {NEW}/ in {ignore}")
    install(ws, outbox=(new_dir / "outbox").is_dir())
    # The move and the ignore line, which `install` does not know about: its own
    # commit names only the paths it writes.
    print("  " + commit_installed(
        ws, [old_dir, new_dir, ws / ".gitignore"],
        "The comms folder moved to its new name, by the Meta-Agent"))


def check_title(title: str) -> None:
    """Refuse a title that would fit half the items in the inbox.

    An item's title is the whole of what the agent, and the user reading the
    outbox list, sees first. "The fix" names nothing here, because nearly every
    item is a fix (the reader, 2026-10-17; COM-L12 to COM-L14).
    """
    checker = pathlib.Path(
        "/workspace/.claude/skills/communication-style/check_identifiers.py")
    if not checker.exists():
        return
    sys.path.insert(0, str(checker.parent))
    try:
        from check_identifiers import check_names
    except Exception:
        return
    found = check_names([("item", "this one", title)])
    if found:
        sys.exit(f"the title {title!r} {found[0][2]}: name what is particular "
                 "to this item, what it acts on or where it is, so the agent "
                 "and the user can tell it from every other item (COM-L13)")


def check_machine(name: str) -> str:
    """The machine an item is for, in the form the hooks compare.

    A machine's name is one lowercase token, the value its own `system/config.yaml`
    carries and its launcher passes in as `AGENT_MACHINE`. A name no machine answers to
    would be an item no machine prints in full, so the spelling is checked where the
    item is written. The hooks list an item for another machine on every machine for the
    same reason."""
    if not name:
        return ""
    low = name.strip().lower()
    if not re.fullmatch(r"[a-z][a-z0-9_-]*", low):
        sys.exit(f"the machine name {name!r} is not one lowercase token: it is the name "
                 f"that machine's system/config.yaml carries, such as mac or longleaf")
    return low


def machine_of(path: pathlib.Path) -> str:
    """The machine an item is addressed to; empty where it is addressed to none."""
    try:
        head = path.read_text(encoding="utf-8", errors="replace").split("\n", 40)
    except OSError:
        return ""
    for line in head:
        if line.startswith("machine:"):
            return line.split(":", 1)[1].strip().strip('"\'')
    return ""


def add(ws: pathlib.Path, title: str, body: str, priority: str,
        machine: str = "") -> None:
    check_title(title)
    machine = check_machine(machine)
    today = dt.date.today().isoformat()
    slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:60]
    path = inbox_dir(ws) / f"{today}_{slug}.md"
    if path.exists():
        sys.exit(f"exists: {path}")
    # Which session wrote it. Several sessions of this agent can be open at
    # once, and an item queued by a reader is one whose reasoning lives in that
    # session's conversation; naming the session is how the agent that does it,
    # and the primary, can go and read why (D-272).
    slot = os.environ.get("CLONE_NAME", "")
    who = "meta-agent" + (f" ({slot})" if slot and slot != "primary" else "")
    # The machine this was written on, so an item can be answered where it came from.
    # An answer travels as a new item addressed back to that machine, because the item
    # it answers is closed into `done/` by the machine that did it and nobody reads a
    # closed item. A machine with no name writes no such line, which is the state its
    # own session reports at its start, and a malformed name writes none either rather
    # than refusing to write the item at all.
    sender = os.environ.get("AGENT_MACHINE", "").strip().lower()
    if not re.fullmatch(r"[a-z][a-z0-9_-]*", sender):
        sender = ""
    text = (f"---\ntitle: {title}\nfrom: {who}\n"
            + (f"from_machine: {sender}\n" if sender else "")
            + f"date: {today}\npriority: {priority}\n"
            + (f"machine: {machine}\n" if machine else "")
            + f"---\n\n{body.rstrip()}\n")
    path.write_text(text)
    print(f"added: {path}")


def title_of(path: pathlib.Path) -> str:
    """An item's own title, which is what names it to a reader; its file name otherwise."""
    try:
        head = path.read_text(encoding="utf-8", errors="replace").split("\n", 40)
    except OSError:
        return path.name
    for line in head:
        if line.startswith("title:"):
            return line.split(":", 1)[1].strip().strip('"\'')
    return path.name


def listing_all() -> None:
    """Every agent this session can see, and the items waiting in its inbox.

    The question behind it is who has to be started: an item reaches an agent only
    when a session of it begins, so an inbox with items and no session is work that
    has been written and not delivered.
    """
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from note import agents                       # the one discovery, read from components.yaml
    known = agents()
    rows = []
    for name, ws in sorted(known.items()):
        pending = sorted(inbox_dir(ws).glob("*.md"))
        rows.append((name, ws, pending))
    width = max((len(n) for n, _, _ in rows), default=10)
    total = 0
    for name, ws, pending in rows:
        total += len(pending)
        print(f"{name:<{width}}  {len(pending) if pending else '-':>3} open   {ws}")
        for p in pending:
            where = machine_of(p)
            print(f"{'':<{width}}       {title_of(p)}"
                  + (f"   [for {where}]" if where else ""))
    print(f"\n{total} open inbox item(s) across {len(rows)} agent(s); "
          f"an item is read only when a session of that agent starts")


def listing(ws: pathlib.Path) -> None:
    inbox = inbox_dir(ws)
    pending = sorted(inbox.glob("*.md"))
    done = sorted((inbox / "done").glob("*.md"))
    print(f"pending ({len(pending)}):")
    for p in pending:
        where = machine_of(p)
        print(f"  {p.name}" + (f"   [for {where}]" if where else ""))
    print(f"done ({len(done)}):")
    for p in done:
        print(f"  {p.name}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("workspace", type=pathlib.Path, nargs="?")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--install", action="store_true")
    ap.add_argument("--no-outbox", action="store_true",
                    help="do not create comms/outbox/ (the Meta-Agent's own workspace, D-84)")
    g.add_argument("--add", metavar="TITLE")
    g.add_argument("--list", action="store_true")
    g.add_argument("--all", action="store_true",
                   help="every agent's pending items, and where its inbox is")
    g.add_argument("--migrate", action="store_true",
                   help="move meta_comms/ to comms/ and rewrite the hooks; "
                        "one agent at a time, never while it has a live session")
    ap.add_argument("--body-file", type=pathlib.Path)
    ap.add_argument("--machine", default="",
                    help="the machine this item is for, such as mac or longleaf; "
                         "any machine where it is left out")
    ap.add_argument("--priority", default="before-other-work",
                    choices=["before-other-work", "when-convenient"])
    a = ap.parse_args()
    if a.all:
        listing_all()
        return
    if a.workspace is None:
        sys.exit("name the agent's workspace, or --all for every agent's")
    if not a.workspace.is_dir():
        sys.exit(f"not a directory: {a.workspace}")
    if a.install:
        install(a.workspace, outbox=not a.no_outbox)
    elif a.migrate:
        migrate(a.workspace)
    elif a.add:
        body = a.body_file.read_text() if a.body_file else sys.stdin.read()
        if not body.strip():
            sys.exit("empty body: pass --body-file or pipe the text on stdin")
        add(a.workspace, a.add, body, a.priority, a.machine)
    else:
        listing(a.workspace)


if __name__ == "__main__":
    main()
