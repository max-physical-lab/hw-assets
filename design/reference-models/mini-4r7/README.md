# Mini 4R7 · 黑色直流電源板

依使用者提供的兩張照片與第二張附圖重建，供裝配預覽和空間規劃。以輸入朝左、輸出朝右的完整照片為準，+Y 為負極端，−Y 為正極端。原點在板底中心。4R7 是電感上的標示，無法確認電源板型號或轉換方向。

- 圖面板長 17.50 mm、板寬 12.00 mm、板厚 1.20 mm，高度 4.50 mm 解讀為含板厚總高。
- 將圖中的 1.245 mm 解讀為半孔直徑，完整通孔採同徑。上、下緣至孔邊分別取 1.00 與 1.27 mm。通孔中心至短邊估 1.55 mm。孔距、焊盤與元件封裝位置均需實測後才可作為製板或配合依據。
- 幾何包含四通孔、四半孔、雙面焊盤、極性、電感、八腳封裝、二極體外形及八顆貼片元件。省略孔壁鍍層、焊錫、銅箔走線與部分絲印。未驗證電性。

## 來源與重建

庫內 XL4005 及 70 × 39 mm 模組尺寸不同，查無可確認同版的完整 STEP。採用 [build123d 組裝與 STEP 範例](https://build123d.readthedocs.io/en/latest/how_to/import_export.html) 的分組方式。貼片來源為 hw-assets 版本 `eed58a325f923ef3b0dd1187e8650775ec8f7cdb` 的 `part:capacitor?package=1206`、0805、0603 與 `part:resistor?package=0603`。其餘幾何依照片估算。專案生成模型未另訂授權，原圖不隨附。

在同層 cad-sim-validation 目錄執行以下指令。使用 uv、khana 和 make。產物在本目錄 `out/mini-4r7.step`，自動重讀 STEP 驗證外形、實體、孔路及干涉。

```sh
jobdesk run --why "Build and verify 4R7 board" -- ./lab cad ../hw-assets/design/reference-models/mini-4r7
```
