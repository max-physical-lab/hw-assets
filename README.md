# hw-assets

Single shared copy of reference models + parametric parts for all max-physical-lab hardware repos (sibling of `hw-console`). Public repository; LFS for binaries. Third-party entries retain their own license and source metadata.

```
library/   70 catalogued STEP/STL models + catalog.json (id, name, format, bbox_mm, sha256, source, license, tags)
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
Many library files are third-party downloads with unrecorded or non-commercial terms (pan-tilt set is likely CC-BY-NC-SA). Repository is public. Check the terms of each entry before reuse or redistribution.

## Reuse workflow and identity

Search with `hwparts find <name or alias> --json`, inspect candidates with `hwparts info library:<id>`, and resolve the selected ID before creating a new model. A component family or processor name alone does not establish an exact board revision. Entries may include `aliases`, `manufacturer`, `model`, `revision`, `description`, `fidelity`, and `limitations`. Fidelity and limitations describe the represented geometry, not a fit guarantee. Source, license and units remain in every catalog entry. If no compatible entry exists, prefer an appropriately licensed vendor or community model, otherwise make a clearly identified approximation and register it for future reuse. The KiCad 3D libraries and PartCAD provide established references for reusable models and metadata.

**Version limitation** (issue #2): a git-pinned installation of the `hwparts` package does not pin the catalog. Outside a checkout, the package reads a separate cached clone of the default branch. For reproducibility, provide an independently checked out `hw-assets` revision through `HW_ASSETS_DIR`, record that commit and the asset SHA-256, and retain Git LFS access. An editable checkout may also change locally, so verify its state when reproducibility matters.
