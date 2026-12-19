#!/bin/sh
set -eu
model="snapshot-$(shasum -a 256 assembly.step | cut -c1-16).step"
cp assembly.step "$model"
trap 'rm -f "$model"' EXIT
cadgen snapshot "$model" preview.png --camera=-24:48 --display shaded --width 1500 --height 1060
cadgen snapshot "$model" top.png --camera top --display shaded --width 1300 --height 850
cadgen snapshot board.step section.png --camera top --display '{"clip":{"enabled":true,"axis":"z","at":0.8}}' --width 1100 --height 730
