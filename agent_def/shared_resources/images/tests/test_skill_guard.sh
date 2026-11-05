#!/usr/bin/env bash
# Self-test of agent_skill_guard.py: which loads it refuses (exit 2), which it lets
# through (exit 0), and what each event does to the session's log.
# Ends with "N expectation(s) failed".
cd "$(dirname "$0")/.."
GUARD=${SKILL_GUARD:-agent_skill_guard.py}
export TMPDIR=$(mktemp -d)
fail=0

run() { # json -> exit code of the guard
    printf '%s' "$1" | python3 "$GUARD" >/dev/null 2>&1
}
check() { # expected_rc label json
    local rc
    run "$3"; rc=$?
    if [ "$rc" -eq "$1" ]; then echo "ok   $2"; else echo "FAIL $2 (exit $rc, expected $1)"; fail=$((fail+1)); fi
}

S='"session_id":"s1","hook_event_name":"PreToolUse"'
SKILL='{'$S',"tool_name":"Skill","tool_input":{"skill":"communication-style"}}'
READ='{'$S',"tool_name":"Read","tool_input":{"file_path":"/skills/core/communication-style/SKILL.md"}}'
OTHER='{'$S',"tool_name":"Skill","tool_input":{"skill":"session-digest"}}'
PLUGIN='{'$S',"tool_name":"Skill","tool_input":{"skill":"anthropic-skills:docs"}}'
BASH='{'$S',"tool_name":"Bash","tool_input":{"command":"grep -n COM-R01 /skills/core/communication-style/SKILL.md"}}'
OTHERFILE='{'$S',"tool_name":"Read","tool_input":{"file_path":"/workspace/README.md"}}'

check 0 "the first load of a skill passes" "$SKILL"
check 2 "the second load of the same skill is refused" "$SKILL"
check 0 "a different skill still passes" "$OTHER"
check 2 "reading the file of a skill already loaded is refused too" "$READ"
check 0 "searching the file with a shell command is never touched" "$BASH"
check 0 "reading a file that is not a SKILL.md is never touched" "$OTHERFILE"
check 0 "a skill named by its plugin passes on its first load" "$PLUGIN"
check 2 "and is refused on its second, under the same name" "$PLUGIN"

# The session that keeps asking is let through, so no session is left unable to work.
run "$SKILL"; rc=$?
if [ "$rc" -eq 0 ]; then echo "ok   a third request for one skill is allowed"
else echo "FAIL a third request for one skill (exit $rc)"; fail=$((fail+1)); fi

# A read of the file by a session that has not loaded that skill is its first load.
check 0 "reading a SKILL.md the session has not loaded passes" \
    '{"session_id":"s2","hook_event_name":"PreToolUse","tool_name":"Read","tool_input":{"file_path":"/skills/core/session-digest/SKILL.md"}}'
check 2 "and the skill tool for that same skill is then refused" \
    '{"session_id":"s2","hook_event_name":"PreToolUse","tool_name":"Skill","tool_input":{"skill":"session-digest"}}'

# What each kind of start does to the log. A compacted session may have lost the text,
# so its log goes; a resumed one keeps the context it had, so its log stays.
run '{"session_id":"s2","hook_event_name":"SessionStart","source":"compact"}'
check 0 "a compacted session may load again" \
    '{"session_id":"s2","hook_event_name":"PreToolUse","tool_name":"Skill","tool_input":{"skill":"session-digest"}}'
run '{"session_id":"s2","hook_event_name":"SessionStart","source":"resume"}'
check 2 "a resumed session still holds what it loaded" \
    '{"session_id":"s2","hook_event_name":"PreToolUse","tool_name":"Skill","tool_input":{"skill":"session-digest"}}'
run '{"session_id":"s2","hook_event_name":"SessionStart","source":"startup"}'
check 0 "a session that starts holds nothing" \
    '{"session_id":"s2","hook_event_name":"PreToolUse","tool_name":"Skill","tool_input":{"skill":"session-digest"}}'

# One session's log is not another's.
check 0 "a second session loading the same skill passes" \
    '{"session_id":"s3","hook_event_name":"PreToolUse","tool_name":"Skill","tool_input":{"skill":"communication-style"}}'

# Nothing a hook is handed can stop the call it guards.
check 0 "a call with no readable input passes" 'not json at all'
check 0 "a call with no tool and no event passes" '{}'

python3 -c "import json; json.load(open('managed-settings.json'))" >/dev/null 2>&1 \
    && echo "ok   managed-settings.json parses" \
    || { echo "FAIL managed-settings.json"; fail=$((fail+1)); }
python3 - <<'PY' || fail=$((fail+1))
import json, sys
s = json.load(open("managed-settings.json"))
pre = s.get("hooks", {}).get("PreToolUse", [])
start = s.get("hooks", {}).get("SessionStart", [])
guard = [h for e in pre for h in e.get("hooks", []) if "agent-skill-guard" in h.get("command", "")]
cleared = [h for e in start for h in e.get("hooks", []) if "agent-skill-guard" in h.get("command", "")]
ok = bool(guard) and bool(cleared)
print(("ok   " if ok else "FAIL ") + "the settings register the guard on both events")
sys.exit(0 if ok else 1)
PY

rm -rf "$TMPDIR"
echo "$fail expectation(s) failed"
[ "$fail" -eq 0 ]
