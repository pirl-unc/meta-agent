#!/usr/bin/env bash
# Empty every trash folder in the tree, keeping the folders themselves.
#
# ON A LOGIN NODE, on the host and not in an agent session:
#
#     bash /vast/som/bgvincentlab/users/dbortone/agent_work/meta/staged/empty_trash.sh
#     bash .../empty_trash.sh --dry-run     # list what would go, remove nothing
#
# Why this is the user's to run. Every agent image carries a deny hook that refuses a
# recursive removal: an agent moves a file it wants gone into `.trash/` in its own
# workspace and the user empties it, so nothing an agent writes is removed by an agent.
# The hook allows one exception, a session emptying its own `/workspace/.trash/`, and the
# permission layer asks before even that.
#
# What it removes: the contents of each folder named `.trash` or `.trash_fold_<date>`
# under the tree, to a depth of four, which covers the two definition repositories, the
# shared tool store, each project and each of a project's agent folders. The folders
# themselves stay, because an agent's deny hook tells it to move files into one and a
# missing folder would leave it nowhere to put them.
set -euo pipefail
# The tree this empties. Overridable only so the self-test beside it can run against a
# fixture; a person running this names nothing.
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT="${TREE_ROOT:-$(cd "$HERE/../.." && pwd)}"
dry=0
[[ "${1:-}" == "--dry-run" ]] && dry=1

total=0
while read -r d; do
    n=$(ls -A "$d" | wc -l)
    size=$(du -sh "$d" | cut -f1)
    (( n == 0 )) && { printf 'empty already          %s\n' "$d"; continue; }
    printf '%-8s %3s item(s)   %s\n' "$size" "$n" "$d"
    total=$((total + n))
    if (( ! dry )); then
        # One `rm` per entry, named in full, so no glob reaches outside the folder.
        find "$d" -mindepth 1 -maxdepth 1 -print0 | xargs -0 --no-run-if-empty rm -rf --
    fi
done < <(find "$ROOT" -maxdepth 4 -type d \( -name ".trash" -o -name ".trash_fold_*" \) | sort)

if (( dry )); then
    echo
    echo "$total item(s) would go; nothing was removed. Run without --dry-run to empty them."
else
    echo
    echo "$total item(s) removed; every trash folder is still there and empty."
fi
