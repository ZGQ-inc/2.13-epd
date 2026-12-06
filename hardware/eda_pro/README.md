# 嘉立创 EDA 专业版 (EasyEDA Pro) 导入与打样工程包

本目录包含全套三块电路板专门降维适配 **KiCad 8 (`20240108`) 标准语法** 并通过 KiCad CLI 零错误 DRC 校验的 **嘉立创 EDA 专业版导入工程包（`*_EasyEDA_Pro_Import.zip`）**：

| 工程压缩包 | 适用对象 | 工艺参数建议 | 内附生产对照文件 |
| :--- | :--- | :--- | :--- |
| **`epd213_c6_zif_EasyEDA_Pro_Import.zip`** | 0.5 mm 24P ZIF 插接版主板 (`HINK-E0213A07-A1` / `E213A18`) | **4 层板 · 0.8 mm · 沉金 ENIG · 黑色哑光阻焊** | `.kicad_pcb` + `.kicad_pro` + `BOM_JLCSMT_{Pro,Lite}.csv` + `CPL_JLCSMT.csv` + 导入指南 |
| **`epd213_c6_solder_EasyEDA_Pro_Import.zip`** | 0.8 mm 24P 焊接版主板 (`HINK-E0213A41-FPC`) | **4 层板 · 0.8 mm · 沉金 ENIG · 黑色哑光阻焊** | `.kicad_pcb` + `.kicad_pro` + `BOM_JLCSMT_{Pro,Lite}.csv` + `CPL_JLCSMT.csv` + 导入指南 |
| **`nfc_antenna_213_EasyEDA_Pro_Import.zip`** | 屏幕背面 NFC 天线 FPC（兼容 ZIF / Solder） | **2 层 FPC 软板 · 0.12 mm 聚酰亚胺 · 0.20 mm PI 补强** | `.kicad_pcb` + `.kicad_pro` + 导入指南 |

---

## 快速导入 嘉立创 EDA 专业版

1. 打开 **[嘉立创 EDA 专业版在线编辑器](https://pro.lceda.cn/editor)** 或专业版桌面端。
2. 点击左上角 **文件 → 导入 → KiCad**，选择对应的 `*_EasyEDA_Pro_Import.zip`。
3. 勾选 **「导入网络」** 与 **「保留原始板框」** 后确认导入。
4. 导入后在 PCB 画布执行一次 **工具 → 重建所有铺铜（`Shift+B`）**，即可恢复 `In1.Cu (GND)` 与 `In2.Cu (VCC_3V3)` 完整热焊盘连接，随后可另存为 `.epro` 或直接点击右上角 **下单 PCB / 嘉立创 SMT**。

> 💡 **免编辑直接打样**：如果不需要在 EDA 中修改布线，各板卡目录已附带预通过 DRC 的直接投产压缩包：
> - ZIF 主板 Gerber：[Gerber_PCB_zif.zip](../pcb_zif/Gerber_PCB_zif.zip)
> - Solder 主板 Gerber：[Gerber_PCB_solder.zip](../pcb_solder/Gerber_PCB_solder.zip)
> - NFC FPC Gerber：[Gerber_NFC_FPC.zip](../nfc_fpc/Gerber_NFC_FPC.zip)
