#!/usr/bin/env bash
# The guard's working tree: /workspace wherever nothing names one, and the folder
# AGENT_WORKDIR names where a run command sets it, which is how one image serves an
# agent whose setup is its workspace and an agent whose folder sits inside the project.
#
# Runs inside any agent container, against the guard script beside this file, so it
# needs no build: `bash tests/test_guard_workdir.sh`. Every case uses a mount this
# container already has, found from findmnt rather than named, and a case whose mount
# is missing here is skipped and counted.
set -uo pipefail

# The guard this test checks: the one named outright, then the repository's copy
# above tests/, then the copy packaged beside this file in a built image, then the
# installed one. The repository's copy comes first so that running the test from a
# checkout checks that checkout and not the image the session happens to run in.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GUARD="${GUARD:-}"
for cand in "$HERE/../agent_guard.sh" "$HERE/agent_guard.sh" /usr/local/bin/agent-guard; do
    [ -n "$GUARD" ] && break
    [ -r "$cand" ] && GUARD="$cand"
done
[ -n "$GUARD" ] && [ -r "$GUARD" ] || { echo "no agent_guard.sh to check"; exit 1; }
echo "checking $GUARD"

fails=0
skips=0

check() {   # <what it pins> <expected exit> <expected text or ""> [AGENT_WORKDIR]
    local what="$1" want="$2" text="$3" wd="${4-}" out status
    if [ -n "$wd" ]; then
        out="$(AGENT_WORKDIR="$wd" bash "$GUARD" --check 2>&1)"; status=$?
    else
        out="$(unset AGENT_WORKDIR; bash "$GUARD" --check 2>&1)"; status=$?
    fi
    if [ "$status" != "$want" ]; then
        echo "FAIL $what: exit $status, expected $want"; echo "$out" | sed 's/^/      /'
        fails=$((fails + 1)); return
    fi
    if [ -n "$text" ] && ! printf '%s' "$out" | grep -qF "$text"; then
        echo "FAIL $what: output does not say \"$text\""; echo "$out" | sed 's/^/      /'
        fails=$((fails + 1)); return
    fi
    echo "ok   $what"
}

# A read-write mount that is not the working tree: the test uses it as a tree the run
# command names, so the pass does not depend on this container's own layout.
rw_mount() {
    findmnt -rn -o TARGET,VFS-OPTIONS | awk '$2 ~ /(^|,)rw(,|$)/ {print $1}' \
        | grep -v '^/$\|^/workspace$\|^/claude_home\|^/dev\|^/proc\|^/sys\|^/tmp\|^/var/tmp\|^/etc\|^/run' \
        | while read -r m; do [ -f "$m/.allow_agent_work" ] && { echo "$m"; break; }; done
}

ro_mount() {
    findmnt -rn -o TARGET,VFS-OPTIONS | awk '$2 ~ /(^|,)ro(,|$)/ {print $1}' | head -1
}

# 1 and 2. The default, and /workspace named outright: both say the agent would
#    start, which is what makes the fallback safe. A container of the
#    one-folder-per-agent layout has no /workspace at all, and there the two cases
#    are skipped rather than failed: what they are about is the fallback, and that
#    container never takes it.
if findmnt -rn -o TARGET | grep -qx /workspace; then
    check "no AGENT_WORKDIR: /workspace is the tree" 0 "the agent would start"
    check "AGENT_WORKDIR=/workspace: unchanged" 0 "the agent would start" /workspace
else
    echo "skip the two /workspace cases: this container has no /workspace mount"
    skips=$((skips + 2))
fi

# 3. Another writable mount named: the guard checks that tree and not /workspace. This
#    is the one-folder-per-agent case, where the tree is /project/<agent>.
m="$(rw_mount)"
if [ -n "$m" ]; then
    check "a writable tree the run command names is accepted" 0 "the agent would start" "$m"
else
    echo "skip a writable tree the run command names: no writable mount with the sentinel here"
    skips=$((skips + 1))
fi

# 4. A path that is no mount at all: refused, and the message names that path rather
#    than /workspace, so a mistyped bind says what is wrong.
check "a tree that is not a mount point is refused" 64 "/opt is not a mount point" /opt

# 5. A read-only tree: refused. An agent that cannot write its own tree cannot work,
#    and the refusal is the same one /workspace got before.
m="$(ro_mount)"
if [ -n "$m" ]; then
    check "a read-only tree is refused" 64 "must be mounted read-write" "$m"
else
    echo "skip a read-only tree: no read-only mount here"
    skips=$((skips + 1))
fi

# 6. Where Claude starts: the guard cds into the tree before exec, so a session's
#    working directory is its own folder and not /workspace.
m="$(rw_mount)"
if [ -n "$m" ]; then
    out="$(AGENT_WORKDIR="$m" bash "$GUARD" --exec pwd 2>/dev/null)"
    if [ "$out" = "$m" ]; then
        echo "ok   the session starts in the tree the run command named"
    else
        echo "FAIL the session starts in the tree the run command named: pwd said \"$out\", expected \"$m\""
        fails=$((fails + 1))
    fi
else
    echo "skip the session starts in the tree the run command named: no writable mount here"
    skips=$((skips + 1))
fi

# 7. A file bound read-write: refused, unless the run command lists it in
#    AGENT_WRITABLE_FILES by name. A findmnt that adds one such mount to the real list
#    stands in for the bind, since no container here has one. The stand-in lives in a
#    mktemp folder under /tmp, which the container empties.
m="$(rw_mount)"
if [ -n "$m" ]; then
    fake="$(mktemp -d)"; file="$HERE/test_guard_workdir.sh"
    real="$(command -v findmnt)"
    cat > "$fake/findmnt" <<EOF
#!/usr/bin/env bash
"$real" "\$@"
case "\$*" in "-rn -o TARGET,VFS-OPTIONS") echo "$file rw,relatime" ;; esac
EOF
    chmod +x "$fake/findmnt"
    out="$(PATH="$fake:$PATH" AGENT_WORKDIR="$m" bash "$GUARD" --check 2>&1)"; status=$?
    if [ "$status" = 64 ] && printf '%s' "$out" | grep -qF "$file is a file bound read-write"; then
        echo "ok   a file bound read-write and not listed is refused"
    else
        echo "FAIL a file bound read-write and not listed is refused: exit $status"; echo "$out" | sed 's/^/      /'
        fails=$((fails + 1))
    fi
    out="$(PATH="$fake:$PATH" AGENT_WORKDIR="$m" AGENT_WRITABLE_FILES="/nowhere:$file" bash "$GUARD" --check 2>&1)"; status=$?
    if [ "$status" = 0 ]; then
        echo "ok   a file bound read-write and listed is accepted"
    else
        echo "FAIL a file bound read-write and listed is accepted: exit $status"; echo "$out" | sed 's/^/      /'
        fails=$((fails + 1))
    fi
    out="$(PATH="$fake:$PATH" AGENT_WORKDIR="$m" AGENT_WRITABLE_FILES="$file.other" bash "$GUARD" --check 2>&1)"; status=$?
    if [ "$status" = 64 ]; then
        echo "ok   a listing that only shares a prefix grants nothing"
    else
        echo "FAIL a listing that only shares a prefix grants nothing: exit $status"
        fails=$((fails + 1))
    fi
else
    echo "skip the file-bind cases: no writable mount with the sentinel here"
    skips=$((skips + 3))
fi

echo
if [ "$fails" -gt 0 ]; then
    echo "$fails case(s) failed, $skips skipped"
    exit 1
fi
echo "every case passed, $skips skipped"
