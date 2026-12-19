#!/bin/sh
set -eu
tmp=$(mktemp -d)
trap 'rm -f "$tmp/model.step"; rmdir "$tmp"' EXIT
cp Q10.step "$tmp/model.step"
snap() {
  cadgen snapshot "$tmp/model.step" "$1.png" --camera="$2" --display "$3" --width 1000 --height 650
}
snap front 27:23 shaded
snap rear 156:17 shaded
snap inside top '{"clip":{"enabled":true,"axis":"z","at":18.7}}'
snap ports front '{"clip":{"enabled":true,"axis":"y","at":1}}'
snap back back '{"clip":{"enabled":true,"axis":"y","at":126.5,"invert":true}}'
