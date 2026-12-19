# 凌壹 Q10 雙網口迷你主機外殼參考模型

![前側](front.png)
![後側](rear.png)

目標是 Intel 6／7 代、雙千兆網口、雙 M.2 的 Q10。外形和接口配置取自使用者提供的壁掛尺寸圖與旗艦版正背面圖。圖上沒有 Q10 型號標示，未能確認與實機共用同款面板。適合初步機構排布和走線，精確配合前須對照實機。

- 外形為 127.5 × 127.5 × 44.6 mm。以正面左下角為原點，X 向右，Y 朝背面，Z 向上。
- 前面有兩個 USB-A、USB-C、音訊、電源鍵和重設孔。後面從背面看由左到右為直流電源、兩個網口、上 HDMI 下 DP、上下兩個 USB-A。
- 依正背圖左右邊界分別換算，前面橫向約 562 像素，後面約 561 像素，垂直方向約 202 像素。接孔中心、孔形、格柵、壁厚與圓角為估值。側邊只見一面，另一面採鏡像。
- 外框、上蓋、底蓋依外觀分成三個實體，未推定內部卡扣、螺柱、腳墊或壁掛孔。沒有電子零件、插座或按鍵實體。
- 現有開源 [build123d 外殼範例](https://github.com/fingerskier/pi-plugins/blob/main/packages/pi-build123d/examples/enclosure.py) 可參考分件與圓角方式，未找到能核對本版孔位的現成 STEP。

## 重建

使用工作區的 build123d、cad-khana、cadgen。依序執行以下任務。驗證腳本直接讀取 STEP 與圖片像素基準，檢查尺寸、零件重疊、孔位與通孔。這些檢查只反映模型與參考圖的一致性。

```sh
jobdesk run --why '外殼幾何檢查' -- khana check assembly.py
jobdesk run --why '匯出 STEP' -- khana run export.py
jobdesk run --why '回讀 STEP 檢查接孔' -- khana run verify.py
jobdesk run --why '渲染與剖切' -- sh snapshots.sh
```
