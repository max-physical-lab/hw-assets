#!/bin/sh
set -eu
. ../board-views.sh
for position in top bottom; do
    file=top camera=90:89.99
    if [ "$position" = bottom ]; then file=back camera=-90:-89.99; fi
    cadgen snapshot "$tmp/pcb.step" "$file.png" --camera="$camera" --display shaded --width 600 --height 1000
done
cadgen snapshot "$tmp/pcb.step" wire.png --camera=front --display shaded --width 920 --height 500
cadgen snapshot "$tmp/pcb.step" clamps.png --camera right --display '{"clip":{"enabled":true,"axis":"x","at":13.78}}' --width 690 --height 570
