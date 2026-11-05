#!/usr/bin/env bash
# The first prompt a session starts with: the guard hands Claude the prompt that does
# the inbox when items are pending and the run command passed no arguments. The channel
# folder is `comms/`, and was `meta_comms/` until the agents moved one at a time, so both
# names are read. Without this a session comes up at an empty prompt with its items
# printed into the context and nothing acting on them, which is a session that does
# nothing until someone types.
#
# Runs inside any agent container, against the guard script beside this file, so it
# needs no build: `bash tests/test_guard_inbox_prompt.sh`. The tree is a temporary
# folder, and `findmnt`, `mountpoint` and `claude` are stubbed, so the pass depends on
# nothing this container happens to mount and nothing it holds in its own inbox.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GUARD="${GUARD:-}"
for cand in "$HERE/../agent_guard.sh" "$HERE/agent_guard.sh" /usr/local/bin/agent-guard; do
    [ -n "$GUARD" ] && break
    [ -r "$cand" ] && GUARD="$cand"
done
[ -n "$GUARD" ] && [ -r "$GUARD" ] || { echo "no agent_guard.sh to check"; exit 1; }
echo "checking $GUARD"

fails=0
PROMPT="Do the pending Meta-Agent inbox items printed above"

# A tree the guard accepts: a folder with the sentinel, reported as a read-write mount
# point of its own by the stubs, with no other mount in the list to check.
stubs() {   # <tree>: a PATH directory holding the three stubs, printed
    local tree="$1" dir real
    dir="$(mktemp -d)"
    real="$(command -v findmnt)"
    cat > "$dir/findmnt" <<EOF
#!/usr/bin/env bash
case "\$*" in
  "-rn -o TARGET,VFS-OPTIONS")   echo "$tree rw,relatime" ;;
  "-T $tree -n -o VFS-OPTIONS")  echo "rw,relatime" ;;
  *)                             exec "$real" "\$@" ;;
esac
EOF
    cat > "$dir/mountpoint" <<EOF
#!/usr/bin/env bash
[ "\${2:-}" = "$tree" ] || [ "\${1:-}" = "$tree" ]
EOF
    cat > "$dir/claude" <<'EOF'
#!/usr/bin/env bash
printf 'claude got %s argument(s): %s\n' "$#" "$*"
EOF
    chmod +x "$dir/findmnt" "$dir/mountpoint" "$dir/claude"
    echo "$dir"
}

run() {     # <item folder or ""> [claude arguments...]: what the stubbed claude printed
    local folder="$1"; shift
    local tree dir
    tree="$(mktemp -d)"
    : > "$tree/.allow_agent_work"
    printf '# a rule file\n' > "$tree/CLAUDE.md"
    if [ -n "$folder" ]; then
        mkdir -p "$tree/$folder"
        printf -- '---\ntitle: something to do\n---\n' > "$tree/$folder/2026-11-02_item.md"
    fi
    dir="$(stubs "$tree")"
    # AGENT_SESSION is set in the session running this test, and the guard refuses a
    # session inside a session, so the case runs without it.
    env -u AGENT_SESSION PATH="$dir:$PATH" AGENT_WORKDIR="$tree" HOME="$tree" \
        bash "$GUARD" "$@" 2>/dev/null
}

check() {   # <what it pins> <expected text in the stub's line> <item folder> [arguments...]
    local what="$1" want="$2"; shift 2
    local out
    out="$(run "$@")"
    if printf '%s' "$out" | grep -qF "$want"; then
        echo "ok   $what"
    else
        echo "FAIL $what: claude was started as \"$out\", which does not say \"$want\""
        fails=$((fails + 1))
    fi
}

# 1. The channel folder every agent has now.
check "an item in comms/inbox starts Claude with the prompt that does it" \
      "$PROMPT" comms/inbox

# 2. The older name, for an agent whose folder has not moved.
check "an item in meta_comms/inbox does the same" \
      "$PROMPT" meta_comms/inbox

# 3. No item: no prompt, so a session someone drives comes up waiting for them.
check "an empty inbox leaves the session waiting" \
      "claude got 0 argument(s)" ""

# 4. A run command that passed its own prompt keeps it: the broker's unattended
#    sessions and a session started against a named task both arrive this way.
check "arguments the run command passed are not replaced" \
      "claude got 1 argument(s): write up five results" comms/inbox "write up five results"

echo
if [ "$fails" -gt 0 ]; then
    echo "$fails case(s) failed"
    exit 1
fi
echo "every case passed"
