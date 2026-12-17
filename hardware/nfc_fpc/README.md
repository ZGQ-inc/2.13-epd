# 2.13-EPD NFC 天线柔性软板 (`hardware/nfc_fpc` · **可选 / 非必要**)

> [!NOTE]
> **非必要 / 可选大面积增强版**：当前主线已提供低成本全版本通用的 **[`../nfc_fpc_universal/`（v3 零交叉 12 拼版，约 ¥4/颗）](../nfc_fpc_universal/README.md)**，线距更宽（`0.40 mm`）且无本板 `F.Cu` 尾部折角偏紧（`~0.048 mm`）的问题，日常打样优先推荐通用版。本目录仅在以下场景按需选用：① 手头有嘉立创 **FPC 5 片免费体验券**直接打开 `.epro2` 下单；② 实测通用版读卡距离偏短时，换用本板 `43.4×21.4 mm`（约 2× 面积）`2×3T` 线圈增强耦合。

本目录存放 **2.13-EPD** 使用的独立 2 层聚酰亚胺（Polyimide）13.56 MHz NFC 螺旋天线 FPC 软板工程与打板文件，贴附于 2.13 寸墨水屏玻璃背面并接入主板（`pcb_zif` / `pcb_solder`）的 `J4` 4P 接口（`F0504-H-04-10G-R`, `C510961`），配合主板 **`U10` (`NT3H2111W0FHKH`, `C710403`, 内置 `Ci = 50 pF`)** 工作。

---

## 📐 关键规格

- **尺寸**：主体 **`47.0 × 25.0 mm`**（含底部 `5.0 mm` 排线尾总高 `30.0 mm`，颈部 `R0.8` 防撕裂圆角）
- **线圈参数**：双面串联同向 **`2 × 3` 匝**（`43.4 × 21.4 mm`，线宽 `0.45 mm` / 线距 `0.45 mm` / 节距 `0.90 mm`）
- **电感与谐振估算**：Mohan 含 `0.10 mm` 铁氧体背衬估算 **`L ≈ 2.54 µH`**（不含铁氧体约 `2.27 µH`；电流片模型约 `2.99 µH`）；按 `50 pF + 4 pF 寄生 = 54 pF` 计算 **`f0 ≈ 13.59 MHz`**（装机贴合铁氧体后建议用 VNA 复测谐振点）
- **层数与厚度**：2 层纯铜天线 FPC（`F.Cu` / `B.Cu`），基材厚 **`0.12 mm` Polyimide**，尾端带 **`0.20 mm` PI 补强**（`2.50 × 3.20 mm`, `PI_Stiffener_0_20mm`）
- **接口**：`P1` — `0.5 mm` 间距 4-Pin `F.Cu` 金手指（`Pin 1-2: AC0`、`Pin 3-4: AC1`）
- **BOM**：纯无源天线软板（**0 SMT 贴片物料**，芯片 `NT3H2111W0FHKH` 位于主板 `U10`）
- **DRC 状态**：[`drc_nfc_fpc.json`](drc_nfc_fpc.json) 实测 **`Unconn = 0, Violations = 0`**

---

## 📁 文件清单

| 文件 / 目录 | 说明 |
| :--- | :--- |
| [`nfc_antenna_213.kicad_pcb`](nfc_antenna_213.kicad_pcb) / [`.kicad_pro`](nfc_antenna_213.kicad_pro) | KiCad 10 (`20260206`) 原生工程文件 |
| [`../eda_pro/nfc_antenna_213_EasyEDA_Pro_Import.zip`](../eda_pro/nfc_antenna_213_EasyEDA_Pro_Import.zip) | **嘉立创 EDA 专业版 KiCad-8 导入包（领免费券推荐）**：`DRC Unconn=0, Errors=0`；导入后请将 `User.1` 补强设至 `Bottom Stiffener Layer (0.20mm PI)`（`P1` 金手指在 Top 层）并确认 `Polyimide 0.12mm` |
| [`nfc_antenna_213.epro2`](nfc_antenna_213.epro2) | ✅ **最新直开工程（2026-12-16）**：已配置 `0.12 mm` Polyimide 双层、`2×3` 匝天线及 **`Bottom Stiffener Layer` `0.20 mm PI` 补强**（与 `F.Cu` 金手指异面），可直接打开领券下单 |
| [`Gerber_NFC_FPC.zip`](Gerber_NFC_FPC.zip) / [`gerber/`](gerber/) | 一键下单 2 层 FPC 纯净 10 文件 Gerber、PI 补强与钻孔文件 |
| [`nfc_antenna_213.zip`](nfc_antenna_213.zip) | KiCad 完整工程打包 |

---

## 🏭 嘉立创 FPC 下单建议

1. **领券提示**：直接传 KiCad Gerber 会提示 `-27 非 EDA 文件` 无法用券。请用嘉立创 EDA 专业版导入 [`../eda_pro/nfc_antenna_213_EasyEDA_Pro_Import.zip`](../eda_pro/nfc_antenna_213_EasyEDA_Pro_Import.zip)，勾选 **`5 片`** 以叠加 **`FPC 1-2 层 5 片免费 / 0 元体验券`**。
2. **基础参数**：**FPC 软板 · 2 层 · Polyimide · `0.12 mm` · 铜厚 `1/3 oz` · 覆盖膜黄色（Amber）或黑色 PI · 表面处理沉金（ENIG）**。
3. **补强与抗金属**：仅尾端 `2.50 × 3.20 mm` 加 **`0.20 mm` PI 补强**（位于 `Bottom Stiffener Layer`，压合总厚约 `0.32 mm`）；无需 SMT 贴片；装机时在 FPC 面向 PCB 的背面贴 **`0.10 mm` 铁氧体吸波磁片**。
