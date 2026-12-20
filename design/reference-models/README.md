# Reference model sources

Editable generators, checks and previews for the catalogued board and enclosure live here. The STEP files are stored in the asset library and are discoverable through `hwparts find`.

- `pcb-66x41/` generates `library:stm32g474-board-66x41-approx` and `library:stm32g474-board-66x41-bare-approx`. Original history is at https://github.com/max-physical-lab/pcb-66x41, commit `aef6f4d482ae8aafa1de9a620f82bdff345780e2`.
- `limyee-q10/` generates `library:limyee-q10-enclosure-approx`. Original history is at https://github.com/max-physical-lab/limyee-q10, commit `21e086974198f6f1d1269240c8a4f2e180832dca`.
- [dc-dc-70x39](dc-dc-70x39/) generates `library:dc-dc-70x39-approx` and `library:dc-dc-70x39-open-approx`. The closed envelope is 70 × 39 × 30 mm. Both versions share the bottom centre datum. The board revision and mounting pattern are unverified.
- [mini-4r7](mini-4r7/) generates `library:mini-4r7-approx`. The drawing specifies a 17.5 × 12 mm PCB, 1.2 mm thick and 4.5 mm overall. The inductor marking does not establish the converter model.
- [bmi270-v13](bmi270-v13/) generates `library:bmi270-v13-approx` from a photograph scaled with a presumed 2.54 mm pitch. The loose `library:pinheader-1x10-vertical` is the original KiCad STEP by kicad StepUp (2017), [CC BY-SA 4.0 with KiCad exception](../../library/licenses/KiCad-packages3D-LICENSE.md).
- [can-vp230](can-vp230/) generates `library:can-vp230-approx`. The 28.2 × 11.1 mm drawing describes the PCB. Allow extra space for the right-angle header. The [TI VP230 marking](https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf) identifies the likely IC family only.
- [ms-1000](ms-1000/) generates `library:ms-1000-approx`. The 238 × 125 × 65 mm enclosure includes its mounting tabs on a 230 × 111 mm pattern.
- [ms-500-600](ms-500-600/) generates `library:ms-500-600-approx` with mounting ears on a 150 × 132 mm pattern and `library:ms-500-600-bare-approx` for the 215 × 115 × 50 mm body alone. Both share a datum. The terminal order differs from MS-1000.
- [sii-1000-60](sii-1000-60/) generates `library:sii-1000-60-approx` for the 239 × 130 × 65 mm adjustable supply. The underside mounting pattern is unknown.
- [mos-trigger-33x16](mos-trigger-33x16/) generates `library:mos-trigger-33x16-approx` for the dual MOSFET PWM board. The PCB is 33 × 16 mm.

See each model's README and catalog entry for estimated dimensions and unconfirmed identification. Run the export command in the model folder to regenerate. Generated files stay local until explicitly updated in the catalog.

## 檢查新模型

在 hw-assets 根目錄執行。每個模型只印一行，先看連結的總覽圖，再放大變更涉及的視角。

```sh
./review ms-1000 ms-500-600
./review --plan can-vp230
./review --fresh mini-4r7
```

| 變動 | 自動執行 |
| --- | --- |
| 來源、STEP、檢查報告及視圖均相符 | 核對 SHA-256 後沿用，不排隊 |
| 只改快照腳本、圖檔缺漏或上次出圖失敗 | 只送 `review-views` |
| 改幾何、共用元件、STEP、檢查報告，或指定 `--fresh` | 先送 `review-cad`，通過才送 `review-views` |

`--plan` 只列需要的階段。`./review` 自行送 jobdesk，不要再套一層 jobdesk。原有 `jobdesk review <模型>` 仍可用，會排一次隊。幾何階段沿用同層 cad-sim-validation 的 `lab cad`，可用 LAB 指定路徑。報告有警告、略過、干涉或局部檢查時停下，查 `out/mechanism.json` 和 `out/review.log`。通過後看 `out/review.png`，沒有 ImageMagick 時看個別 PNG。`out/review.json` 保存本機各階段的輸入、產物雜湊和秒數。

共用輸入及必備視圖登記在 [review.toml](review.toml)。模型目錄的 Python、Makefile、主 STEP、檢查報告、preview 和 section 是預設項目。依賴額外檔案時補上 inputs，使用 hwparts 產生器則設 parts = true。未登記的外部目錄每次從頭建置。未追蹤的系統字型、工具內部相依環境或外部設定有變動時用 `--fresh`。只在本機可信工作區重用，這些記錄無法替代實物驗證。

- 排針、端子、插槽要檢查出線方向、彎折位置、相對板面高度及對插空間。比對原圖與側面或剖面，整體尺寸正確也可能有局部錯誤。
- 適用於 mini-4r7、bmi270-v13、dc-dc-70x39、can-vp230、ms-1000、ms-500-600、sii-1000-60。舊有 pcb-66x41 與 limyee-q10 仍按各自 README 重建。
- 新模型提供 `Makefile cad`、`snapshots.sh`、尺寸依據與驗證說明。產物放在 `out/`。板底在 Z=0 且 Z=0.6 mm 穿過板材的電路板可共用 `sh ../board-views.sh`，輸入為 `out/<目錄名>.step`。其他剖切位置請按模型另選。
- 看過外觀和剖面才登錄。庫內 STEP 是交付基準，建置和預覽均不會覆寫它。已有模型直接走 [bundle](../../README.md#從查找到交付)，不需要另寫轉檔程式。
