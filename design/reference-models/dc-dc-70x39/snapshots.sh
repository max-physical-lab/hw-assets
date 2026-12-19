#!/bin/sh
# Run after make cad. Use fresh paths to avoid stale cached geometry.
set -eu
tmp=$(mktemp -d)
trap 'rm -f "$tmp/case.step" "$tmp/open.step"; rmdir "$tmp"' EXIT
cp out/dc-dc-70x39.step "$tmp/case.step"
cp out/dc-dc-70x39-open.step "$tmp/open.step"
snap() {
  cadgen snapshot "$tmp/$1.step" "$2.png" --camera="$3" --display "$4" --width 1200 --height 820
}
snap case preview -26:44 shaded
snap open inside -18:66 shaded
snap case section top '{"clip":{"enabled":true,"axis":"z","at":29.7}}'
snap case transverse right '{"clip":{"enabled":true,"axis":"x","at":2}}'
