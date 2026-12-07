# 2.13-EPD NFC 天线柔性软板 (`hardware/nfc_fpc`)

本目录存放 **2.13-EPD** 使用的独立 2 层聚酰亚胺（Polyimide）13.56MHz NFC 螺旋天线 FPC 软板工程与打板文件，连接主板（`pcb_zif` / `pcb_solder` Pro 版）的 `J_NFC` 4P 接口与板载 `U10` (`ST25DV04KC`) 动态 NFC 标签芯片。

---

## 📐 关键规格

- **尺寸**：`47.0 × 30.0 mm`
- **层数与厚度**：2 层纯铜天线 FPC（`F.Cu` / `B.Cu` 双面螺旋 + 桥接过孔），基材厚 **`0.12 mm`**，排线尾端带 **`0.20 mm`** PI 补强（`PI_Stiffener_0_20mm`）
- **接口**：`P1` — `0.5 mm` 间距 4-Pin 金手指尾端，插入主板 `J_NFC`
- **BOM**：纯无源天线软板（无需 SMT 贴片，主控芯片 `ST25DV04KC` 已位于主板 `U10`）
- **DRC 状态**：[`drc_nfc_fpc.json`](drc_nfc_fpc.json) 已通过 `kicad-cli pcb drc --refill-zones` 检查，**`Unconn=0, Errors=0`**。

---

## 📁 文件清单

| 文件 / 目录 | 说明 |
| :--- | :--- |
| [`nfc_antenna_213.kicad_pcb`](nfc_antenna_213.kicad_pcb) / [`.kicad_pro`](nfc_antenna_213.kicad_pro) | KiCad 8 (`20240108`) 原生工程文件 |
| [`Gerber_NFC_FPC.zip`](Gerber_NFC_FPC.zip) / [`gerber/`](gerber/) | 一键下单 2 层 FPC Gerber、PI 补强与钻孔文件 |
| [`../eda_pro/nfc_antenna_213_EasyEDA_Pro_Import.zip`](../eda_pro/nfc_antenna_213_EasyEDA_Pro_Import.zip) | 嘉立创 EDA 专业版一键导入压缩包 |

---

## 🏭 嘉立创 FPC 下单建议

1. 工艺选择 **FPC 软板**，层数 **2 层**，完成板厚 **`0.12 mm`**，建议选择 `1oz` 铜厚。
2. 补强选择：**按 `PI_Stiffener_0_20mm` 层在金手指区域压合 `0.20 mm` PI 补强**，表面处理 **ENIG 沉金**。
