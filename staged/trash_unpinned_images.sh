#!/usr/bin/env bash
# Move the built agent images that nothing pins into the tree's trash, where the
# user's own empty_trash.sh reclaims the space.
#
# ON A LOGIN NODE, on the host and not in an agent session:
#
#     bash /vast/som/bgvincentlab/users/dbortone/agent_work/meta/staged/trash_unpinned_images.sh
#     bash /vast/som/bgvincentlab/users/dbortone/agent_work/meta/staged/trash_unpinned_images.sh --yes
#
# Without --yes it measures, prints what would move and what is live, and moves
# nothing. With --yes it moves each version into meta/.trash/, which no agent and no
# project reads; nothing is deleted until empty_trash.sh runs.
#
# Why this is the user's to run. Every agent binds images/versions read-only, the
# Meta-Agent's registry row included (MQ98: an agent writes nothing the host runs), so
# no session can move a built image however the work is queued. It is a login-node
# command rather than a batch job because each version holds fewer than thirty files
# and the move is a rename inside one filesystem.
#
# Which versions go is read from tools/pins.py when this runs, never listed here, so it
# cannot drift from the locks and the registries: pins.py reads every listed project's
# lock and every registry row, and a version it calls REMOVABLE is named by none of
# them. Two guards sit on top of that list:
#
#   - the newest version is kept whatever pins.py says. A release is built before any
#     lock moves to it, so the newest build is pinned by nothing for as long as it takes
#     the locks to follow, and that is not what META-V01's positive evidence means.
#   - pins.py must report every listed project's lock readable. An unmounted project is
#     unknown, not unused, and nothing goes while one cannot be read (META-V02).
#
# What it does not prove: that no running container was started from a version it moves.
# live_sessions.py is printed for the user to read before they pass --yes (META-V03). A
# version pinned by no registry row and no lock is one no session can be started from,
# and the move leaves the file in place under another name, so a container that holds
# one open keeps running.
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TREE=$(cd "$HERE/../.." && pwd)
V="$TREE/meta/agent_def/shared_resources/images/versions"
TRASH="$TREE/meta/.trash/images_unpinned_$(date +%Y%m%d)"
yes=0
[[ "${1:-}" == "--yes" ]] && yes=1

echo "== the locks and the registries, read by pins.py"
pins=$(python3 "$TREE/meta/tools/pins.py")
echo "$pins" | head -1

listed=$(echo "$pins" | sed -n '1s/^\([0-9]*\) project(s) listed.*/\1/p')
readable=$(echo "$pins" | sed -n '1s/.*, \([0-9]*\) of [0-9]* lock(s) readable.*/\1/p')
if [[ "$listed" != "$readable" ]]; then
    echo "REFUSED: $readable of $listed locks readable. An unmounted project is unknown,"
    echo "         not unused, so nothing goes while one cannot be read (META-V02)."
    exit 1
fi

newest="v$(cat "$TREE/meta/agent_def/shared_resources/images/VERSION")"
going=$(echo "$pins" | awk '
    /^image \(/ {in_image = 1; next}
    /^[a-z].*\(/ {in_image = 0}
    in_image && /REMOVABLE/ {gsub(":", "", $1); print $1}')

echo
echo "== what pins.py calls removable, and what is kept of it"
total=0
moving=()
for v in $going; do
    size=$(du -sh --apparent-size "$V/$v" 2>/dev/null | cut -f1)
    if [[ "$v" == "$newest" ]]; then
        echo "   $v  $size  kept: the newest release, built before any lock moved to it"
        continue
    fi
    echo "   $v  $size  moving"
    moving+=("$v")
    total=$((total + $(du -s --apparent-size --block-size=1M "$V/$v" | cut -f1)))
done
if [[ ${#moving[@]} -eq 0 ]]; then
    echo "   nothing to move"
    exit 0
fi
awk -v n="${#moving[@]}" -v m="$total" \
    'BEGIN {printf "   %d versions, %.1f GB in all\n", n, m / 1024}'

echo
echo "== the sessions that may be running right now, to read before --yes"
python3 "$TREE/meta/tools/live_sessions.py" || true

if [[ $yes -eq 0 ]]; then
    echo
    echo "Nothing was moved. Run it again with --yes to move the versions above into"
    echo "$TRASH, then reclaim the space with:"
    echo "    bash $TREE/meta/staged/empty_trash.sh"
    exit 0
fi

mkdir -p "$TRASH"
for v in "${moving[@]}"; do
    mv "$V/$v" "$TRASH/$v"
    echo "   moved $v into $TRASH"
done

echo
echo "== what is left in images/versions"
ls "$V"
echo
echo "Nothing is deleted yet. The space comes back with:"
echo "    bash $TREE/meta/staged/empty_trash.sh"
echo "Then regenerate the state and redraw the map:"
echo "    (in an agent session) python3 /workspace/tools/system_state.py"
