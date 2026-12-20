#!/bin/sh
# Run after make cad.
set -eu
name=$(basename "$PWD")
tmp=$(mktemp -d)
trap 'rm -f "$tmp/pcb.step"; rmdir "$tmp"' EXIT
cp "out/$name.step" "$tmp/pcb.step"
cadgen snapshot "$tmp/pcb.step" preview.png --camera=-23:58 --display shaded --width 1100 --height 820
cadgen snapshot "$tmp/pcb.step" section.png --camera top --display '{"clip":{"enabled":true,"axis":"z","at":0.6}}' --width 800 --height 620
if test -f out/header-1x10.step; then
    cadgen snapshot out/header-1x10.step header.png --camera=72:25 --display shaded --width 900 --height 550
fi
