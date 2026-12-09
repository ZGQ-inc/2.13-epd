# 2.13-EPD 主控板 (ZIF 翻盖座版 · `pcb_zif`)

本目录包含 **2.13-EPD ZIF 版** 4 层主控板工程及生产文件。板载 **0.5mm 间距 24-Pin 双面接触 ZIF 翻盖座 (`AFC24-S24FIC-00`, `J3`)**，适合直接免焊接插接 `HINK-E0213A07-A1` 等标准 0.5mm 排线 2.13 寸电子墨水屏。

---

## 📐 硬件规格与关键特性

- **板卡尺寸**：`65.15 × 30.75 mm`（4 层板 `0.8 mm` 厚，ENIG 沉金工艺，受控阻抗）
- **核心主控与时钟**：Pro 版采用最高规格 **`ESP32-C6FH8`**（8MB Flash, `C41459370`），Std/Lite 版采用 **`ESP32-C6FH4`**（4MB Flash, `C6908287` 立创现货）+ `40 MHz` (`Y1`, `C18214314`) + 独立双 `32.768 kHz` 晶振（`Y_C6` 与 `Y2`）+ 陶瓷天线 `RFANT3216120A5T` (`ANT1`)
- **屏幕连接器**：`J3` — `AFC24-S24FIA-00`（LCSC: `C262683`，MOQ=5 编带，与原 `C262292` 同封装），24P 0.5mm 双接触下翻盖 ZIF 座
- **背面测试点**：`B.Cu` 左上角避开 `ANT1` 净空区的 2×3 沉金测试点（`TP1..TP6`：`GND` / `3V3` / `EN` / `BOOT` / `5V` / `BAT`）
- **配置共用一版 PCB**：
  - **Pro 完整版** ([`BOM_JLCSMT_Pro.csv`](BOM_JLCSMT_Pro.csv) / [`BOM_SZLCSC_Pro.csv`](BOM_SZLCSC_Pro.csv))：含 `ST25DV04KC` NFC、`MAX17048` 电量计、`QMI8658A` 6 轴、`SHT40-AD1B-R3` (`C2848306`)、`LTR-303ALS-01` 光照 (`C364577`, I2C `0x29`)、`PCF8563TS` RTC 与 `Y2`。
  - **Std 国产平替版** ([`BOM_JLCSMT_Std.csv`](BOM_JLCSMT_Std.csv) / [`BOM_SZLCSC_Std.csv`](BOM_SZLCSC_Std.csv))：功能与 Pro 完整一致，核心传感器与分立器件切换 Pin-to-Pin 在售国产件（`GXHT40AD` `C48887140`、`BM8563EHA` `C21390375`、`USBLC6-2SC6 UMW` `C2687116`、`BAT54WS 长电` `C22629`、`SH1.0-2P 品赞` `C41431902`），性价比最高。
  - **Lite 精简版** ([`BOM_JLCSMT_Lite.csv`](BOM_JLCSMT_Lite.csv) / [`BOM_SZLCSC_Lite.csv`](BOM_SZLCSC_Lite.csv))：同板不贴上述传感器/RTC/NFC 芯片，切换 `R_ADC1/R_ADC2` 分压采样。
- **DRC 状态**：[`drc_zif.json`](drc_zif.json) 已通过 `kicad-cli pcb drc --refill-zones --schematic-parity` 检查，**`Violations=0, Unconn=0, Errors=0, Parity=0`**。

---

## 📁 文件清单

| 文件 / 目录 | 说明 |
| :--- | :--- |
| [`epd213_c6_zif.kicad_pcb`](epd213_c6_zif.kicad_pcb) / [`.kicad_pro`](epd213_c6_zif.kicad_pro) / [`.kicad_sch`](epd213_c6_zif.kicad_sch) | KiCad 工程源码 |
| [`epd213_c6_zif.epro2`](epd213_c6_zif.epro2) | **嘉立创 EDA 专业版直接可用工程（推荐领券下单）**：已补全 `J1`/`SW1` 共 4 颗 NPTH 定位孔、合并闭合板框并排除 `TP*` 裸铜焊盘出 BOM |
| [`BOM_JLCSMT_Pro.csv`](BOM_JLCSMT_Pro.csv) / [`BOM_JLCSMT_Std.csv`](BOM_JLCSMT_Std.csv) / [`BOM_JLCSMT_Lite.csv`](BOM_JLCSMT_Lite.csv) | 嘉立创 SMT 物料清单（Pro 旗舰 / Std 国产平替 / Lite 精简） |
| [`BOM_SZLCSC_Pro.csv`](BOM_SZLCSC_Pro.csv) / [`BOM_SZLCSC_Std.csv`](BOM_SZLCSC_Std.csv) / [`BOM_SZLCSC_Lite.csv`](BOM_SZLCSC_Lite.csv) | 立创商城配单表（UTF-8 BOM，手焊采买直传零报错） |
| [`CPL_JLCSMT.csv`](CPL_JLCSMT.csv) | 嘉立创 SMT 贴片坐标 |
| [`Gerber_PCB_zif.zip`](Gerber_PCB_zif.zip) / [`gerber/`](gerber/) | 一键下单 4 层 Gerber + 钻孔文件 |
| [`epd213_c6_zif.zip`](epd213_c6_zif.zip) | KiCad / 嘉立创 EDA 专业版完整工程打包（含源码 + Gerber + BOM/CPL） |
| [`../stl/case_front_zif.stl`](../stl/case_front_zif.stl) | 配套 14.4mm 宽排线槽 ZIF 专用前壳 |
