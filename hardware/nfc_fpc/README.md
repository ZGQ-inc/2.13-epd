# 2.13-EPD NFC 天线柔性软板 (`hardware/nfc_fpc`)

本目录存放 **2.13-EPD** 使用的独立 2 层聚酰亚胺（Polyimide）13.56MHz NFC 螺旋天线 FPC 软板工程与打板文件，连接主板（`pcb_zif` / `pcb_solder` Pro 版）的 `J4` 4P 接口与板载 `U10` (`ST25DV04KC`) 动态 NFC 标签芯片。

---

## 📐 关键规格

- **尺寸**：`47.0 × 30.0 mm`
- **层数与厚度**：2 层纯铜天线 FPC（`F.Cu` / `B.Cu` 双面螺旋 + 桥接过孔），基材厚 **`0.12 mm`**，排线尾端带 **`0.20 mm`** PI 补强（`PI_Stiffener_0_20mm`）
- **接口**：`P1` — `0.5 mm` 间距 4-Pin 金手指尾端，插入主板 `J4`
- **BOM**：纯无源天线软板（无需 SMT 贴片，主控芯片 `ST25DV04KC` 已位于主板 `U10`）
- **DRC 状态**：[`drc_nfc_fpc.json`](drc_nfc_fpc.json) 已通过 `kicad-cli pcb drc --refill-zones` 检查，**`Unconn=0, Errors=0`**。

---

## 📁 文件清单

| 文件 / 目录 | 说明 |
| :--- | :--- |
| [`nfc_antenna_213.kicad_pcb`](nfc_antenna_213.kicad_pcb) / [`.kicad_pro`](nfc_antenna_213.kicad_pro) | KiCad 10 (`20260206`) 原生工程文件 |
| [`nfc_antenna_213.epro2`](nfc_antenna_213.epro2) | **嘉立创 EDA 专业版工程（推荐直接打开用于领券下单）**：已恢复正确 2 层 `Polyimide` (`0.12 mm`) 叠层、闭合 `BOARD_OUTLINE`、底部丝印镜像与背面 `0.20 mm` PI 补强（`BOTTOM_STIFFENER`） |
| [`Gerber_NFC_FPC.zip`](Gerber_NFC_FPC.zip) / [`gerber/`](gerber/) | 一键下单 2 层 FPC Gerber、PI 补强与钻孔文件 |
| [`nfc_antenna_213.zip`](nfc_antenna_213.zip) | KiCad / 嘉立创 EDA 专业版完整工程打包 |

---

## 🏭 嘉立创 FPC 下单建议

1. **省钱券提示**：嘉立创 `FPC 1-2层 5片免费打样券 / 0元体验券` 仅适用于 **嘉立创 EDA 工程**（直接传 KiCad Gerber 会提示 `-27 非 EDA 文件`），且需勾选 **`5片`**（选 `20片` 会失去体验价并产生百元以上喷镀/板费）。请用嘉立创 EDA 专业版打开 [`nfc_antenna_213.epro2`](nfc_antenna_213.epro2) 一键下单。
2. **基础参数**：工艺 **FPC 软板**，层数 **2 层**，基材 **Polyimide (聚酰亚胺)**，成品板厚 **`0.12 mm`**，铜厚建议 **`1/3 oz`**（常规免费档，或 `0.5 oz`），覆盖膜建议黄色或黑色 PI。
3. **补强设置**：仅在金手指区域加 **`0.20 mm` Polyimide (PI) 补强**（金手指 `P1` 在 Top 层，`.epro2` 已将 `2.50 × 3.20 mm` 补强精确放在 `Bottom Stiffener Layer`，压合总厚约 `0.32 mm`），表面处理 **`ENIG 沉金`**。无需贴片（无源线圈）。
