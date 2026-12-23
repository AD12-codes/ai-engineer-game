#!/usr/bin/env bash
# The course lives in ./course and is edited there. This script is only for
# importing a copy from somewhere else, and it REPLACES ./course with that copy,
# so it wants the source path spelled out.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
src="${1:-}"
if [ -z "$src" ]; then
  echo "The course is in $here/course and is edited there; there is nothing to sync."
  echo "To replace it with a copy from elsewhere: tools/sync-course.sh /path/to/course"
  exit 1
fi
[ -d "$src/lessons" ] || { echo "Course not found at $src"; exit 1; }
mkdir -p "$here/course"
rsync -a --delete "$src/index.html" "$src/lessons" "$src/reference" "$src/assets" "$src/setup" "$here/course/"
echo "Copied the course into $here/course ($(du -sh "$here/course" | cut -f1))"
