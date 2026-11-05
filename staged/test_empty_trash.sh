#!/usr/bin/env bash
# What `empty_trash.sh` removes and what it leaves, against a fixture tree.
#
# IN AN AGENT SESSION: bash /workspace/staged/test_empty_trash.sh
#
# It builds a tree in a temporary directory with a trash folder at each depth the real
# tree has one, runs the dry run and then the removal, and checks that every trash folder
# survives with nothing in it and that nothing outside one was touched.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SCRIPT="$HERE/empty_trash.sh"
pass=0; fail=0
ok()  { printf 'ok    %s\n' "$1"; pass=$((pass+1)); }
bad() { printf 'FAIL  %s\n' "$1"; fail=$((fail+1)); }
check() { if [[ "$2" == "$3" ]]; then ok "$1"; else bad "$1 (got '$2', wanted '$3')"; fi; }

TMP="$(mktemp -d)"
T="$TMP/tree"
mkdir -p "$T/meta/.trash/fold" "$T/analysis_agent_def/.trash/fold" \
         "$T/system/tools/.trash_fold_2026-11-05" \
         "$T/analyses/P/.trash" "$T/analyses/P/analysis/.trash" \
         "$T/analyses/Q/.trash" "$T/meta/docs" "$T/analyses/P/analysis/output"
echo "a discarded record" > "$T/meta/.trash/fold/HEAD"
echo "a retired library"  > "$T/analysis_agent_def/.trash/fold/DESCRIPTION"
for i in 1 2 3; do echo "recipe $i" > "$T/system/tools/.trash_fold_2026-11-05/tool$i.git"; done
echo "an old item"       > "$T/analyses/P/.trash/item.md"
echo "a dropped figure"  > "$T/analyses/P/analysis/.trash/figure.png"
# What must survive: a document, an output, and an empty trash folder.
echo "the design"        > "$T/meta/docs/layout.md"
echo "a result"          > "$T/analyses/P/analysis/output/result.yaml"

# --- the dry run removes nothing ------------------------------------------------------
out="$(TREE_ROOT="$T" bash "$SCRIPT" --dry-run 2>&1)"
check "the dry run names every trash folder" \
  "$(printf '%s' "$out" | grep -c "$T")" 6
check "and says nothing was removed" "$(printf '%s' "$out" | grep -c 'nothing was removed')" 1
check "and the files are all still there" "$(find "$T" -type f | wc -l)" 9

# --- the removal ----------------------------------------------------------------------
out="$(TREE_ROOT="$T" bash "$SCRIPT" 2>&1)"
check "the removal reports the count" "$(printf '%s' "$out" | grep -c '7 item(s) removed')" 1
check "every trash folder is still there" \
  "$(find "$T" -type d \( -name '.trash' -o -name '.trash_fold_*' \) | wc -l)" 6
check "and every one of them is empty" \
  "$(find "$T" -type d \( -name '.trash' -o -name '.trash_fold_*' \) -exec ls -A {} \; | wc -l)" 0
check "the document outside a trash folder survives" \
  "$(cat "$T/meta/docs/layout.md")" "the design"
check "so does the analysis output" \
  "$(cat "$T/analyses/P/analysis/output/result.yaml")" "a result"
check "and nothing else is left anywhere" "$(find "$T" -type f | wc -l)" 2

# --- a second run has nothing to do ---------------------------------------------------
out="$(TREE_ROOT="$T" bash "$SCRIPT" 2>&1)"
check "a second run removes nothing" "$(printf '%s' "$out" | grep -c '0 item(s) removed')" 1
check "and says each folder is empty already" "$(printf '%s' "$out" | grep -c 'empty already')" 6

echo
echo "$pass passed, $fail failed"
python3 -c "import shutil,sys; shutil.rmtree(sys.argv[1], ignore_errors=True)" "$TMP"
[[ "$fail" == 0 ]]
