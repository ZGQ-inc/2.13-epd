# 2.13" E-Paper Smart Badge & Desktop Tag (ESP32-C6 Bare SoC)

开源 **2.13 英寸单色墨水屏（212 × 104，SSD1675A / IL3897）** 极致轻薄硬件与外壳全栈方案，面向盒马 2.13" 拆机电子价签（兼容 **0.5 mm 24-Pin ZIF 插接款** `HINK-E0213A07-A1` / `E213A18` 与 **0.8 mm 24-Pin 裸排线焊接款** `HINK-E0213A41-FPC`）。

---

## 🧩 2 × 2 × 2 模块化组合矩阵

| 维度 | 选项 1 | 选项 2 | 说明 |
| :--- | :--- | :--- | :--- |
| **屏幕接口 PCB** | **`pcb_zif`** (0.5mm 上下双接座) | **`pcb_solder`** (0.8mm 沉金焊盘) | 4 层 0.8mm 沉金（兼容嘉立创 4 层券规范：`≥5 mil` 线距、`0.30 mm` 过孔、`≤100×100 mm`） |
| **功能等级 BOM** | **`Pro`** (全传感器 + 库仑计 + NFC) | **`Lite`** (极简纯屏 + 双晶振改单晶振 + ADC 欠压) | 同板布局，通过 BOM / DNP 一键区分 |
| **前盖 (`Front`)** | **`case_front_zif.stl`** | **`case_front_solder.stl`** | 取消亚克力与螺母，外框 `72.3 × 38.7 mm`，正面防刮边框，预留 FPC 弯折槽，卡扣直扣 |
| **后盖 (`Back`)** | **`case_back_standard.stl`** (整机 **10.90 mm**) | **`case_back_longlife.stl`** (整机 **13.90 mm**) | 适配 `303040` (350–400 mAh) 或 `603040` (750–800 mAh) 锂电池，均薄于原价签 14.0 mm |

---

## 📁 目录结构

```text
2.13epd/
├── README.md
├── LICENSE
├── hardware/
│   ├── BOM.md                      # Pro / Lite / ZIF / Solder 全套物料清单与引脚定义
│   ├── pcb_zif/                    # 0.5mm 插接版 KiCad 工程、BOM、CPL 与 Gerber 包
│   ├── pcb_solder/                 # 0.8mm 焊接版 KiCad 工程、BOM、CPL 与 Gerber 包
│   ├── nfc_fpc/                    # 贴于屏幕背面的 0.12mm 超薄 NFC FPC 线圈工程与 Gerber
│   ├── 3d_models/                  # 2 前盖 × 2 后盖 + 开关推钮 + 双侧键 STL
│   ├── renders/                    # PCB 3D 渲染、铜皮层视图与外壳四剖面公差校验图
│   └── scripts/                    # KiCad / FreeCAD 自动化生成与 DRC/空间审计脚本
```

---

## ✨ 硬件设计亮点

1. **ESP32-C6FH8 / FH4 裸芯片 (`QFN-32 5×5×0.85 mm`) + 2.4 GHz 陶瓷天线**：内置 8MB / 4MB Flash，省去外置 Flash 芯片；`40 MHz ±10ppm` 主晶振 + `24 nH` 谐波抑制 + `CLCCL` 射频匹配网络 + 左上角全层净空陶瓷天线（后方无电池铝膜遮挡）。
2. **双 `32.768 kHz` 晶振焊盘解耦**：`Y_C6` 接 C6 `GPIO0/GPIO1`（Lite/Pro 均贴），`Y_RTC` 接 `PCF8563T`（仅 Pro 贴），彻底避免共晶振停振。
3. **双键深睡唤醒 + 全组合按键**：`SW2` (`GPIO9` + `BAT54WS` 隔离至 `LP_GPIO2`) 与 `SW3` (`LP_GPIO3`) 均支持深睡唤醒、独立单击/双击/长按（翻页/返回/确认）及双键同按单击/双击/长按（Home）。
4. **超薄屏幕背面 NFC（正面感应）**：`0.12 mm` FPC 线圈（`47.0 × 25.0 mm`，双层 4 匝/层，估算电感 `≈ 4.51 µH`，搭 `ST25DV04KC` 约 `13.68 MHz` 谐振）+ `0.10 mm` 铁氧体抗金属磁片贴于屏幕背面，通过底部 4P 0.5mm 接口翻折连入主板 `ST25DV04KC`。
5. **RGB 待机零漏电设计**：`SK6805-EC15` 供电脚由 `AO3401A` P-MOS 高端开关受控断电，深度休眠不偷电。

---

## ✅ 自动化验证与生产文件状态

- **`pcb_zif` / `pcb_solder`**：均已通过 KiCad DRC（**`Unconnected: 0 | Errors: 0`**，仅余丝印压焊盘/孤立铜区类无害 warning），已生成完整 Gerber + Excellon 钻孔包、`BOM_JLCSMT_Pro.csv`、`BOM_JLCSMT_Lite.csv` 与 `CPL_JLCSMT.csv`。
- **`nfc_fpc`**：KiCad DRC 全绿通过（**`Unconnected: 0 | Errors: 0 | Violations: 0`**），已生成 `Gerber_NFC_FPC.zip`。
- **`3d_models`**：6 组外壳及按键帽（`case_front_zif`、`case_front_solder`、`case_back_standard`、`case_back_longlife`、`switch_cap_slim`、`button_cap_func`）均已输出水密 `.stl` 与 `.step` 文件，实测装配总厚度 `10.90 mm` / `13.90 mm`。
