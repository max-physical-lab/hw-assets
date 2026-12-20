#!/bin/sh
# Run inside jobdesk. Builds and previews are local, never published here.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
choice=${1:?supply a model name or directory}
if [ ! -d "$choice" ] && [ -d "$here/$choice" ]; then choice=$here/$choice; fi
project=$(CDPATH= cd -- "$choice" && pwd)
lab="${LAB:-$here/../../../cad-sim-validation/lab}"
cd "$project"
test -f snapshots.sh || { echo "Missing snapshots.sh in $project" >&2; exit 1; }
mkdir -p out
name=$(basename "$project")
marker=$(mktemp out/.review.XXXXXX)
trap 'rm -f "$marker"' EXIT
# A failure must not leave a previous summary looking current.
rm -f out/review.png
run() {
    "$@" >>out/review.log 2>&1 || {
        echo "Failed: $* ($project/out/review.log)" >&2
        tail -n 16 out/review.log >&2
        exit 1
    }
}
: >out/review.log
run "$lab" cad "$project"
run sh snapshots.sh
printf '%s' "$name"
if [ out/mechanism.json -nt "$marker" ] && command -v jq >/dev/null; then
    jq -r '" | \(.status) | \([.parts[].solid_count] | add) solids | warnings=\(.warnings|length) skipped=\([.skipped_counts[]]|add // 0)"' out/mechanism.json
else
    echo " | build and snapshots complete"
fi
set --
for view in preview.png ./*.png; do
    [ "$view" != "./preview.png" ] && [ "$view" -nt "$marker" ] || continue
    set -- "$@" "$view"
done
if [ "$#" -gt 0 ] && command -v magick >/dev/null; then
    run magick montage "$@" -background '#f0f4fa' \
        -tile 2x -geometry '420x275+4+4' out/review.png
    echo "$project/out/review.png ($# views)"
else
    echo "See individual views in $project"
fi
echo "Log: $project/out/review.log"
