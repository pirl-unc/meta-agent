#!/usr/bin/env bash
# Self-test for add_rstudio_names.sh, against a home of its own.
#
#     bash tools/test_add_rstudio_names.sh
#
# What it pins is what the user's own ~/.Rprofile is worth: the line arrives once however
# often the script is run, what was in the file before is kept beside it, and the line
# carries the interactive guard, without which every Rscript and every batch job would
# read the registries.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPT="$HERE/add_rstudio_names.sh"
fails=0

check() {       # <what it pins> <condition as a command>
    local what="$1"; shift
    if "$@"; then
        echo "ok   $what"
    else
        echo "FAIL $what"
        fails=$((fails + 1))
    fi
}

home="$(mktemp -d)"
HOME="$home" bash "$SCRIPT" >/dev/null
check "a home with no .Rprofile gets one" test -f "$home/.Rprofile"
check "the line it writes names the file RStudio loads" \
      grep -q "rprofile_agents.R" "$home/.Rprofile"
check "the line it writes defines nothing outside an interactive session" \
      grep -q "if (interactive())" "$home/.Rprofile"

before="$(wc -l < "$home/.Rprofile")"
HOME="$home" bash "$SCRIPT" >/dev/null
after="$(wc -l < "$home/.Rprofile")"
check "running it again adds nothing" test "$before" = "$after"

# A home whose .Rprofile is the user's own work: it is kept, and kept beside itself.
home2="$(mktemp -d)"
echo 'options(stringsAsFactors = FALSE)' > "$home2/.Rprofile"
HOME="$home2" bash "$SCRIPT" >/dev/null
check "what the file held before is still in it" \
      grep -q "stringsAsFactors" "$home2/.Rprofile"
check "and a copy of what it was is beside it" \
      bash -c 'ls "$1"/.Rprofile.bak.* >/dev/null 2>&1' _ "$home2"

# The script is run on a machine that may not hold the file it points at.
home3="$(mktemp -d)"
empty="$(mktemp -d)"
cp "$SCRIPT" "$empty/"
HOME="$home3" bash "$empty/add_rstudio_names.sh" >/dev/null 2>&1
check "it writes nothing where the R file is not beside it" test ! -f "$home3/.Rprofile"

echo
if [ "$fails" -gt 0 ]; then
    echo "$fails case(s) failed"
    exit 1
fi
echo "every case passed"
