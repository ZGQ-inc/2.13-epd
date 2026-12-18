# 2.13-EPD 主控板 (ZIF 翻盖座版 · `pcb_zif`)

本目录包含 **2.13-EPD ZIF 版** 4 层主控板工程及生产文件。板载 **0.5mm 间距 24-Pin 双面接触 ZIF 翻盖座 (`AFC24-S24FIA-00`, `C262683`, `J3`)**，直接插接 `HINK-E0213A07-A1` 等标准 0.5mm 排线 2.13 寸电子墨水屏。

---

## 📐 硬件规格与关键特性

- **板卡尺寸**：`65.15 × 30.75 mm`（4 层板 `0.8 mm` 厚，推荐 `JLC04081H-7628` 免费叠层；50Ω 射频线宽已按 `0.8mm` 叠层收窄至 `0.18 mm`，全板过孔盖油 `0.50 / 0.30 mm`）
- **核心主控与时钟**：Pro 版采用 **`ESP32-C6FH8`**（8MB Flash, `C41459370`），Lite 版采用 **`ESP32-C6FH4`**（4MB Flash, `C6908287`）；`40 MHz` (`Y1`, `C18214314`) + 双 `32.768 kHz` (`Y_C6`/`Y2`, `C19723454`) + 顺络陶瓷天线 `SLDA31-2R450G-S2TF` (`ANT1`, `C6807751`)
- **全套已核验原厂规格器件（Pro）**：
  - `U4 CW2217BAAD` (`C5203993`, `DFN-12 4.0×2.5mm`, **`0x64`**, **EP Pad 13 悬空 NC**, 配 `R_SNS 10mΩ` 无交叉开尔文采样 + `TH_FG 10k B3435`)
  - `U10 NT3H2111W0FHKH` (`C710403`, `XQFN-8`, **`0x55`**, `Ci=50pF`, 中心块禁焊, 取消 `C_NFC`)
  - `U6 QMI8658A` (`C3021082`, 4+3+4+3 `Bosch_LGA-14_3x2.5mm_P0.5mm`, `SA0=GND → 0x6B`)
  - `U11 AW9523BTQR` (`C148077`, **`0x5B`**, 内部 `100kΩ` 下拉保持 `RSTN=GND` 待机 `0.1µA`)
  - `BZ1 MLT-5020` (`C94598`, `5.0×5.0×2.0mm`, `rot=180°` `+` 朝右上对齐 `VCC_3V3`) · `M1 LCM0720A3134F` (`C2895081`, 贴装 `J2` 旁手焊/不进 CPL)
  - `U3 TP4057`（关机 `VBUS` 自动红/绿充电指示，开机可经 `AW9523 P0_3` 静音）· `SW1 MSK12C02` (`C431540`) · `SW2/SW3 TSC4A` (`C2906284`) · `SW4 GT-TC024S` (`C963197`)
  - `U7 CHT40MEMS` (`0x44`) · `U8 LTR-303ALS-01` (`0x29`) · `U9 BM8563EHA` (`0x51`, `BAV70` 常供 `VDD_RTC`)
- **I²C 地址表（零冲突）**：`0x29` LTR-303 · `0x44` CHT40MEMS · `0x51` BM8563 · `0x55` NT3H2111 · `0x5B` AW9523B · `0x64` CW2217BAAD · `0x6B` QMI8658A
- **背面测试点**：`B.Cu` 镀金测试焊盘 `TP1..TP8`（`GND`, `3V3`, `EN`, `BOOT`, `5V`, `BAT`, `TX0/GPIO16`, `RX0/GPIO17`）
- **配置与 BOM**：
  - **Pro** ([`BOM_SZLCSC_Pro.csv`](BOM_SZLCSC_Pro.csv) / [`BOM_JLCSMT_Pro.csv`](BOM_JLCSMT_Pro.csv))：**56 行 / 120 颗**（`CPL_JLCSMT_Pro.csv` / `CPL_JLCSMT.csv`：**119 颗**，排除手焊 `M1`）
  - **Lite** ([`BOM_SZLCSC_Lite.csv`](BOM_SZLCSC_Lite.csv) / [`BOM_JLCSMT_Lite.csv`](BOM_JLCSMT_Lite.csv))：**45 行 / 99 颗**（`CPL_JLCSMT_Lite.csv`：**99 颗**）
- **验证状态**：KiCad 10 实测 **`Unconnected=0, Errors=0, Parity=0, Violations/Warnings=0, SCH ERC=0`**（已将 `J3` `Pin 1 ↔ Pin 24` 翻转为 **下 `1`（配首脚三角）/ 上 `24`**，匹配 `HINK-E0213A07-A1` 实测方向，零外壳/器件变动）；[`../eda_pro/epd213_c6_zif_EasyEDA_Pro_Import.zip`](../eda_pro/epd213_c6_zif_EasyEDA_Pro_Import.zip) 实测 **`SCH ERC=0, DRC Unconn=0, Errors=0`**。

---

## 📁 文件清单

| 文件 / 目录 | 说明 |
| :--- | :--- |
| [`epd213_c6_zif.kicad_pcb`](epd213_c6_zif.kicad_pcb) / [`.kicad_pro`](epd213_c6_zif.kicad_pro) / [`.kicad_sch`](epd213_c6_zif.kicad_sch) | KiCad 10 工程源码 |
| [`../eda_pro/epd213_c6_zif_EasyEDA_Pro_Import.zip`](../eda_pro/epd213_c6_zif_EasyEDA_Pro_Import.zip) | **嘉立创 EDA 专业版 KiCad-8 导入包（领券下单推荐）** |
| [`epd213_c6_zif.epro2`](epd213_c6_zif.epro2) | ⚠️ **历史快照（2026-12-16）**：不含后续 `WS2812B-1313-V6` 丝印及 `J3 Pin 1 ↔ 24` 翻转；下次打样请直接用 `Gerber_PCB_zif.zip` 或从新版 `../eda_pro/epd213_c6_zif_EasyEDA_Pro_Import.zip` 重新导入 |
| [`BOM_JLCSMT_Pro.csv`](BOM_JLCSMT_Pro.csv) / [`BOM_JLCSMT_Lite.csv`](BOM_JLCSMT_Lite.csv) | 嘉立创 SMT 物料清单（Pro 含手焊 `M1`，贴片时跳过 `M1`） |
| [`BOM_SZLCSC_Pro.csv`](BOM_SZLCSC_Pro.csv) / [`BOM_SZLCSC_Lite.csv`](BOM_SZLCSC_Lite.csv) | 立创商城配单表（UTF-8 BOM） |
| [`CPL_JLCSMT.csv`](CPL_JLCSMT.csv) / [`CPL_JLCSMT_Pro.csv`](CPL_JLCSMT_Pro.csv) / [`CPL_JLCSMT_Lite.csv`](CPL_JLCSMT_Lite.csv) | 嘉立创 SMT 贴片坐标（`CPL_JLCSMT.csv` 等价于 Pro 119 颗） |
| [`Gerber_PCB_zif.zip`](Gerber_PCB_zif.zip) / [`gerber/`](gerber/) | 一键下单 4 层 Gerber + 钻孔文件 |
| [`epd213_c6_zif.zip`](epd213_c6_zif.zip) | KiCad 完整工程打包 |
| [`../stl/case_front_zif.stl`](../stl/case_front_zif.stl) | 配套 ZIF 专用前壳 |
