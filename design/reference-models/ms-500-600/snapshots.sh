#!/bin/sh
set -eu
tmp=$(mktemp -d)
trap 'rm -f "$tmp/case.step"; rmdir "$tmp"' EXIT
cp out/ms-500-600.step "$tmp/case.step"
snap() {
  cadgen snapshot "$tmp/case.step" "$1.png" --camera="$2" --display "$3" --width 1300 --height 860
}
snap preview -38:37 shaded
snap terminals -90:12 shaded
snap bottom bottom shaded
snap section top '{"clip":{"enabled":true,"axis":"z","at":0.7}}'
snap top top shaded
