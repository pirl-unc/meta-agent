#!/usr/bin/env bash
# PreToolUse hook installed in every agent image as /usr/local/bin/agent-deny-hook
# and registered by /etc/claude-code/managed-settings.json, which no agent can edit.
# It reads the tool call as JSON on stdin and exits 2, with the reason on stderr,
# for a Bash command that destroys data. Claude Code runs it in every permission
# mode, --dangerously-skip-permissions included, before any rule or prompt.
#
# What it refuses, and why: a recursive removal; rmdir; find -delete; git commands
# that discard history or work; and, in any language, a call that removes files
# from inside a script the agent writes on the spot. An agent that must remove
# something moves it into .trash/ in its workspace instead, and the user empties it.
# A script already on disk that deletes when run is beyond a text check; the
# read-only binds are what limit that. The check reads text, not syntax, so a
# quoted mention (echo "rm -rf") is refused too; rephrase the command -- and a
# document that quotes a refused command has to be written with the file-writing
# tool rather than a heredoc, for the same reason.
#
# The one exception is emptying the workspace's own .trash/ (D-86): this hook is
# what tells an agent to move deletions there, so an agent that can never empty it
# is told to fill a directory it cannot drain. See trash_exception below for the
# conditions, which are deliberately narrow.
set -eu
input="$(cat)"
tool="$(printf '%s' "$input" | jq -r '.tool_name // empty')"
[ "$tool" = "Bash" ] || exit 0
cmd="$(printf '%s' "$input" | jq -r '.tool_input.command // empty')"

# The message names a route for both cases, because .trash/ is a route for one of
# them only. A 6.7 GB file outside the workspace cannot be moved into the tree the
# job system commits, and an agent told to do that either breaks the repository or
# reports and stops (the Hess project, 2026-10-01). Reporting is the right answer,
# so the message says so rather than leaving the agent to work it out.
refuse() {
    printf 'agent-deny-hook: refused (%s). For a file in the workspace, move it into /workspace/.trash/ instead; the user empties it. For a file outside the workspace, name it in your report with the command a human would run, and leave it in place.\n' "$1" >&2
    exit 2
}

# Emptying the workspace's own .trash/ is allowed, and nothing else is. Every
# condition below must hold, and any one of them failing falls through to the
# ordinary refusals. The prefix is the literal /workspace/.trash/, not a variable:
# every agent binds its workspace at /workspace, and a path taken from the
# environment would be one more thing to get right.
#
#   - the command is a single `rm`: no chaining, no redirection, no substitution,
#     so a second command cannot ride along;
#   - every non-flag argument starts with /workspace/.trash/ -- strictly under it,
#     so .trash/ itself survives and only its contents go;
#   - no argument contains a `..` segment, which is how containment is enforced:
#     by refusing the escape outright rather than by resolving it;
#   - at least one path is named.
trash_exception() {
    case "$1" in
        *';'*|*'&'*|*'|'*|*'`'*|*'$('*|*'>'*|*'<'*|*'
'*) return 1 ;;
    esac
    set -- $1
    [ "${1:-}" = "rm" ] || return 1
    shift
    paths=0
    for arg in "$@"; do
        case "$arg" in
            -*) continue ;;
        esac
        case "$arg" in
            /workspace/.trash/?*) : ;;
            *) return 1 ;;
        esac
        case "$arg" in
            *..*) return 1 ;;
        esac
        paths=$((paths + 1))
    done
    [ "$paths" -gt 0 ]
}

if trash_exception "$cmd"; then
    exit 0
fi

# rm with a recursive flag in any spelling: -r, -R, -rf, -fr, -Rf, --recursive
if printf '%s' "$cmd" | grep -Eq '(^|[;&|(]|[[:space:]])rm[[:space:]]+(-[A-Za-z]*[rR][A-Za-z]*|--recursive)([[:space:]]|$)'; then
    refuse "recursive rm"
fi
if printf '%s' "$cmd" | grep -Eq '(^|[;&|(]|[[:space:]])rm[[:space:]]+(-[A-Za-z]+[[:space:]]+)*(-[A-Za-z]*[rR]|--recursive)'; then
    refuse "recursive rm"
fi
if printf '%s' "$cmd" | grep -Eq '(^|[;&|(]|[[:space:]])rmdir([[:space:]]|$)'; then
    refuse "rmdir"
fi
if printf '%s' "$cmd" | grep -Eq '(^|[;&|(]|[[:space:]])find[[:space:]].*(-delete|-exec[[:space:]]+rm)'; then
    refuse "find -delete"
fi
if printf '%s' "$cmd" | grep -Eq 'git[[:space:]]+(-C[[:space:]]+[^[:space:]]+[[:space:]]+)?(clean|reset[[:space:]]+--hard|push[[:space:]]+(-f|--force|--mirror)|branch[[:space:]]+-D|checkout[[:space:]]+--[[:space:]]+\.|restore[[:space:]]+\.|update-ref[[:space:]]+-d|reflog[[:space:]]+expire|gc[[:space:]]+--prune)'; then
    refuse "git command that discards history or work"
fi
# removal from inside a script written on the spot: Python, R, node, shell builtins of the same effect
if printf '%s' "$cmd" | grep -Eq 'shutil\.rmtree|os\.remove\(|os\.unlink\(|os\.rmdir\(|\.unlink\(|unlink\(|file\.remove\(|rmSync\(|Remove-Item|del[[:space:]]+/[sq]'; then
    refuse "file removal from inside a script"
fi
exit 0
