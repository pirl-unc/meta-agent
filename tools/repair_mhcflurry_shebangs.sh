#!/bin/sh
# Gives a pinned tool-store install's console scripts the relocatable header
# the interpreter's own scripts (pip, 2to3, idle3) already carry, so they stop
# naming an absolute interpreter path that a move of the store invalidated.
#
# Run on a login node, on the host, not in an agent session:
#   sh tools/repair_mhcflurry_shebangs.sh [VERSION_DIR]
#
# It changes only files whose first line is an absolute shebang under the
# version directory's own python/bin, keeps a copy of each under scratch/,
# and prints every file it changed. Running it twice changes nothing the
# second time.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
store=$root/system/tools
version_dir=${1:-$store/mhcflurry/versions/v2.3.14}
bin_dir=$version_dir/python/bin
meta=$root/meta
backup=${REPAIR_BACKUP_DIR:-$meta/scratch/shebangs_$(date +%Y%m%dT%H%M%S)}

[ -d "$bin_dir" ] || { echo "No such directory: $bin_dir" >&2; exit 1; }

changed=0
for f in "$bin_dir"/*; do
  [ -f "$f" ] || continue
  first=$(head -c 200 "$f" | head -1)
  case $first in
    '#!/'*/python/bin/python*) ;;
    *) continue ;;
  esac
  interpreter=$(basename "${first#\#!}")
  mkdir -p "$backup"
  cp -p "$f" "$backup/"
  {
    echo '#!/bin/sh'
    printf "'''exec' \"\$(dirname -- \"\$(realpath -- \"\$0\")\")/%s\" \"\$0\" \"\$@\"\n" "$interpreter"
    echo "' '''"
    tail -n +2 "$f"
  } > "$f.repaired"
  chmod --reference="$f" "$f.repaired"
  mv "$f.repaired" "$f"
  echo "repaired: $(basename "$f") -> $interpreter"
  changed=$((changed + 1))
done

if [ "$changed" -gt 0 ]; then
  echo "$changed file(s) repaired; originals in $backup"
else
  echo "0 file(s) repaired; every script already names an interpreter beside it"
fi
