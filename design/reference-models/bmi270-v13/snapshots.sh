#!/bin/sh
# Run after make cad.
set -eu
sh ../board-views.sh
if test -f out/header-1x10.step; then
    cadgen snapshot out/header-1x10.step header.png --camera=72:25 --display shaded --width 900 --height 550
fi
