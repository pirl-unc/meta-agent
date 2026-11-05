#!/usr/bin/env bash
# End-to-end self-test of a clone-aware launcher, against a stub container
# command. It builds the same sequence a run script does: claim a slot, furnish
# a reader's workspace, rewrite the binds, start the container, give the slot
# back. What it pins is that the arguments reaching the container are the ones
# the role calls for, and that the slot is free again afterwards.
#
# Apptainer is not run here, and cannot be: this container has no Apptainer in
# it. The stub stands in for it and records its arguments.
#
#     bash /workspace/tools/test_clone_launch.sh
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
failed=0
ok()   { echo "ok    $1"; }
fail() { echo "FAIL  $1"; failed=$((failed + 1)); }

tmp="$(mktemp -d)"
AGENT="$tmp/meta_agent"
mkdir -p "$AGENT/comms/inbox/done" "$AGENT/claude_home/.claude/projects/-workspace/memory" "$AGENT/.claude/skills"
cp "$HERE"/clones.py "$HERE"/comms.py "$HERE"/clone_setup.py "$HERE"/inbox.py "$HERE"/checkouts.py "$HERE"/session_checkout.py \
   "$HERE"/clone_names.yaml "$HERE"/clone_prelude.sh "$AGENT/" 2>/dev/null
mkdir -p "$AGENT/tools" && mv "$AGENT"/{clones.py,comms.py,clone_setup.py,inbox.py,checkouts.py,session_checkout.py,clone_names.yaml,clone_prelude.sh} "$AGENT/tools/"
echo "# the agent's own rules" > "$AGENT/CLAUDE.md"

# The stub container command: it writes down what it was given and exits 0.
mkdir -p "$tmp/bin"
cat > "$tmp/bin/apptainer" <<'STUB'
#!/usr/bin/env bash
{ echo "ENV CLONE_NAME=${CLONE_NAME:-} CLONE_ROLE=${CLONE_ROLE:-}"; echo "$@"; } \
    >> "$RECORD"
STUB
chmod +x "$tmp/bin/apptainer"
export PATH="$tmp/bin:$PATH"
# The slot names are the reader's to change, so this test names its own
# theme rather than inheriting whatever clone_names.yaml says today.
export CLONE_THEME=ordinal

# The launcher, written here as a run script writes it.
launch() {
    export RECORD="$1"
    ( set -euo pipefail
      source "$AGENT/tools/clone_prelude.sh"
      export CLONES_PY="$AGENT/tools/clones.py"
      INBOX_ROOTS=("$AGENT")
      clone_claim "$AGENT" "$AGENT/claude_home" >/dev/null || exit 1
      BINDS=(--bind "$AGENT:/workspace:rw" --bind "$AGENT/claude_home:/claude_home:rw"
             --bind "$tmp/spool:/jobs/spool:rw")
      if [ "$CLONE_ROLE" != primary ]; then
          BINDS+=(--bind "$AGENT:/meta_agent:ro")
          python3 "$AGENT/tools/clone_setup.py" "$AGENT" "$CLONE_WORKSPACE" \
              --name "$CLONE_NAME" --agent Meta \
              --memory-at "$CLONE_HOME/.claude/projects/-workspace/memory" \
              >/dev/null || exit 1
      fi
      clone_binds BINDS
      if [ "$CLONE_ROLE" != primary ] && [ -d "$AGENT/claude_home/.claude/projects/-workspace/memory" ]; then
          BINDS+=(--bind "$AGENT/claude_home/.claude/projects/-workspace/memory:/claude_home/.claude/projects/-workspace/memory:ro")
      fi
      # The shape every run script now uses: the release runs from a trap, and
      # the container's status is captured rather than left to `set -e`, which
      # used to end the script on the `apptainer run` line and leave the slot
      # claimed for hours (D-285).
      clone_give_back() {
          python3 "$AGENT/tools/clones.py" release "$AGENT" "$CLONE_NAME" \
              >/dev/null 2>&1 || true
      }
      trap clone_give_back EXIT HUP INT TERM
      status=0
      APPTAINERENV_CLONE_NAME="$CLONE_NAME" CLONE_NAME="$CLONE_NAME" \
      CLONE_ROLE="$CLONE_ROLE" apptainer run "${BINDS[@]}" image.sif || status=$?
      exit $status
    )
}

launch "$tmp/first.txt"
first="$(cat "$tmp/first.txt")"
case "$first" in
  *"CLONE_NAME=primary"*) ok "the first launch runs as the primary" ;;
  *) fail "the first launch runs as the primary: $first" ;;
esac
case "$first" in
  *"$AGENT:/workspace:rw"*) ok "and gets the agent's own workspace, writable" ;;
  *) fail "and gets the agent's own workspace, writable" ;;
esac

# The slot was given back at the end of the first launch, so the second launch
# is the primary again. Two at once is the case that matters: hold the first.
python3 "$AGENT/tools/clones.py" claim "$AGENT" --home "$AGENT/claude_home" \
    --theme "$CLONE_THEME" >/dev/null
launch "$tmp/second.txt"
second="$(cat "$tmp/second.txt")"
case "$second" in
  *"CLONE_NAME=secondary"*) ok "a launch while one is held becomes the next slot" ;;
  *) fail "a launch while one is held becomes the next slot: $second" ;;
esac
case "$second" in
  *"$AGENT:/workspace:rw"*) fail "a reader does not get the agent's workspace writable" ;;
  *) ok "a reader does not get the agent's workspace writable" ;;
esac
case "$second" in
  *"clones/secondary/workspace:/workspace:rw"*) ok "it gets its own workspace instead" ;;
  *) fail "it gets its own workspace instead: $second" ;;
esac
case "$second" in
  *"/jobs/spool:ro"*) ok "the job spool is read-only, so it starts nothing" ;;
  *) fail "the job spool is read-only, so it starts nothing" ;;
esac
case "$second" in
  *"$AGENT/comms/inbox:$AGENT/comms/inbox:rw"*) ok "and the agent's inbox is writable, which is its one door" ;;
  *) fail "and the agent's inbox is writable, which is its one door" ;;
esac
if [ -f "$AGENT/comms/clones/secondary/workspace/CLAUDE.md" ]; then
    ok "a reader's workspace is furnished with rules of its own"
else
    fail "a reader's workspace is furnished with rules of its own"
fi
if grep -q "secondary" "$AGENT/comms/clones/secondary/workspace/CLAUDE.md" 2>/dev/null; then
    ok "which name the session it belongs to"
else
    fail "which name the session it belongs to"
fi
case "$second" in
  *"memory:/claude_home/.claude/projects/-workspace/memory:ro"*)
      ok "the user's standing preferences are there, read-only" ;;
  *) fail "the user's standing preferences are there, read-only" ;;
esac
if grep -q "the agent's own rules" "$AGENT/comms/clones/secondary/workspace/CLAUDE.md" 2>/dev/null; then
    ok "and the agent's own rules are inlined, not pointed at"
else
    fail "and the agent's own rules are inlined, not pointed at"
fi
if [ -f "$AGENT/comms/clones/secondary/claim.previous.yaml" ]; then
    ok "and the slot is given back when the session ends"
else
    fail "and the slot is given back when the session ends"
fi

# No credentials file is bound into a session, read-write or read-only, in either
# role: the image guard refuses a file bound read-write, which stopped every session
# of every agent from starting, and a read-only one cannot take the refreshed token
# Claude Code writes partway through (D-312). A login sitting in the resources tree
# is read by nothing here.
export AGENT_RESOURCES_DIR="$tmp/resources"
mkdir -p "$AGENT_RESOURCES_DIR/login"
printf '{"claudeAiOauth":{}}\n' > "$AGENT_RESOURCES_DIR/login/.credentials.json"
printf 'a-long-lived-token\n' > "$AGENT_RESOURCES_DIR/login/oauth_token"
python3 "$AGENT/tools/clones.py" release "$AGENT" primary >/dev/null 2>&1 || true
python3 "$AGENT/tools/clones.py" release "$AGENT" secondary >/dev/null 2>&1 || true
launch "$tmp/login_primary.txt"
lp="$(cat "$tmp/login_primary.txt")"
case "$lp" in
  *".credentials.json"*) fail "the primary binds no credentials file: $lp" ;;
  *) ok "the primary binds no credentials file, although a login sits in the resources tree" ;;
esac
case "$lp" in
  *"CLAUDE_CODE_OAUTH_TOKEN"*) fail "and no token is exported into it: $lp" ;;
  *) ok "and no token is exported into it" ;;
esac
launch "$tmp/login_reader.txt"
lr="$(cat "$tmp/login_reader.txt")"
case "$lr" in
  *".credentials.json"*) fail "a reader binds no credentials file either: $lr" ;;
  *) ok "a reader binds no credentials file either" ;;
esac
if [ -e "$AGENT/claude_home/.claude/.credentials.json" ]; then
  fail "and nothing is left in the slot's own home as a mount point"
else
  ok "and nothing is left in the slot's own home as a mount point"
fi
unset AGENT_RESOURCES_DIR
python3 "$AGENT/tools/clones.py" release "$AGENT" primary >/dev/null 2>&1 || true
python3 "$AGENT/tools/clones.py" release "$AGENT" secondary >/dev/null 2>&1 || true

# A container that fails gives the slot back all the same, and the launcher
# passes its status on. `set -e` used to end the run script on that line, and
# the slot it was holding stayed claimed until the silence window ran out: that
# is how three slots of this agent were still held hours after their sessions
# had gone (D-285).
cat > "$tmp/bin/apptainer" <<'ANGRY'
#!/usr/bin/env bash
echo "the container failed" >&2
exit 7
ANGRY
chmod +x "$tmp/bin/apptainer"
python3 "$AGENT/tools/clones.py" release "$AGENT" primary >/dev/null 2>&1 || true
python3 "$AGENT/tools/clones.py" release "$AGENT" secondary >/dev/null 2>&1 || true
launch "$tmp/failed.txt" 2>/dev/null
code=$?
if [ "$code" = 7 ]; then
  ok "a failing container's status is the launcher's own"
else
  fail "a failing container's status is the launcher's own: got $code"
fi
free_now="$(python3 "$AGENT/tools/clones.py" list "$AGENT" --theme "$CLONE_THEME" | head -1)"
case "$free_now" in
  *"free  1. primary"*) ok "and the slot it held is free again, not waiting out the window" ;;
  *) fail "and the slot it held is free again, not waiting out the window: $free_now" ;;
esac

echo
if [ "$failed" -gt 0 ]; then echo "$failed check(s) failed"; exit 1; fi
echo "every check passed"
