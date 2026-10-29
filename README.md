# hw-assets

Single shared copy of reference models + parametric parts for all max-physical-lab hardware repos (sibling of `hw-console`). Private; LFS for binaries.

```
library/   66 curated STEP/STL models + catalog.json (id, name, format, bbox_mm, sha256, source, license, tags)
parts/     uv package `hwparts`: screw nut washer heatset bearing standoff gear_pair -> STEP+STL+JSON spec
parts/golden/  committed reference outputs (tests regenerate and compare)
```

## Agent quickstart (run in `parts/`, or anywhere after installing)
```bash
uv run hwparts find nema17 --json              # library models + generators matching all words
uv run hwparts info part:screw                 # params/defaults; `info library:<id>` for an entry
uv run hwparts make screw -p size=M3 -p length=10 --out out   # -> out/screw.{step,stl,json}
uv run hwparts make bearing -p designation=608zz --json
uv run hwparts resolve 'part:standoff?preset=R30-3001002&_fmt=stl'   # ref -> cached local file
uv run hwparts add model.step --category motors --tag stepper --source "<url>" --license "<licence>"
uv run hwparts check                           # catalog integrity + every part builds with defaults
```
Every `make` validates (solid valid, volume > 0, bbox/length vs spec, part-specific checks) and refuses to export on failure. JSON spec holds params, volume, mass (density stated), bbox, checks. Units mm. Threads are off by default (`-p threads=true` for helical geometry, slow, big files).

## Consuming from another project
```bash
uv add "hwparts @ git+https://github.com/max-physical-lab/hw-assets#subdirectory=parts"
```
```python
from hwparts import resolve
resolve("library:motor-nema17-17hd40")            # Path (LFS file fetched on demand into ~/.cache/hw-assets)
resolve("part:bearing?designation=608&_fmt=stl")  # generated + cached by (part, params, version)
```
Local dev: `export HW_ASSETS_DIR=~/project/max-physical-lab/hw-assets` (or a `path` dependency; the checkout is auto-detected).

## Adding things
- Model from Downloads etc: `hwparts add` (copies into `library/<category>/`, dedupes by sha256, measures bbox). Always give `--source` and `--license`; unknown => say "unverified". Commit + push (LFS patterns in `.gitattributes`).
- New generator: a function in `parts/src/hwparts/*.py` decorated `@part`, returning `Built(shape, expect_bbox/checks/info)`; add a test with independent expected values.

## Licences
Many library files are third-party downloads with unrecorded or non-commercial terms (pan-tilt set is likely CC-BY-NC-SA). Repo stays private; do not publish `library/` without checking each entry's `license`.
