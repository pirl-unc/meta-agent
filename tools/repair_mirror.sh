#!/usr/bin/env bash
# Let one repository's mirror follow a rewritten history, without losing the
# chain it already holds. Name the repository as the first argument.
#
# Run on the host:
#   bash /vast/som/bgvincentlab/users/dbortone/agent_work/meta/tools/repair_mirror.sh skills
#   bash /vast/som/bgvincentlab/users/dbortone/agent_work/meta/tools/repair_mirror.sh contracts
#
# Why this exists. The broker's mirror pass fetches with no `+` in its refspec,
# so a rewritten history is rejected and logged rather than mirrored over
# (broker.py, mirror_pass). A repository whose master was rewritten, by an
# amended commit or a reset, therefore rejects every pass from then on, every
# ten minutes, with one line in broker.log that nothing reads. The contracts
# repository did it before 2026-10-16; the skills repository did it on
# 2026-10-17, by two amended commits.
#
# What it does, in order, and it stops rather than guessing:
#   1. reads the mirror directory and the image from mirror.yaml, so no path is
#      hardcoded here;
#   2. prints the mirror's master, the live master, and whether one contains the
#      other;
#   3. refuses if the mirror's master is already an ancestor of the live one,
#      because then the rejection has another cause and forcing would hide it;
#   4. keeps the mirror's current master as a dated branch before touching it;
#   5. force-fetches, inside the agent image, because the host's Git cannot open
#      these repositories (they use the worktree extension);
#   6. prints both tips again.
#
# Written by the Meta-Agent, 2026-10-16, generalised 2026-10-17 after the same
# fault appeared in a second repository. It cannot be run from a container:
# this session sees neither the mirror directory nor apptainer, so every step
# prints what it is about to do and the script stops on the first failure.
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TREE=$(cd "$HERE/../.." && pwd)
JOBS=$TREE/meta/agent_def/shared_resources/jobs
WHICH="${1:-}"
# The fold of the nested repositories left three kinds of repository and no others:
# meta, a domain's definitions, and one per project (MQ96). The shared skills, the image
# definitions, the job system, its tuning records, the contract and the analysis libraries
# are folders of the first two now, so naming one of them here names the repository that
# holds it.
[ -n "$WHICH" ] || { echo "name the repository: meta, a domain's definitions (analysis_agent_def), a project key, or a path" >&2; exit 2; }
case "$WHICH" in
    /*)            SRC="$WHICH" ;;
    meta|skills|images|jobs|tuning)   SRC=$TREE/meta ;;
    *_agent_def)   SRC=$TREE/$WHICH ;;
    contracts|agent_analysis_r)       SRC=$TREE/analysis_agent_def ;;
    *)             SRC=$TREE/analyses/$WHICH ;;
esac
[ -d "$SRC" ] || { echo "no such repository: $SRC" >&2; exit 1; }
KEEP="rewritten-$(date +%Y-%m-%d)"
echo "=== repairing the mirror of $SRC"

[ -f "$JOBS/mirror.yaml" ] || { echo "no $JOBS/mirror.yaml" >&2; exit 1; }
read -r MIRROR_DIR IMAGE < <(python3 - "$JOBS/mirror.yaml" <<'PY'
import sys, yaml
c = yaml.safe_load(open(sys.argv[1])) or {}
print(c.get("dir", ""), c.get("image", ""))
PY
)
[ -n "$MIRROR_DIR" ] && [ -d "$MIRROR_DIR" ] || { echo "mirror dir not found: $MIRROR_DIR" >&2; exit 1; }
[ -n "$IMAGE" ] && [ -f "$IMAGE" ] || { echo "image not found: $IMAGE" >&2; exit 1; }

# The broker's own naming: the source path with its leading slash dropped and
# every remaining slash doubled into an underscore pair (mirror_name in
# broker.py). Underscores already in the path are left alone.
NAME="$(printf '%s' "${SRC#/}" | sed 's|/|__|g').git"
TARGET="$MIRROR_DIR/$NAME"
[ -d "$TARGET" ] || { echo "mirror not found: $TARGET" >&2; echo "  the broker names it from the source path; list $MIRROR_DIR and pass the right one by editing SRC" >&2; exit 1; }

# `--pwd /`: without it Apptainer tries the host's home directory, which no bind
# brings in, and every git call prints a warning about changing the working directory
# that has nothing to do with the repair (2026-10-17).
git_in() { apptainer exec --containall --no-mount home,cwd,hostfs,bind-paths --pwd / \
    --bind "$MIRROR_DIR:$MIRROR_DIR:rw" --bind "$SRC:$SRC:ro" "$IMAGE" git "$@"; }

echo "=== 1. what each side holds"
MIRROR_TIP="$(git_in -C "$TARGET" rev-parse master)"
LIVE_TIP="$(git_in -C "$SRC" rev-parse master)"
echo "  mirror master: $MIRROR_TIP  $(git_in -C "$TARGET" log -1 --format=%s master)"
echo "  live   master: $LIVE_TIP  $(git_in -C "$SRC" log -1 --format=%s master)"

if [ "$MIRROR_TIP" = "$LIVE_TIP" ]; then
    echo "=== they are the same commit; nothing to repair."
    exit 0
fi

echo "=== 2. is the mirror's master already an ancestor of the live one?"
if git_in -C "$SRC" merge-base --is-ancestor "$MIRROR_TIP" "$LIVE_TIP" 2>/dev/null; then
    cat >&2 <<'STOP'
  Yes. A plain fetch would fast-forward, so the rejection is not a rewritten
  history and forcing it would hide whatever the real cause is. Stopping.
  Read the rejection in the broker log and tell the Meta-Agent what it says.
STOP
    exit 1
fi
echo "  No: the histories diverged, which is the rewrite this repairs."
echo "  commits the mirror holds that the live repository does not:"
git_in -C "$TARGET" log --oneline "$MIRROR_TIP" --not "$LIVE_TIP" | sed 's/^/    /' || true

echo "=== 3. keep what the mirror holds, as $KEEP"
if git_in -C "$TARGET" rev-parse --verify --quiet "refs/heads/$KEEP" >/dev/null; then
    echo "  already there: $KEEP"
else
    git_in -C "$TARGET" branch "$KEEP" master
    echo "  created: $KEEP -> $MIRROR_TIP"
fi

echo "=== 4. force the fetch, the way the broker fetches but with +"
git_in -C "$TARGET" fetch --no-prune --force "$SRC" \
    '+refs/heads/*:refs/heads/*' '+refs/tags/*:refs/tags/*'

echo "=== 5. where it stands now"
echo "  mirror master: $(git_in -C "$TARGET" rev-parse master)"
echo "  kept chain:    $KEEP -> $(git_in -C "$TARGET" rev-parse "$KEEP")"
echo
echo "The next mirror pass should report 0 rejected. If it rejects again, the"
echo "live repository was rewritten a second time, and that is worth telling the"
echo "Meta-Agent: a repository under release should not be having its history"
echo "rewritten at all."
