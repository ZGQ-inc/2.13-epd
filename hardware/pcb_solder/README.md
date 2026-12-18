# 2.13-EPD 主控板 (0.8mm 排线直焊版 · `pcb_solder`)

本目录包含 **2.13-EPD Solder 直焊版** 4 层主控板工程及生产文件。相比 ZIF 版省略了 24P 翻盖连接器，改为板缘 **0.8mm 间距 24-Pin 沉金焊接金手指 (`J3`)**，原生适配 `HINK-E0213A41-FPC` 等 0.8mm 排线拆机屏。

---

## 📐 硬件规格与关键特性

- **板卡尺寸**：`65.15 × 30.75 mm`（4 层板 `0.8 mm` 厚，推荐 `JLC04081H-7628` 免费叠层；50Ω 射频线宽已按 `0.8mm` 叠层收窄至 `0.18 mm`，全板过孔盖油 `0.50 / 0.30 mm`）
- **核心器件与特性**：与 `pcb_zif` 完全一致（`ESP32-C6FH8/FH4`、`CW2217BAAD 0x64` 悬空 EP + 无交叉开尔文 `R_SNS 10mΩ`、`NT3H2111W0FHKH 0x55`、`QMI8658A 0x6B` 4+3+4+3 `Bosch_LGA-14_3x2.5mm_P0.5mm`、`AW9523BTQR 0x5B`、`MLT-5020` 蜂鸣器、`LCM0720A3134F` 马达、`TP4057`、`MSK12C02`、`TSC4A`、`GT-TC024S`、`BM8563EHA` 常供 `VDD_RTC`、`CHT40MEMS`、`LTR-303ALS-01`、`TP1..TP8`）
- **配置与 BOM**：
  - **Pro** ([`BOM_SZLCSC_Pro.csv`](BOM_SZLCSC_Pro.csv) / [`BOM_JLCSMT_Pro.csv`](BOM_JLCSMT_Pro.csv))：**55 行 / 119 颗**（`CPL_JLCSMT_Pro.csv` / `CPL_JLCSMT.csv`：**118 颗**，排除手焊 `M1`）
  - **Lite** ([`BOM_SZLCSC_Lite.csv`](BOM_SZLCSC_Lite.csv) / [`BOM_JLCSMT_Lite.csv`](BOM_JLCSMT_Lite.csv))：**44 行 / 98 颗**（`CPL_JLCSMT_Lite.csv`：**98 颗**）
- **验证状态**：KiCad 10 实测 **`Unconnected=0, Errors=0, Parity=0, Violations/Warnings=0, SCH ERC=0`**（已将 `J3` `Pin 1 ↔ Pin 24` 翻转为 **下 `1`（配首脚三角）/ 上 `24`**，匹配 `HINK-E0213A41-FPC` 实测方向，零外壳/器件变动）；[`../eda_pro/epd213_c6_solder_EasyEDA_Pro_Import.zip`](../eda_pro/epd213_c6_solder_EasyEDA_Pro_Import.zip) 实测 **`SCH ERC=0, DRC Unconn=0, Errors=0`**。

---

## 📁 文件清单

| 文件 / 目录 | 说明 |
| :--- | :--- |
| [`epd213_c6_solder.kicad_pcb`](epd213_c6_solder.kicad_pcb) / [`.kicad_pro`](epd213_c6_solder.kicad_pro) / [`.kicad_sch`](epd213_c6_solder.kicad_sch) | KiCad 10 工程源码 |
| [`../eda_pro/epd213_c6_solder_EasyEDA_Pro_Import.zip`](../eda_pro/epd213_c6_solder_EasyEDA_Pro_Import.zip) | **嘉立创 EDA 专业版 KiCad-8 导入包（领券下单推荐）** |
| [`epd213_c6_solder.epro2`](epd213_c6_solder.epro2) | ⚠️ **历史快照（2026-12-16）**：不含后续 `WS2812B-1313-V6` 丝印及 `J3 Pin 1 ↔ 24` 翻转；下次打样请直接用 `Gerber_PCB_solder.zip` 或从新版 `../eda_pro/epd213_c6_solder_EasyEDA_Pro_Import.zip` 重新导入 |
| [`BOM_JLCSMT_Pro.csv`](BOM_JLCSMT_Pro.csv) / [`BOM_JLCSMT_Lite.csv`](BOM_JLCSMT_Lite.csv) | 嘉立创 SMT 物料清单（Pro 含手焊 `M1`，贴片时跳过 `M1`） |
| [`BOM_SZLCSC_Pro.csv`](BOM_SZLCSC_Pro.csv) / [`BOM_SZLCSC_Lite.csv`](BOM_SZLCSC_Lite.csv) | 立创商城配单表（UTF-8 BOM） |
| [`CPL_JLCSMT.csv`](CPL_JLCSMT.csv) / [`CPL_JLCSMT_Pro.csv`](CPL_JLCSMT_Pro.csv) / [`CPL_JLCSMT_Lite.csv`](CPL_JLCSMT_Lite.csv) | 嘉立创 SMT 贴片坐标（`CPL_JLCSMT.csv` 等价于 Pro 118 颗） |
| [`Gerber_PCB_solder.zip`](Gerber_PCB_solder.zip) / [`gerber/`](gerber/) | 一键下单 4 层 Gerber + 钻孔文件 |
| [`epd213_c6_solder.zip`](epd213_c6_solder.zip) | KiCad 完整工程打包 |
| [`../stl/case_front_solder.stl`](../stl/case_front_solder.stl) | 配套直焊版专用前壳 |
