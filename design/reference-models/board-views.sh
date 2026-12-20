#!/bin/sh
# Source this from a board's snapshots.sh to reuse one fresh STEP per model.
set -eu
tmp=$(mktemp -d)
trap 'rm -f "$tmp"/*.step; rmdir "$tmp"' EXIT
cp "out/$(basename "$PWD").step" "$tmp/pcb.step"
cadgen snapshot "$tmp/pcb.step" preview.png --camera=-23:58 --display shaded --width 1100 --height 820
cadgen snapshot "$tmp/pcb.step" section.png --camera top --display '{"clip":{"enabled":true,"axis":"z","at":0.6}}' --width 800 --height 620
