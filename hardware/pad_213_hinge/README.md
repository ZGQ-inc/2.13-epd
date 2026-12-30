# `pad_213_hinge`（原 `universal_hinge_pcb` V2）— 手柄 10P 翻盖灯翼小板（`52.0 × 10.5 mm`, 2L **`0.80 mm`** FR-4）

采用与 `2.13` 主体 `AFC24-S24FIA-00` (`C262683`) 同系列的 **`AFC24-S10FIA-00` (`C262680`)** `0.5 mm 10P` 下接后翻 FPC 座（`H=2.00 mm`）。当前专供 [`../pad_213/`](../pad_213/README.md) 手柄使用（`dock_213` V7 已升级为 [`../dock_213_hinge/`](../dock_213_hinge/README.md) 24P 传感器+补光小板）。

## 渲染展示（100% 3D 模型 + `bare` 裸板）

| 正面 (`C3151751` 阶梯舌片 + 靠边灯翼) | 背面 (居中 `AFC24-S10FIA-00`) | 等轴测 (`ISO`) | 裸板背面 (`bare`) |
| :---: | :---: | :---: | :---: |
| <img src="renders/universal_hinge_top.png" width="210" alt="Universal Hinge Top"> | <img src="renders/universal_hinge_bottom.png" width="210" alt="Universal Hinge Bottom"> | <img src="renders/universal_hinge_iso.png" width="210" alt="Universal Hinge ISO"> | <img src="renders/universal_hinge_bare_bottom.png" width="210" alt="Universal Hinge Bare Bottom"> |

## V2 核心改进

- **精确官方 `C3151751` 夹板式公头封装**：顶边切出 **`6.10 × 0.90 mm` 阶梯舌片**（`Edge.Cuts`），双面 12P `0.30 × 1.50 mm @ 0.50 mm`（`Y=+1.05 mm`）+ 两侧 `0.70 × 1.40 mm` 固定 GND 夹片（`A12..A1` / `B1..B12` 与立创 EDA 官方封装 1:1 核验）。
- **单座居中复用（零跳线）**：唯一 `J_FPC_H` (`AFC24-S10FIA-00`) 置于 **`X=26.0 mm, Y=6.8 mm`（正对公头中线，开口朝南）**；`pad_213` 外壳排线通道相应拓宽至 `X=-4.5..+10.5 mm`，以兼容相对手柄中心的 `+4.40 mm` 偏置。
- **双色补光灯外移防光衰**：`LED_CW1` (`X=2.6 mm`) / `LED_WW1` (`X=6.2 mm`)、`LED_CW2` (`X=45.8 mm`) / `LED_WW2` (`X=49.4 mm`) 尽量靠边，缩短与柔光导光窗距离。

## 两种复用装配模式

| 装配目标 | 尺寸处理 | 必贴（共用核心） | 按需贴装 | 空焊（DNP） |
| :--- | :--- | :--- | :--- | :--- |
| **手柄 `pad_213`** | **保留整板 `52.0 × 10.5 mm`** | `J_PLUG` (`C3151751`) + `R_CC` (`47 kΩ`, `C25792`) + `D_DP/D_DM` (`C84374`) + `J_FPC_H` (`AFC24-S10FIA-00`, `C262680`) | `CW1/2` (`C375469`) + `WW1/2` (`C48689640`) + `4×100 Ω` (`C25076`) | 无 |
| **底座 `dock_v4`** | 沿 `X=13 / 39 mm` 邮票孔**折断/剪掉两翼 → `26.0 × 10.5 mm`** | 同上（直接共用 `AFC24-S10FIA-00` 接主板 `J_HINGE`） | 无 | 两翼灯与 `100 Ω` 电阻 |

## 核验与产线交付物

- **DRC**：[`drc_universal_hinge.json`](drc_universal_hinge.json) — **`0` errors / `70` warnings / `0` unconnected**
- **产线包（打样必选 `0.8 mm` 板厚！）**：
  - Gerber：[`Gerber_universal_hinge_pcb.zip`](Gerber_universal_hinge_pcb.zip) · 工程包：[`universal_hinge.zip`](universal_hinge.zip) · EasyEDA Pro：[`../eda_pro/universal_hinge_EasyEDA_Pro_Import.zip`](../eda_pro/universal_hinge_EasyEDA_Pro_Import.zip)
  - 采购 BOM：[`BOM_SZLCSC_universal_hinge.csv`](BOM_SZLCSC_universal_hinge.csv) · 贴片 BOM（**`7` 行 / `13` 颗 / `0` 空料号**）：[`BOM_JLCSMT_universal_hinge.csv`](BOM_JLCSMT_universal_hinge.csv) · [`CPL_JLCSMT_universal_hinge.csv`](CPL_JLCSMT_universal_hinge.csv)
- **FPC 排线规格**：**同向（Type-A）`10P 0.5 mm` 间距、`0.30 mm` 厚**（匹配 `AFC24-S10FIA-00`）。
- **说明**：旧目录 `../old/dock_v4_hinge_legacy/` 与 `../old/pad_213_hinge_legacy/` 为 V4 废弃版本；手柄转轴小板请使用本目录 [`pad_213_hinge/`](.)，底座 V7 请使用 [`../dock_213_hinge/`](../dock_213_hinge/README.md)。
