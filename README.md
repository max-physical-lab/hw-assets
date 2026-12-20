# hw-assets

Single shared copy of reference models + parametric parts for all max-physical-lab hardware repos (sibling of `hw-console`). Public repository; LFS for binaries. Third-party entries retain their own license and source metadata.

```
library/   75 catalogued STEP/STL models + catalog.json (id, name, format, bbox_mm, sha256, source, license, tags)
parts/     uv package `hwparts`: screw nut washer heatset resistor capacitor ic bearing standoff gear_pair -> STEP+STL+JSON spec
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

## Product links

Optional `product_url` records the physical product listing. Keep model provenance in `source`. Use `hwparts add ... --product-url 'https://example.org/product?sku=123'` for new entries. Keep item and variant identifiers and remove tracking or account parameters before publishing. Omit the field when no link is needed. Look up the link with `hwparts info library:<id>` or search by SKU with `hwparts find 6289225374585 --json`.

## Reuse workflow and identity

Search with `hwparts find <name or alias> --json`, inspect candidates with `hwparts info library:<id>`, and resolve the selected ID before creating a new model. A component family or processor name alone does not establish an exact board revision. Entries may include `aliases`, `manufacturer`, `model`, `revision`, `description`, `fidelity`, and `limitations`. Fidelity and limitations describe the represented geometry, not a fit guarantee. Source, license and units remain in every catalog entry. If no compatible entry exists, prefer an appropriately licensed vendor or community model, otherwise make a clearly identified approximation and register it for future reuse. The KiCad 3D libraries and PartCAD provide established references for reusable models and metadata.

**Version limitation** (issue #2): a git-pinned installation of the `hwparts` package does not pin the catalog. Outside a checkout, the package reads a separate cached clone of the default branch. For reproducibility, provide an independently checked out `hw-assets` revision through `HW_ASSETS_DIR`, record that commit and the asset SHA-256, and retain Git LFS access. An editable checkout may also change locally, so verify its state when reproducibility matters.

## 按規格重用零件

在 `parts/` 執行。先找生成器，查可用規格，再用 `resolve` 取得快取的 STEP。每次組裝只需記下版本、零件引用和放置座標。相同規格的多個實例可共用一份幾何，無需為每種長度新增 catalog 條目。

```sh
uv run hwparts find M3杯頭螺絲
uv run hwparts options screw --size M3 --json
uv run hwparts resolve 'part:screw?size=M3&head=杯頭&length=10'
uv run hwparts resolve 'part:nut?size=M3&kind=hex'
uv run hwparts resolve 'part:washer?size=M3&kind=plain'
uv run hwparts options heatset --size M3 --json
uv run hwparts resolve 'part:heatset?size=M3&manufacturer=ruthex'
uv run hwparts options resistor --json
uv run hwparts resolve 'part:resistor?package=0603'
uv run hwparts resolve 'part:capacitor?package=0805'
uv run hwparts options ic --json
uv run hwparts resolve 'part:ic?package=LQFP100'
```

- `find` 找產品族，`options` 查實際組合，`info part:screw` 查參數名稱與預設值。需要獨立交付檔時，用 `make screw -p size=M3 -p head=杯頭 -p length=10 --stem M3x10_socket --out out`，不同規格請給不同檔名。
- 本庫用杯頭 socket、丸頭 button、扁頭 pan、沉頭 countersunk。採購時以標準和尺寸圖為準。沉頭長度包含頭部，外露螺頭按頭下長度。熱熔螺母請依廠牌、尺寸與高度選型。
- 電阻、電容按英制封裝選擇。IC 指封裝外形，不能據此推定晶片型號、電性或實際焊墊。幾何是組裝參考，設計配合前請核對料號圖面。完整板件沿用已登錄的版本。

Python 可直接拿到 build123d 幾何。先檢查結果，再將同一件放到不同位置。

```python
from build123d import Pos
from hwparts import make, options

packages = options("ic")["packages"]
component = make("ic", package="LQFP100")
if not component.ok:
    raise ValueError(component.spec["checks"])
instances = [Pos(x, 0, 1.6) * component.built.shape for x in (0, 22)]
```

目前支援電阻與電容 0201、0402、0603、0805、1206、1210，方形 LQFP 48、64、100、144 腳及自訂尺寸。電子元件原點在底面中心。LQFP100 以庫內 KiCad 模型比對包絡。輪廓與引腳均簡化。尺寸參考 [ST AN5373](https://www.st.com/resource/en/application_note/an5373-getting-started-with-stm32u575585-mcu-hardware-development-stmicroelectronics.pdf) 和 [Yageo SR](https://yageogroup.com/content/Resource%20Library/Datasheet/PYU-SR_20105_ROHS_L.pdf)。

緊固件使用 [bd_warehouse](https://bd-warehouse.readthedocs.io/en/latest/fastener.html) 的資料表。M2 丸頭按[供應商外形](https://momokeebs.com/products/m2-screws)近似，內六角與圓弧估算。M2 沉頭使用 ISO 7046。規格表缺標準長度時 lengths_mm 為 null。熱熔螺母同廠同高度若有不同外徑，請指定 catalog_key。
