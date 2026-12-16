#!/usr/bin/env bash
# The Git half of an image release, run inside a checked image by images_release_host.sh
# (D-106). The image definitions are one folder of the repository that holds them since
# the fold of the nested repositories (MQ96), so this works on the committed content of
# that folder: it shows every change since the newest released version, points out every
# %setup and %files section (the parts of a definition that run on the host or copy host
# files in), and asks. On yes it tags, exports the folder into versions/vX.Y.Z, and
# writes the version to --out for the host half to build. With --remove it removes a
# released version's folder and the images built in it, after asking.
#
# The review is a file-by-file comparison against the released copy, so it reads the same
# whether or not the history behind that copy still exists: a released copy names the
# commit it was exported from, and a commit that no longer resolves is reported rather
# than failing the release.
set -euo pipefail
yes=0; IMAGES=""; OUT=""; REMOVE=""
while (( $# )); do
    case "$1" in
        --yes) yes=1 ;;
        --images) IMAGES="$2"; shift ;;
        --out) OUT="$2"; shift ;;
        --remove) REMOVE="$2"; shift ;;
        *) echo "unknown argument $1" >&2; exit 2 ;;
    esac
    shift
done
[[ -n "$IMAGES" ]] || { echo "run this through 'bash release' in the images folder" >&2; exit 2; }
IMAGES="$(cd "$IMAGES" && pwd)"

ask() {
    (( yes )) && return 0
    local ok; read -r -p "$1 [y/N] " ok; [[ "$ok" == y ]]
}

if [[ -n "$REMOVE" ]]; then
    [[ "$REMOVE" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ && -d "$IMAGES/versions/$REMOVE" ]] || { echo "no released version $REMOVE" >&2; exit 1; }
    echo "The Meta-Agent checks that no project or running session uses a version before it asks for its removal."
    ls -la "$IMAGES/versions/$REMOVE"/*.sif 2>/dev/null || true
    ask "Remove $REMOVE and the images built in it? This cannot be undone." || { echo "not removed"; exit 1; }
    mkdir -p "$IMAGES/.trash" && mv "$IMAGES/versions/$REMOVE" "$IMAGES/.trash/$REMOVE.$(date +%Y%m%d%H%M%S)"   # empty .trash/ to reclaim the space
    echo "moved $REMOVE to $IMAGES/.trash/ (its tag stays)"
    exit 0
fi
[[ -n "$OUT" ]] || { echo "run this through 'bash release' in the images folder" >&2; exit 2; }

# The source folder: `source/` where it has been renamed, `repo/` while it still carries
# the name it had as a repository of its own.
SOURCE=""
for cand in source repo; do
    [[ -d "$IMAGES/$cand" ]] && { SOURCE="$IMAGES/$cand"; break; }
done
# The fold of the nested repositories left the definitions in the images folder itself,
# with no level between it and them, and VERSION there beside them. The export then
# takes that folder, and versions/ and proposed/ are untracked, so they stay out of it.
[[ -n "$SOURCE" || ! -f "$IMAGES/VERSION" ]] || SOURCE="$IMAGES"
[[ -n "$SOURCE" ]] || { echo "no image definitions in $IMAGES (source/, repo/, or VERSION in the folder itself)" >&2; exit 1; }
[[ -d "$IMAGES/versions" ]] || { echo "no versions/ folder in $IMAGES" >&2; exit 1; }

# Git must be able to read the repository that holds the source folder before any of its
# answers are trusted: an empty `git status` from a Git that cannot read the repository
# looks exactly like a clean working tree.
TOP="$(git -C "$SOURCE" rev-parse --show-toplevel 2>/dev/null || true)"
[[ -n "$TOP" ]] || { echo "Git cannot read a repository at $SOURCE from here; run 'bash release' on the host, which uses the image" >&2; exit 1; }
REL="${SOURCE#"$TOP"/}"
[[ "$REL" != "$SOURCE" ]] || { echo "$SOURCE is the root of its repository, not a folder inside one" >&2; exit 1; }

# What is released is what the repository has committed for that one folder. A definition
# left uncommitted is not in the export, so it would be released silently absent.
DIRTY="$(git -C "$TOP" status --porcelain --untracked-files=normal -- "$REL")"
[[ -z "$DIRTY" ]] || { echo "the source folder has uncommitted changes; commit them in $TOP first:" >&2; echo "$DIRTY" >&2; exit 1; }

VERSION="v$(git -C "$TOP" show "HEAD:$REL/VERSION" | tr -d '[:space:]')"
[[ "$VERSION" != v ]] || { echo "$REL/VERSION is empty in the commit being released" >&2; exit 1; }
TAG="images-$VERSION"
[[ ! -e "$IMAGES/versions/$VERSION" ]] || { echo "$IMAGES/versions/$VERSION already exists; raise VERSION in $REL" >&2; exit 1; }
! git -C "$TOP" rev-parse -q --verify "refs/tags/$TAG" >/dev/null || { echo "$TAG is already tagged; raise VERSION in $REL" >&2; exit 1; }
HEADC="$(git -C "$TOP" rev-parse HEAD)"

SNAP="$(mktemp -d)"; trap 'rm -rf "$SNAP"' EXIT
NEW="$SNAP/export"; mkdir -p "$NEW"
git -C "$TOP" archive "HEAD:$REL" | tar -x -C "$NEW"

# The newest released copy, which the review compares against: the version folders are
# named vX.Y.Z, so a version sort over them names it without asking Git anything.
prev="$(cd "$IMAGES/versions" && ls -d v*.*.* 2>/dev/null | sort -V | tail -1 || true)"
REVIEW="$SNAP/review.txt"
{
    echo "Release $VERSION of the agent images, from $TOP at $HEADC"
    echo "  source:   $REL"
    echo
    echo "== Parts of the definitions that run on the host or copy host files in"
    echo "   (%setup runs on the host as you; %files copies host paths into the image)"
    found=0
    for def in "$NEW"/*.def; do
        [[ -f "$def" ]] || continue
        if awk -v d="$(basename "$def")" '
            /^%/ { on = ($1 == "%setup" || $1 == "%files") }
            on { print d ": " $0; hit = 1 }
            END { exit !hit }' "$def"; then found=1; fi
    done
    (( found )) || echo "   none"
    echo
    if [[ -n "$prev" && -d "$IMAGES/versions/$prev" ]]; then
        echo "  replaces: $prev, the newest released version"
        prevc="$(tr -d '[:space:]' < "$IMAGES/versions/$prev/RELEASE_COMMIT" 2>/dev/null || true)"
        if [[ -n "$prevc" ]] && git -C "$TOP" cat-file -e "$prevc^{commit}" 2>/dev/null; then
            echo "== Commits touching $REL since $prev"
            git -C "$TOP" --no-pager log --reverse --format='%h %s' "$prevc..$HEADC" -- "$REL"
        else
            echo "== Commits: $prev names commit ${prevc:-none}, which this repository does"
            echo "   not have, so there is no commit list. Every change is in the comparison"
            echo "   below, which is read file by file and does not need the history."
        fi
        echo
        echo "== Every difference between $prev and what is about to be released"
        diff -ru -x RELEASE_COMMIT -x '*.sif' -x __pycache__ "$IMAGES/versions/$prev" "$NEW" || true
    else
        echo "  first release from this folder; the whole of it:"
        ( cd "$NEW" && find . -type f | sort )
    fi
} > "$REVIEW"
if [[ -t 0 && -t 1 ]] && command -v less >/dev/null 2>&1; then
    echo "The changes open in a pager: space pages, q returns here to answer."
    LESSOPEN= less -R "$REVIEW"
else
    cat "$REVIEW"
fi
echo
ask "Release $VERSION?" || { echo "not released; nothing was changed"; exit 1; }

# The tag goes first: it is the one step undone with a single command if anything below
# refuses, and it is what names this release in the repository that holds several.
export GIT_COMMITTER_NAME="${GIT_COMMITTER_NAME:-$(git -C "$TOP" log -1 --format=%an)}"
export GIT_COMMITTER_EMAIL="${GIT_COMMITTER_EMAIL:-$(git -C "$TOP" log -1 --format=%ae)}"
git -C "$TOP" tag -a "$TAG" -m "Agent images $VERSION" "$HEADC"
mkdir "$IMAGES/versions/$VERSION"   # a plain copy of the export, not a linked worktree (D-112)
cp -a "$NEW/." "$IMAGES/versions/$VERSION/"
echo "$HEADC" > "$IMAGES/versions/$VERSION/RELEASE_COMMIT"
echo "$VERSION" > "$OUT"
echo "released $VERSION at versions/$VERSION"
