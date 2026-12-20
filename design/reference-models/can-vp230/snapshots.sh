#!/bin/sh
set -eu
sh ../board-views.sh
cadgen snapshot out/can-vp230.step terminal.png --camera=48:35 --display shaded --width 1050 --height 700
cadgen snapshot out/can-vp230.step wire.png --camera right --display '{"clip":{"enabled":true,"axis":"x","at":12}}' --width 650 --height 650
cadgen snapshot out/logic.step bends.png --camera=30:28 --display shaded --width 1040 --height 790
cadgen snapshot out/logic.step side.png --camera=front --display shaded --width 950 --height 680
