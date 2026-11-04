#!/bin/bash
# Installed by the Meta-Agent's tools/inbox.py --install; edit there, not here.
# This agent's own folder, whatever path the run command bound it at: Claude Code's
# own name for the directory the session started in, and the directory two levels
# above this script where nothing names one. Every path below that belongs to this
# agent is derived from it, so one installer serves an agent bound at /workspace and
# an agent whose folder sits inside the project it works on.
AGENT="${CLAUDE_PROJECT_DIR:-}"
[ -n "$AGENT" ] || AGENT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export AGENT
# 1. Another session of this agent that was active in the last 30 minutes: it
#    holds the same binds and the same inbox, so two writers would race.
python3 - <<'PY'
import glob, json, os, re, sys, time
# This hook's own session: Claude Code names it on stdin, and its process is an
# ancestor of this one. Under Remote Control the stdin id can be the bridge's, so
# the process tree decides too.
try:
    me = json.load(sys.stdin).get("session_id")
except Exception:
    me = None
ancestors, pid = set(), os.getpid()
while pid > 1:
    try:
        m = re.search(r"^PPid:\s+(\d+)", open(f"/proc/{pid}/status").read(), re.M)
    except OSError:
        break
    if not m:
        break
    pid = int(m.group(1)); ancestors.add(pid)
now = time.time()
live = []
for f in glob.glob("/claude_home/.claude/sessions/*.json"):
    try:
        d = json.load(open(f))
    except Exception:
        continue
    if d.get("sessionId") == me or d.get("pid") in ancestors:
        continue
    age = (now - d.get("updatedAt", 0) / 1000) / 60
    if age < 30:
        started = time.strftime("%H:%M UTC", time.gmtime(d.get("startedAt", 0) / 1000))
        live.append(f"pid {d.get('pid')}, {d.get('status')}, active {age:.0f} min ago, started {started}")
if live:
    print("ANOTHER SESSION OF THIS AGENT MAY BE RUNNING: " + "; ".join(live)
          + ". It has the same binds and the same inbox. Do not write a result or take an "
          "inbox item until its file under /claude_home/.claude/sessions/ has stopped "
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
# 3a. The roll-up: the one page this agent keeps over every digest of every session
#     of it, rewritten at each sleep. It is printed in full rather than pointed at,
#     because the whole of it is about two thousand tokens and it is what a session
#     would otherwise learn by reading pages of its own past (D-319).
for r in "$AGENT"/claude_home/.claude/projects/*/rollup.md /claude_home/.claude/projects/*/rollup.md; do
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
for d in "$AGENT"/claude_home/.claude/projects/*/digests /claude_home/.claude/projects/*/digests; do
    ls "$d"/*.md >/dev/null 2>&1 || continue
    [ -s "$(dirname "$d")/rollup.md" ] && break
    echo "YOU KEEP NO ROLL-UP YET, AND YOU HAVE $(ls "$d"/*.md | wc -l) DIGEST(S) TO MAKE ONE FROM."
    echo "A roll-up is the one page your next session reads instead of your digests: what"
    echo "your work has settled, what keeps catching you, and what is open, each point"
    echo "labelled with the digest and turn it came from. The session-digest skill says how"
    echo "to write it and what to leave out of it; write it at $(dirname "$d")/rollup.md"
    echo "when the user tells you to go to sleep, or when the digest pass asks you to."
    echo
    break
done
# 3b. Where a past session of this agent is read. Nothing loads a conversation
#     into a session (D-274), so the one thing printed here is the order to look
#     in, and only once there is something to find.
for d in "$AGENT"/claude_home/.claude/projects/*/digests /claude_home/.claude/projects/*/digests; do
    ls "$d"/*.md >/dev/null 2>&1 || continue
    echo "TO CATCH UP ON A PAST SESSION OF YOURS, READ THE DIGESTS FIRST: $d"
    echo "holds one page per session, named <date>_<session>.md. The conversation it"
    echo "was written from is in ../words/ under the same name, and the full transcript"
    echo "is the .jsonl beside it. Read in that order and stop at the first that"
    echo "answers you; the transcript is the record, not the thing to read."
    echo
    break
done
# 4. Pending inbox items: an index of every item first, so a display that cuts the
#    output short still shows that each item exists and its priority; then each in full.
d="$C/inbox"
ls "$d"/*.md >/dev/null 2>&1 || exit 0
n=$(ls "$d"/*.md | wc -l)
echo "Meta-Agent inbox: $n item(s) pending, listed here and then printed in full. Do those marked before-other-work first. If the text below is cut short, read each file in $d yourself. When one is done, append a \"## Outcome\" section to its file and move the file to $d/done/."
for f in "$d"/*.md; do
    p=$(sed -n 's/^priority: *//p' "$f" | head -1)
    t=$(sed -n 's/^title: *//p' "$f" | head -1)
    echo "  [${p:-no priority}] $(basename "$f"): $t"
done
for f in "$d"/*.md; do echo; echo "--- $f"; cat "$f"; done
