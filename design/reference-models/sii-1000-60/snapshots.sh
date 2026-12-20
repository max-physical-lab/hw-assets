#!/bin/sh
set -eu
tmp=$(mktemp -d)
trap 'rm -f "$tmp/case.step"; rmdir "$tmp"' EXIT
cp out/sii-1000-60.step "$tmp/case.step"
snap() {
  cadgen snapshot "$tmp/case.step" "$1.png" --camera="$2" --display "$3" --width 1300 --height 860
}
snap preview -44:37 shaded
snap terminals -90:20 shaded
snap top top '{"clip":{"enabled":true,"axis":"z","at":64.5}}'
snap side 0:0 '{"clip":{"enabled":true,"axis":"y","at":-64.5}}'
snap section top '{"clip":{"enabled":true,"axis":"z","at":12.25}}'
snap controls -90:0 '{"clip":{"enabled":true,"axis":"x","at":-111}}'
