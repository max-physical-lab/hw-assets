#!/bin/sh
set -eu
. ../board-views.sh
cadgen snapshot "$tmp/pcb.step" terminal.png --camera=48:35 --display shaded --width 1050 --height 700
cadgen snapshot "$tmp/pcb.step" wire.png --camera right --display '{"clip":{"enabled":true,"axis":"x","at":12}}' --width 650 --height 650
cp out/logic.step "$tmp/logic.step"
cadgen snapshot "$tmp/logic.step" bends.png --camera=30:28 --display shaded --width 1040 --height 790
cadgen snapshot "$tmp/logic.step" side.png --camera=front --display shaded --width 950 --height 680
