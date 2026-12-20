# 3.3 V CAN 收發器板 · VP230

依使用者提供的兩張商品圖重建，供空間配置與組裝預覽。照片中 VP230 標記與 [TI SN65HVD230D](https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf) 一致，未驗證實際晶片、板版或電路。未找到可確認同版的整板 STEP。

## 尺寸（mm）

- 採用第一張圖下方尺寸圖的 28.2 × 11.1，照片上方的 28 × 11.2 當作近似值。板底中心為原點。右邊（+X）是接線端子，+Y 對應 CANH。左側排針依 +Y 至 −Y 排列為 3.3V、GND、RX、TX。
- 邏輯排針間距 2.54，接線端子間距 5.08，黃色排針中心至右板邊 10。其餘尺寸由照片估算，含板厚 1.6、黃色排針間距 2.54、端子高 10、彎針突出左側 6.55、針腳突出板底 1.4。含針腳整體 34.75 × 11.1 × 13。製作前請實測，另留線材、插頭和起子空間。
- 依照片把四支方針改成從黑色膠座頂面向上伸出再折彎。估計截面 0.64 × 0.64，膠座高 2.54，出座直段高 0.28，彎折中心半徑 0.80。水平段中心距板面 3.62，底部距膠座頂面 0.76。兩端削角。彎頭高度及半徑請在設計對插座前實測，見[四針特寫](bends.png)與[側視](side.png)。
- 簡化絲印、引腳、夾線結構和螺絲，未建銅箔走線、焊錫和螺紋。絲印微量加厚供檢視。未驗證插入力、電氣特性與實體公差。

## 來源與重建

沿用 hw-assets 版本 adb66ac52a4403534bced2ad2f51adb77519c8d7 的 `part:resistor?package=0805`。庫中 KF128 端子為 2.54 間距，1×4 彎針未確認授權。KiCad 的標準水平排針膠座會凸出板邊，與照片不符，因此按照片簡化端子和彎針。

- [KiCad SOIC-8](https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master/Package_SO.3dshapes/SOIC-8_3.9x4.9mm_P1.27mm.step) © 2025 KiCAD，`library:kicad-soic-8-3p9x4p9-p1p27`
- [KiCad 1×2 直排針](https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master/Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x02_P2.54mm_Vertical.step) © 2017 kicad StepUp，`library:pinheader-1x2-vertical`

兩個元件依 [CC BY-SA 4.0 with KiCad exception](../../../library/licenses/KiCad-packages3D-LICENSE.md) 使用，SHA-256 固定於 Makefile。組裝內分色並添加晶片標示。專案生成板件未另訂授權，未收錄原圖與字型。

從 hw-assets 完整 LFS checkout 執行，需 uv、khana、cadgen、Arial。建置後重讀 STEP 檢查外形、分組、孔道、兩個接線口及實體干涉。產物位於 `out/can-vp230.step`。

```sh
jobdesk run --why "CAN board review" -- design/reference-models/review.sh design/reference-models/can-vp230
```
