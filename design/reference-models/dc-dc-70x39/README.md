# 可調式 DC-DC 電源模組 · 70 × 39 × 30 mm

依使用者提供的四張商品圖重建，適合組裝預覽與空間配置。圖片只標示合蓋外形長、寬、高，未確認品牌、板版、電路拓撲或額定值。庫中的 XL4005 板外形為 44 × 21.642 × 13.11 mm，尺寸及佈局均不同。未找到可確認同版的整機模型。

| 合蓋 | 取下上蓋 |
| --- | --- |
| ![合蓋](preview.png) | ![內部](inside.png) |
| `library:dc-dc-70x39-approx` | `library:dc-dc-70x39-open-approx` |

兩版共用底面中心原點。從上方看，散熱片在上方（+Y），左側是輸入（−X），右側是輸出（+X）。端子正負標示依第四張圖，兩組皆上正下負。底座側板保留全高。組裝檔可單獨隱藏 Lid，沿 +Z 取下。

## 尺寸與用途

- 板厚、孔位、折彎、端子、元件和散熱片尺寸均由照片估算。主要參數見 [spec.py](spec.py)。製作固定座或鑽孔前需量實物，並核對線材與起子操作空間。依目前估算，右側端子的一顆螺絲被上蓋遮住，請預留拆蓋空間。
- 線圈以分立銅環表示，緊固件省略牙紋與部分結構，未建模電路走線、絲印、焊點或真實扣合方式。幾何檢查只適用於此模型。
- 元件引用 `part:resistor?package=0805`，基準 hw-assets 版本 `0e226b7101faa0d81db4ba16b628647f3f4e1387`。兩個 STEP 的 SHA-256 記錄在 [catalog.json](../../../library/catalog.json)。模型為專案產生，未另訂授權。原圖未收錄。

## 重建

在同層 cad-sim-validation 目錄執行以下指令。需要 uv、khana、make 及 cadgen。建置後的 STEP 和檢查報告在本目錄 out/。驗證項目包括重新匯入、實體有效性、外形、分組、干涉與上蓋直線取出空間。

```sh
jobdesk run --why "DC-DC CAD" -- ./lab cad ../hw-assets/design/reference-models/dc-dc-70x39
cd ../hw-assets/design/reference-models/dc-dc-70x39
jobdesk run --why "DC-DC views" -- sh snapshots.sh
```

[上蓋截面](section.png) · [橫截面](transverse.png)
