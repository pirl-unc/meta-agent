#!/usr/bin/env bash
# Every file a definition's %files section names must exist in the worktree, and
# must have an absolute destination. Run it here, outside any image:
#
#     bash tests/test_definition_files.sh
#
# A missing source is otherwise found by a build, twenty to forty minutes in, and
# each definition now ships ten files, the pins among them (D-159). %files is a
# list of pairs and not a script, so this reads it as one.
cd "$(dirname "$0")/.."
fail=0
for def in agent_base.def agent_r.def agent_raft.def; do
    [ -r "$def" ] || { echo "FAIL no $def"; fail=$((fail+1)); continue; }
    n=0
    bad=0
    while read -r src dst rest; do
        case "$src" in ''|'#'*) continue;; esac
        n=$((n+1))
        [ -e "$src" ] || { echo "FAIL $def: no $src in the worktree"; bad=$((bad+1)); }
        case "$dst" in
            /*) ;;
            *) echo "FAIL $def: $src has no absolute destination"; bad=$((bad+1));;
        esac
        [ -z "$rest" ] || { echo "FAIL $def: $src $dst has a third field"; bad=$((bad+1)); }
    done < <(awk '/^%files/ {inside = 1; next} /^%/ {inside = 0} inside' "$def")
    fail=$((fail + bad))
    [ "$bad" -gt 0 ] \
        || echo "ok   $def: $n file(s), each present with an absolute destination"
done
echo "$fail expectation(s) failed"
exit $fail
