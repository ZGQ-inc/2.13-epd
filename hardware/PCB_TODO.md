# 2.13-EPD 硬件改版规格与待办清单 (`PCB_TODO`)

> **当前进度**：已删除 `Std` 档位；`BOM_JLCSMT_{Pro,Lite}.csv` 与 `BOM_SZLCSC_{Pro,Lite}.csv` 已全部切换为纯国产降本料号（仅 `U8` 保留光宝 `LTR-303ALS-01`、`U1` 保留 `ESP32-C6FH8`/`FH4`、`U6` 保留 `QMI8658A`）。  
> **下周任务**：按以下经原厂 PDF 实测核验的封装坐标、电路改动与外壳尺寸，更新 `scripts/sch_builder.py`、`scripts/build_213epd_pcbs.py`、`scripts/build_3d_components.py`、`scripts/build_213_enclosure_freecad.py`、`scripts/export_eda_pro.py`，重新生成 ZIF/Solder 两块 PCB、Gerber、STL、`.epro2` 与渲染图并跑通 KiCad DRC/ERC 全绿。

---

## 1. 需要重画 PCB 封装 / 改外围电路与局部布线的位号

| 位号 | 现料号 → 新料号 | 封装 / 引脚 / 外围精确规格（已核原厂规格书） | PCB & 外壳联动改动点 |
| :--- | :--- | :--- | :--- |
| **`U10`** | `ST25DV04K` → **`FSV8023`** (`C19192099`, 福芯微) | **`DFN-8-EP (2.0×2.0×0.55mm)`**，`P=0.50mm`，行距 `1.50mm`，EP `1.20×0.60mm`（左下 Pin1 逆时针：`1=VCC, 2=SCL, 3=SDA, 4=FD, 5=GND, 6=Vout, 7=RF1, 8=RF2`）；`I2C=0x55`；`C_TUN=23.5pF` typ | 重建原理图符号与 `2×2` 封装，重拉 `RF1/RF2 (7/8)`、`Vout (6 -> C32 0.1uF)`、`FD (4 -> NFC_GPO)`、`SCL/SDA (2/3)`；在 `NFC_AC0—NFC_AC1` 旁新增 **`C_NFC = 6.8pF` (`C1576`, 0402 C0G)** 使 4.51uH 线圈谐振 ~13.6MHz |
| **`U4`** | `MAX17048G` → **`CW2015CHBD`** (`C881838`, 赛微) | **`TDFN-8-EP (2.0×3.0mm)`**，`P=0.50mm`，EP `1.50×1.50mm -> GND`（`1=CTG->GND, 2=CELL, 3=VDD, 4=GND, 5=/ALRT->FG_ALRT, 6=QSTRT->GND, 7=SCL, 8=SDA`）；`I2C=0x62`；无需采样电阻 | Zone 4 `(36.8, 22.8)` 改 `2×3mm` 封装；将原 `C18` 改为 `1uF` (`C5137499`) 并新增 **`R_FG1` (`470R`, `C25117`, `BAT_RAW->CELL`)**、**`R_FG2` (`100R`, `C25076`, `BAT_RAW->VDD`)**、**`C_FG` (`1uF`, `VDD->GND`)**；`QSTRT` 直接接地 |
| **`U7`** | `SHT40` → **`CHT40MEMS`** (`C54305346`, 西博臣) | `DFN-4 (1.5×1.5×0.54mm)`，Pin1~4 与 `SHT40` 完全同序 (`1=SDA, 2=SCL, 3=VDD, 4=VSS`)，`I2C=0x44`；**图 8 推荐焊盘**：4 角盘 **`0.50×0.30mm`**，纵向中心距 **`0.80mm`**，左右总外跨 **`1.40mm`**（内距 `0.40mm` / 横向中心距 `0.90mm`），中心 `1.00×0.40mm` 裸露区无铜盘 | 在 `build_213epd_pcbs.py` 按图 8 收紧 `U7` (`62.2, 23.8` B.Cu) 横向盘距至 `±0.45mm`（原 `±0.70mm` 偏宽），保持中心禁走线与阻焊覆盖 |
| **`SW2/SW3`** | `B3U-3000P` → **`TSC4A 160gf-WZ 016`** (`C2906284`, 首韩) | **无定位柱 4-SMD 侧按**，`3.5×3.0×1.50mm`（比 `B3U-3000P` 薄 `0.10mm`），金属脚含壳宽 **`4.65mm`**，按柄宽 **`1.65mm`**、高 `1.0mm`、自盘中心向 `-Y` 探出 **`2.15mm`**（背沿 `+1.50mm`）；**Pad**: `1,2` 短接、 `3,4` 短接，`1.225×0.90mm`，外跨 **`5.05×2.40mm`**（中心 `(±1.9125, ±0.75)`） | 重画 `SW2/SW3` 封装与 Y 坐标使按柄末端齐平板外限位位置，核对 `R13/R_SW3/Y_C6` 间距；在 `build_213_enclosure_freecad.py` 微调侧键凸缘兜槽宽（`4.65mm` 壳宽 vs 原 `4.80mm`）与 `button_cap_func.stl` 咬合槽尺寸 |
| **`ANT1`** | `RFANT3216120A5T` → **`SLDA31-2R450G-S2TF`** (`C6807751`, 顺络) | `3.2×1.6×1.2mm`，`Pin 1 = Feeding`、`Pin 2 = NC (悬空)`；顺络 `Land Pattern`：馈电盘 `1.4×1.6mm`、NC 盘 `1.6×0.8mm`、内距 `2.2mm` | 按顺络尺寸更新 `ANT1` 焊盘，**移除/设 `R4` (`0R`) 为 DNP** 确保 `Pin 2` 严格悬空不接地，复查 `X=65.0` 右边净空 DRC |

---

## 2. 直接 Pin-to-Pin 复用原封装的位号（仅更新原理图料号、丝印与 `.epro2` / `STL`）

- `U9`: `BM8563EHA` (`C21390375`, `TSSOP-8`)
- `U2`: `USBLC6-2SC6` (`C2687116`, UMW `SOT-23-6`)
- `D2`: `BAT54WS L9` (`C22629`, CJ `SOD-323`)
- `Q1 / Q2 / Q3`: `AO3400A` (`C347475`) / `AO3401A` (`C347476`, UMW `SOT-23`)
- `J2`: `GT-A1002WRS-102SBT01` (`C41431902`, 品赞 `SH1.0-2P`)
- `J1`: `TYPE-C16PIN` (`C393939`, 首韩 16P 卧贴 `L=7.35mm`，建议可将 `2-NPTH` 从 `0.60` 放大至原厂 `0.65mm`，`5V/3A`)
- `Y_C6 / Y2`: `3K32.768XQ` (`C19723454`, 华昕 `3215 12.5pF`)
- 自建 `.step/.wrl` 3D 模型补齐：`CW2015CHBD`、`FSV8023`、`CHT40MEMS`、`TSC4A`、`SLDA31`；重新导出 Gerber / `.epro2` / `.zip` / 渲染图与 `kicad-cli` DRC/ERC 验证。
