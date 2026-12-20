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

See each model's README and catalog entry for estimated dimensions and unconfirmed identification. Run the export command in the model folder to regenerate. Generated files stay local until explicitly updated in the catalog.

## 檢查新模型

在 hw-assets 根目錄送一次任務。沿用同層 cad-sim-validation 的 `lab cad` 執行 Makefile，成功才跑模型的 `snapshots.sh`。可設定 LAB 指向另一個 lab 執行檔。

```sh
jobdesk review mini-4r7
```

先看模型目錄下的 `out/review.png`，再放大本次變更涉及的圖。每次檢查都保留完整 `out/review.log`，失敗時只印最後 16 行。無 ImageMagick 時直接看各張 PNG，無 jq 時從 `out/mechanism.json` 讀取警告與略過項目。

- 排針、端子、插槽要檢查出線方向、彎折位置、相對板面高度及對插空間。比對原圖與側面或剖面，整體尺寸正確也可能有局部錯誤。
- 適用於 mini-4r7、bmi270-v13、dc-dc-70x39、can-vp230、ms-1000、ms-500-600。舊有 pcb-66x41 與 limyee-q10 仍按各自 README 重建。
- 新模型提供 `Makefile cad`、`snapshots.sh`、尺寸依據與驗證說明。產物放在 `out/`。板底在 Z=0 且 Z=0.6 mm 穿過板材的電路板可共用 `sh ../board-views.sh`，輸入為 `out/<目錄名>.step`。其他剖切位置請按模型另選。
- 看過外觀和剖面才登錄。庫內 STEP 是交付基準，建置和預覽均不會覆寫它。已有模型直接走 [bundle](../../README.md#從查找到交付)，不需要另寫轉檔程式。
