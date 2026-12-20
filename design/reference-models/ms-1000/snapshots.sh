#!/bin/sh
set -eu
tmp=$(mktemp -d)
trap 'rm -f "$tmp/case.step" "$tmp/strip.step"; rmdir "$tmp"' EXIT
cp out/ms-1000.step "$tmp/case.step"
snap() {
  cadgen snapshot "$tmp/case.step" "$1.png" --camera="$2" --display "$3" --width 1300 --height 860
}
snap preview -38:28 shaded
snap terminals -88:22 shaded
snap bottom bottom shaded
snap section top '{"clip":{"enabled":true,"axis":"z","at":0.7}}'
snap face -90:0 solid
cp out/strip.step "$tmp/strip.step"
cadgen snapshot "$tmp/strip.step" guard.png --camera=-85:50 --display shaded --width 1250 --height 480
