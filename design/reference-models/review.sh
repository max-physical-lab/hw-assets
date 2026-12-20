#!/bin/sh
# From any cwd, run the existing static CAD workflow and views as one job.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
project=$(CDPATH= cd -- "${1:?supply a model directory}" && pwd)
lab="${LAB:-$here/../../../cad-sim-validation/lab}"
test -f "$project/snapshots.sh" || { echo "Missing snapshots.sh in $project" >&2; exit 1; }
"$lab" cad "$project"
cd "$project"
sh snapshots.sh
