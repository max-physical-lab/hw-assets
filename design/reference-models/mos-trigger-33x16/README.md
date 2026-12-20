# 雙 MOSFET PWM 觸發板

[淘寶 SKU 6095996219641](https://item.taobao.com/item.htm?id=975558814994&skuId=6095996219641) 圖集第 2 張標示 **33 × 16 mm**。元件面朝上、訊號端在上時，板長方向由上到下為 +X，由左到右為 +Y，原點在 PCB 底面中心。正面和背面以左右鏡像對齊，背面標示 N-MOS，沒有確認正式板號。採用此圖的孔列與極性分布，另以斜視圖辨識兩顆螺絲端子的進線方向。其他賣場同類板的孔位不作依據。

- **估算**板厚 1.6 mm，角孔 Ø2.1、中心距 13、距訊號端 1.5 mm。J1 兩孔 Ø1.35、間距 5.08，內列四孔 Ø1.05、間距 2.54 mm。保留空孔，無排針。
- 面向元件面，VIN 在 −Y 側，VOUT 在 +Y 側。兩組各沿板長排列，負極在 X=8.7、正極在 X=13.78 mm。兩組端子分別向外進線。端子高估 10 mm，焊腳自 PCB 上表面向下 3 mm，含腳預估包絡 33 × 16 × 13 mm。安裝前請量測孔徑、節距、焊腳與工具空間。
- 依外觀選用 [KiCad TO-252-2](https://gitlab.com/kicad/libraries/kicad-packages3D/-/blob/master/Package_TO_SOT_SMD.3dshapes/TO-252-2.step)，© 2023 Ray Benitez，[CC BY-SA 4.0 含 KiCad 例外](../../../library/licenses/KiCad-packages3D-LICENSE.md)。原檔引腳埋入封裝，組裝時從塑殼扣除金屬體積以免重覆計算。兩顆 D4184 字樣僅供外觀識別。電阻沿用 hwparts 的 0805 模型。端子依 CAN 板的做法調整外殼與方向，省略內部螺紋、銅箔走線與焊錫。僅供機構配置，未驗證接線或額定值。
- 從 hw-assets 執行 `./review mos-trigger-33x16`。STEP 回讀檢查包絡、各實體有效性、重疊、八個開孔及四處進線與螺絲上方通道，khana 檢查分組干涉。檢視[外觀](preview.png)、[元件面](top.png)、[背面](back.png)、[板材剖面](section.png)、[進線](wire.png)、[端子剖面](clamps.png)。
