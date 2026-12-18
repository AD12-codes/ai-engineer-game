#!/usr/bin/env bash
# Copy the course pages the game serves into ./course, so one git repo holds
# everything the Docker image needs. Run it after the course changes, then commit.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
src="${AEG_COURSE_DIR:-$here/../ai-engineer}"
[ -d "$src/lessons" ] || { echo "Course not found at $src"; exit 1; }
mkdir -p "$here/course"
rsync -a --delete "$src/index.html" "$src/lessons" "$src/reference" "$src/assets" "$src/setup" "$here/course/"
echo "Copied the course into $here/course ($(du -sh "$here/course" | cut -f1))"
