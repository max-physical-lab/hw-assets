# hw-assets

Single shared copy of reference models + parametric parts for all max-physical-lab hardware repos (sibling of `hw-console`). Public repository; LFS for binaries. Third-party entries retain their own license and source metadata.

```
library/   catalogued STEP/STL models + catalog.json (id, name, format, bbox_mm, sha256, source, license, tags)
parts/     uv package `hwparts`: screw nut washer heatset resistor capacitor ic bearing standoff gear_pair -> STEP+STL+JSON spec
parts/golden/  committed reference outputs (tests regenerate and compare)
```

## 常用操作

從 hw-assets 根目錄執行，先選最短的一條路。

| 目的 | 指令 |
| --- | --- |
| 查已入庫的成品 | `uv run --project parts hwparts find VP230 --library-only --limit 3` |
| 連參數化零件一起查 | `uv run --project parts hwparts find M3杯頭螺絲` |
| 改完模型，檢查幾何和視圖 | `./review can-vp230` |
| 交付已入庫的版本 | `jobdesk pack out/can.zip can-vp230-approx` |
| 核對收到的 ZIP | `uv run --project parts hwparts verify-bundle out/can.zip` |
| 核對整庫與生成器 | `jobdesk catalog` |

`--library-only` 跳過 CAD 生成器，適合查板號、SKU 與既有模型。`--limit` 顯示前幾筆並提示總數，要查完整清單就移除。查不到時，移除這兩個選項再查一次。`review` 產生候選版本，[先看總覽和局部圖](design/reference-models/README.md#檢查新模型)，確認後才更新庫內 STEP。`pack` 只打包已入庫版本，可以列多個 ID。

## Agent quickstart (run in `parts/`, or anywhere after installing)
```bash
uv run hwparts find nema17 --json              # library models + generators matching all words
uv run hwparts info part:screw                 # params/defaults; `info library:<id>` for an entry
uv run hwparts make screw -p size=M3 -p length=10 --out out   # -> out/screw.{step,stl,json}
uv run hwparts make bearing -p designation=608zz --json
uv run hwparts resolve 'part:standoff?preset=R30-3001002&_fmt=stl'   # ref -> cached local file
uv run hwparts add model.step --category motors --tag stepper --source "<url>" --license "<licence>"
jobdesk catalog                               # catalog integrity + every part builds with defaults
```
Every `make` validates (solid valid, volume > 0, bbox/length vs spec, part-specific checks) and refuses to export on failure. JSON spec holds params, volume, mass (density stated), bbox, checks. Units mm. Threads are off by default (`-p threads=true` for helical geometry, slow, big files).

## Consuming from another project
```bash
uv add "hwparts @ git+https://github.com/max-physical-lab/hw-assets@<commit>#subdirectory=parts"
```
```python
from hwparts import resolve
resolve("library:motor-nema17-17hd40")            # Path (LFS file fetched on demand into ~/.cache/hw-assets)
resolve("part:bearing?designation=608&_fmt=stl")  # generated + cached by (part, params, hwparts source, CAD package versions)
```
The machine needs git and git-lfs (`brew install git-lfs` or `apt install git-lfs`). `git lfs install` is not needed first: hwparts sets the filter in a clone that lacks it.

Local dev: `export HW_ASSETS_DIR=~/project/max-physical-lab/hw-assets` (or an editable `path` dependency; the checkout is auto-detected).

## Adding things
- Model from Downloads etc: `hwparts add` (copies into `library/<category>/`, dedupes by sha256, measures bbox). Always give `--source` and `--license`; unknown => say "unverified". Commit + push (LFS patterns in `.gitattributes`).
- New generator: a function in `parts/src/hwparts/*.py` decorated `@part`, returning `Built(shape, expect_bbox/checks/info)`; add a test with independent expected values.

## Licences
Many library files are third-party downloads with unrecorded or non-commercial terms (pan-tilt set is likely CC-BY-NC-SA). Repository is public. Check the terms of each entry before reuse or redistribution.

## 從查找到交付

在 `parts/` 執行。先用型號、尺寸、別名或商品編號查庫。找到可用的版本，直接用 `resolve` 取得原檔，或用 `bundle` 交付多件。兩者都沿用既有 STEP，無須重跑建模。

```sh
uv run hwparts find 6289225374585 --library-only
uv run hwparts info library:bmi270-v13-approx
uv run hwparts resolve library:bmi270-v13-approx
jobdesk pack out/boards.zip bmi270-v13-approx pinheader-1x10-vertical mini-4r7-approx
```

`bundle` 使用本機 cadgen，核對每份 STEP 的 SHA-256，依該檔案產生 GLB 和 PNG。壓縮檔內的 `catalog.json` 含檔名、來源、授權、尺寸、限制及已記錄的產品連結。重複引用只收一次。寫完會回讀 ZIP，比對 STEP 雜湊、目錄資料、預覽格式、壓縮檔 CRC 和必要授權，失敗保留原 ZIP。轉移後可用 `verify-bundle` 對照相同版本的 catalog，不需要下載 LFS 檔案。無 CAD 環境時，在 repo 根目錄執行 `PYTHONPATH=parts/src uv run --no-project --python 3.13 python -m hwparts.cli verify-bundle out/can.zip`。校驗只確認檔案內容和目錄一致，仍需看圖確認外觀。這是本機交付工具，對外分享前須核對每件模型的授權。剖面和實體驗收仍由[模型檢查流程](design/reference-models/README.md)負責。

### 新增或補資料

`source` 記模型依據，`product_url` 是選填的實體商品網址。淘寶 item.taobao.com 只保留 id 與可選的 skuId。其他網站請先移除帳戶和追蹤參數。單一寫入者統一入庫，先核對所有產品變體。以下範例會寫入目前使用的 catalog，請在正確的 checkout 執行。

```sh
jobdesk run --why "Register STEP" -- uv run hwparts add model.step \
  --category electronics --id example-board --tag pcb --alias 範例板 \
  --source "User drawing" --license "Project-generated model; license not specified" \
  --revision V1 --fidelity approximate --limitations "Hole positions estimated"
uv run hwparts edit library:dc-dc-70x39-approx library:dc-dc-70x39-open-approx \
  --product-url 'https://item.taobao.com/item.htm?id=1042657713104&skuId=6062653468272'
jobdesk catalog
```

`add` 和 `edit` 共用別名、廠商、型號、版本、描述、精度、限制及產品網址。批次編輯只變更指定欄位。多次傳入 `--alias` 會整組替換別名。傳入 `--product-url ''` 清除網址。編號不存在或連結不合法時整批不寫入。

### 本機私有模型

查找、引用與整庫檢查會同時讀公開目錄和 `~/.local/share/hw-assets-private/library/catalog.json`，檔案從該筆資料所屬的目錄讀取。可用 `HW_ASSETS_PRIVATE_DIR` 指向另一個私有目錄。兩邊 ID 重複時會停止，避免引用到錯誤模型。私有檔案不會隨 Git 同步。

建立或編輯私有目錄時，僅在該次指令設定 `HW_ASSETS_DIR` 指向私有根目錄，並將 `HW_ASSETS_PRIVATE_DIR` 指向不存在的目錄。這樣寫入會使用私有 catalog，查找與引用時則移除這兩個設定。私有根目錄應限制為本人可讀寫。打包私有模型會產生含該模型的 ZIP，分享前須確認授權。

## STEP 幾何驗收

在 `hw-assets` 根目錄執行

```sh
jobdesk run --why "Check STEP" -- uv run --project parts hwparts check-step model.step --bbox 33 16 8
```

`--bbox X Y Z` 為選填的軸向尺寸，單位 mm，預設容差 0.001 mm，可用 `--tolerance` 調整。省略時仍檢查實體有效性、正體積與所有實體配對的穿透。接觸允許，交集體積大於 0.000001 mm³ 視為干涉。失敗回傳非零退出碼，`--json` 可輸出摘要供程式使用。此檢查無法確認孔位、方向、外觀或實物配合，仍需依圖核對。

## Reuse workflow and identity

Search with `hwparts find <name or alias> --json`, inspect candidates with `hwparts info library:<id>`, and resolve the selected ID before creating a new model. A component family or processor name alone does not establish an exact board revision. Entries may include `aliases`, `manufacturer`, `model`, `revision`, `description`, `fidelity`, and `limitations`. Fidelity and limitations describe the represented geometry, not a fit guarantee. Source, license and units remain in every catalog entry. If no compatible entry exists, prefer an appropriately licensed vendor or community model, otherwise make a clearly identified approximation and register it for future reuse. The KiCad 3D libraries and PartCAD provide established references for reusable models and metadata.

**Which catalog answers.** A `hwparts` installed from git reads the catalog of the commit it was installed from, so pinning the package pins its parts. The files are kept in `~/.cache/hw-assets/repo-<commit>` (`HW_ASSETS_CACHE` names another folder for `~/.cache/hw-assets`) and `add` and `edit` refuse to change them. `HW_ASSETS_DIR` or an editable install reads that checkout instead, local edits included. `info`, `find --json` and `resolve --json` report `catalog_rev`: the commit, with `-dirty` when `catalog.json` has local edits, or `unknown` for the private catalog and for a tree without git history. `resolve` returns a library file only when its SHA-256 equals the catalog's. To hand a part over, record its reference, `catalog_rev` and `sha256`.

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
