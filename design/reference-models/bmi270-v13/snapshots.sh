#!/bin/sh
# Run after make cad.
set -eu
. ../board-views.sh
if test -f out/header-1x10.step; then
    cp out/header-1x10.step "$tmp/header.step"
    cadgen snapshot "$tmp/header.step" header.png --camera=72:25 --display shaded --width 900 --height 550
fi
