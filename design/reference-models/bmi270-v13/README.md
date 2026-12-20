# BMI270 V1.3 六軸感測板與 1×10 直排針

依使用者照片的板上標記與佈局重建，供空間配置。照片未標示尺寸，未找到可確認同版的整板工程圖。未推定製造商、腳位定義或電氣功能。

- 以 2.54 mm 腳距校準照片。七孔首尾相距約 213 像素，板長約 250 像素，換算約 17.9 mm。模型取 18 × 15 mm，板厚假設 1.6 mm，底面中心為原點。七孔在 +Y，三孔在 −Y，照片的 X、Y、Z 字樣只作外觀辨識。
- 安裝孔估計 Ø3.2 mm、中心距 14 mm。排針孔估計 Ø1.05 mm，兩排中心距 11.9 mm。裝機前實測尺寸、孔位與連接器。背面細節、銅箔走線、焊錫和內部電路省略。
- [Bosch BMI270](https://www.bosch-sensortec.com/media/boschsensortec/downloads/product_flyer/bst-bmi270-fl000.pdf) 採用 2.5 × 3 × 0.8 mm 封裝。其餘晶片及被動元件依外觀估算。沿用 hw-assets 版本 `eed58a3` 的 `part:resistor?package=0603` 與 `part:capacitor?package=0603`，重複擺放相同幾何。
- 庫存 1×10 為彎針。此處改用 [KiCad 原版直排針 STEP](https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master/Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x10_P2.54mm_Vertical.step)。Copyright © 2017 kicad StepUp, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with KiCad exception. Original, unmodified. Redistribution in a collection remains under CC BY-SA 4.0. See file header for terms. SHA-256 固定於 Makefile。照片中為未焊接的整條排針，保留獨立檔案。
- 板件為專案產生，未另訂授權。使用 Arial 字形建立標記，絲印以 0.05 mm 凸起近似，小數點加大以利辨識及幾何檢查。原照片與字型檔未收錄。

於 cad-sim-validation 執行以下命令。需有相鄰的 hw-assets 完整 LFS checkout、uv、khana 及 Arial 字型。

```sh
jobdesk run --why "BMI270 CAD" -- ./lab cad ../hw-assets/design/reference-models/bmi270-v13
```

輸出為本目錄下的 `out/bmi270-v13.step` 與 `out/header-1x10.step`。重匯驗證板件尺寸、實體有效性、分組、孔道與干涉。
