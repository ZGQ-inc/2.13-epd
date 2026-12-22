# 2.13-EPD 硬件设计与 3D 打印组装指南 (`hardware/`)

本目录包含 **2.13-EPD**（ESP32-C6 2.13 寸便携墨水屏胸牌/工牌）的完整硬件工程、2026-12-16 最新 `.epro2` 与 EasyEDA Pro 导入包、生产 Gerber/SMT、无螺丝卡扣外壳 STL 与 STEP 模型，以及最新产品级 3D 渲染预览图。

> 📘 **深入阅读电路与结构巧思**：详见 **[`DESIGN.md`](DESIGN.md)**（涵盖 `D5+Q3` 旁路供电、`CW2217BAAD` 开尔文采样、`NT3H2111` 单线圈 NFC、`AW9523B` 零待机设计、排线铣槽、双前壳/双后盖 `build123d` 结构、加高侧键及已知局限）。  
> 🧩 **跨版本通用附件**：**[通用 NFC 天线 FPC v3 & 12 拼版 (`nfc_fpc_universal/`)](nfc_fpc_universal/README.md)**（零交叉 `0.35/0.40mm` 全同心 `R` 圆角、`98.8×98.8mm` 12 拼） · **[通用超薄磁吸配重底座 v3 (`universal_v_stand/`)](universal_v_stand/README.md)**（`64×35×9.95mm ≤1cm`、适配 `Fe5×2+Fe10` 汽车铁块、独立侧暗线隧道、`4×N52` 墙面磁吸、`4×Ø6×0.5mm` 脚垫）。

## 🖼️ 最新硬件与外壳渲染画廊

| `combo_v3` 主板正面 (`F.Cu`) | `combo_v3` 主板背面 (`B.Cu`) | `combo_v3` 等轴测 (`ISO`) | 3 拼版 (`panel_combo_3up`) |
| :---: | :---: | :---: | :---: |
| <img src="pcb_combo_v3/renders/combo_v3_top.png" width="210" alt="2.13 combo_v3 Top"> | <img src="pcb_combo_v3/renders/combo_v3_bottom.png" width="210" alt="2.13 combo_v3 Bottom"> | <img src="pcb_combo_v3/renders/combo_v3_iso.png" width="210" alt="2.13 combo_v3 ISO"> | <img src="panel_combo_3up/renders/panel_combo_3up_top.png" width="210" alt="2.13 3-UP Panel"> |

| `combo_v3` 裸板正面 (`bare`) | `combo_v3` 裸板背面 (`bare`) | `combo_v3` 裸板等轴测 (`bare`) | `pcb_combo` 基线裸板 |
| :---: | :---: | :---: | :---: |
| <img src="pcb_combo_v3/renders/combo_v3_bare_top.png" width="210" alt="2.13 combo_v3 Bare Top"> | <img src="pcb_combo_v3/renders/combo_v3_bare_bottom.png" width="210" alt="2.13 combo_v3 Bare Bottom"> | <img src="pcb_combo_v3/renders/combo_v3_bare_iso.png" width="210" alt="2.13 combo_v3 Bare ISO"> | <img src="pcb_combo/renders/pcb_combo_bare_top.png" width="210" alt="2.13 combo Baseline Bare"> |

| 参数总览与正交三视图 | 产品多角度渲染 | 内部结构特写 | 精确剖面图 |
| :---: | :---: | :---: | :---: |
| <img src="renders/product_spec_sheet.png" width="210" alt="2.13 Spec Sheet"> | <img src="renders/enclosure_b123d_assembled.png" width="210" alt="2.13 Assembled"> | <img src="renders/enclosure_b123d_interior.png" width="210" alt="2.13 Interior"> | <img src="renders/enclosure_b123d_sections.png" width="210" alt="2.13 Sections"> |

---

## 📂 目录结构说明

```text
hardware/
├── README.md                  # 本指南（硬件版本、打印参数、卡扣外壳组装与结构说明）
├── BOM.md                     # 核心物料选型与立创元器件清单
├── PRICE_REFERENCE.md         # 顶配 (Pro) 硬件成本与单套采购参考价格 (含逐行 BOM 报价)
├── PCB_TODO.md                # 下周 PCB 封装/原理图/外壳同步改版精确尺寸清单
├── pcb_combo/                 # [基线保留] ZIF + 直焊二合一单设计主板 (65.0×30.6mm, DRC 0/0/0)
│   ├── epd213_c6_combo.kicad_{pcb,pro,prl}
│   ├── epd213_c6_combo.zip    # 3 文件 KiCad 工程包 (.kicad_pcb / .kicad_prl / .kicad_pro)
│   └── Gerber_PCB_combo.zip   # 一键下单 Gerber 压缩包 (13 文件)
├── pcb_combo_v3/              # 🎯 [当前主线] SY6970 OTG_EN + 330Ω ILIM + 正面 W25Q128 16MB + J_EXT/PPTC/ATECC608B (DRC 0/0/0)
│   ├── README.md
│   ├── epd213_c6_combo_v3.kicad_{pcb,pro,prl}
│   ├── epd213_c6_combo_v3.zip # 3 文件 KiCad 工程包
│   ├── BOM_SZLCSC_Pro_v3.csv / BOM_JLCSMT_Pro_v3.csv  # 63 行 / 137 颗
│   ├── CPL_JLCSMT_Pro_v3.csv  # 136 颗贴片坐标
│   ├── Gerber_PCB_combo_v3.zip # 一键下单 Gerber 压缩包 (13 文件)
│   ├── drc_combo_v3.json      # KiCad DRC 验证报告 (0 errors / 0 warnings / 0 unconn)
│   └── renders/               # 正反面与等轴测 3D 渲染图
├── panel_combo_3up/           # 🎯 单设计 3 拼版 (3× 相同 combo_v3 横排, 75.0×95.8mm, DRC 0/0/0)
│   ├── epd213_panel_combo_3up.kicad_{pcb,pro,prl}
│   ├── epd213_panel_combo_3up.zip  # 3 文件 KiCad 工程包 (.kicad_pcb / .kicad_prl / .kicad_pro)
│   ├── Gerber_Panel_Combo_3UP.zip  # 一键下单 Gerber 压缩包 (13 文件)
│   └── renders/               # 拼板正反面与等轴测 3D 渲染图
├── nfc_fpc/                   # [非必要/可选增强] 2.13 专用 2 层 NFC 天线 FPC (47×25mm, 体验券/大面积保底)
├── nfc_fpc_universal/         # 🎯 [推荐主方案] 通用 2 层 NFC 天线 FPC v3 (29.6×19.5mm + 12 拼版, 98.8×98.8mm, 共用 3.98)
│   ├── README.md
│   ├── nfc_antenna_213.kicad_{pcb,pro,prl}
│   ├── drc_nfc_fpc.json       # KiCad DRC 验证报告 (Unconn=0, Errors=0)
│   ├── nfc_antenna_213.epro2  # 最新直开工程 (2026-12-16，已含底层 0.20mm PI 补强)
│   ├── Gerber_NFC_FPC.zip     # 一键下单 Gerber 压缩包
│   └── gerber/                # 完整 Gerber + Stiffener + 钻孔文件
├── eda_pro/                   # KiCad 8 清洗 EasyEDA Pro 导入包 (combo_v3 / panel_combo_3up 均 DRC=0/0/0，不含 .epro2)
├── stl/                       # 9 个直接切片打印的水密 STL (watertight=True)
│   ├── case_front_zif.stl     # ZIF 版前壳 (14.4mm FPC 弯折槽，对称圆弧下沉 LTR-303ALS-01 光窗)
│   ├── case_front_solder.stl  # 直焊版前壳 (21.4mm FPC 弯折槽，其余结构同 ZIF)
│   ├── case_back_standard.stl # 标准超薄后盖 (适配 303040，内侧 NFC 槽 + M1 压紧突起，整机 10.95mm)
│   ├── case_back_longlife.stl # 长续航加厚后盖 (适配 603040，内侧 NFC 槽 + M1 压紧突起，整机 13.95mm)
│   ├── button_cap_func.stl    # SW2 / SW3 圆润弧顶微动键帽 (需打印 ×2)
│   ├── switch_cap_slim.stl    # SW1 MSK12C02 (1.0–1.5mm 柄公差适配) 电源拨动开关滑帽
│   ├── lanyard_pin.stl        # 沙漏型防滑挂绳限位销 (侧面齐平卡槽安装，防晃动)
│   ├── light_pipe_rgb.stl     # LED1 (WS2812B-1313-V6 RGB) 圆形卡入式导光柱 (须透明 PETG 打印)
│   └── light_pipe_aux.stl     # C 口旁 LED2~LED5 四色辅助灯导光条 (须透明 PETG 打印)
├── 3d_models/                 # 8 个壳体零件 STEP 与 components/ 元件 STEP/WRL 库
└── renders/                   # PCB / NFC FPC / 3D 装配与空间干涉检查渲染图
```

---

## ⚡ 主板版本与硬件亮点

1. **统一二合一主线（旧 `pcb_zif/` 与 `pcb_solder/` 已归档至 `local/archive_hardware/`）**：
   - [`pcb_combo_v3/`](pcb_combo_v3/README.md)：**当前主线**（`SY6970QCC` OTG + 正面 `W25Q128JVPIQ` 16MB + `R_EPDCS` + `D_VBUS` + `2.2kΩ` I²C + `J_EXT` 4P 扩展焊盘 + 加粗 `BAT_NEG`），同时保留 `J3`（0.5mm ZIF）与 `J3_SLD`（0.8mm 直焊金手指），**DRC `0/0/0`**。
   - [`pcb_combo/`](pcb_combo/)：上一代 `TP4057` 二合一基线工程（保留未动）。
2. **独立双 32.768kHz 晶振设计**：板载主晶振 `Y1` (40MHz) 与两颗 32.768kHz 晶振 **`Y_C6`（ESP32-C6RTC 低功耗时钟）+ `Y2`（`PCF8563T` 外置精准 RTC）**。
3. **B.Cu 背面测试点阵**：主板背面左上角（远离右上角 `ANT1` 陶瓷天线净空区）预留 2×3 沉金测试焊盘 `TP1..TP6`（`GND`, `3V3`, `EN`, `BOOT`, `5V`, `BAT`）。
4. **结构与光学细节**：
   - **无亚克力裸屏沉台 + 前壳直出屏框**：`69.80 × 35.10 mm` 紧凑卡扣壳体（`65.15 × 30.75 × 0.8 mm` 4 层板）。
   - **LTR-303ALS-01 下沉斜坡视窗**：前壳在 `U8 LTR-303ALS-01` 位置采用对称 `R=0.54mm` 圆弧下沉斜坡（约 `50°` 广角视场），直接露出 `2.0 × 2.0 mm` 感光芯片，**不遮挡进光也不需导光柱**。
   - **LED1 透明 PETG 导光柱**：仅 `LED1 WS2812B-1313-V6` 处设计圆柱台阶导光柱 [`light_pipe_rgb.stl`](stl/light_pipe_rgb.stl)，印后卡入前壳导光孔。
   - **工字哑铃防滑挂绳销**：挂绳穿过背壳顶边齐平开孔并绕入 [`lanyard_pin.stl`](stl/lanyard_pin.stl) 中心凹腰，压入背壳卡座合盖后锁死零晃动。

---

## 🖨️ 3D 打印建议参数 (`hardware/stl/`)

> **最新 `build123d` 外壳状态**：已通过 [`scripts/build_enclosure_213_b123d.py`](scripts/build_enclosure_213_b123d.py) 直接读取 ZIF/Solder 两块 `.kicad_pcb` 重新参数化生成全部 9 件水密 STL 与 STEP，修复旧版后盖撞击 `LED2..5` 的 16 处实心干涉并升级 `R0.80–0.85mm` 圆润倒圆角；经 **288（ZIF）/ 285（Solder）个真实 PCB 实体 + 官方 LCSC `J3/J4` 包络**校验为 **0 碰撞**（成品/透视/剖面/爆炸图见 [`renders/enclosure_b123d_*.png`](renders/)）。

| STL 文件名 | 实测尺寸 (`X × Y × Z mm`) | 层高 | 填充 / 支撑 | 建议材料与摆放 |
| :--- | :---: | :---: | :---: | :--- |
| [`case_front_zif.stl`](stl/case_front_zif.stl) / [`case_front_solder.stl`](stl/case_front_solder.stl) | `69.80 × 35.10 × 3.00` | `0.12 mm` | `100%` / 无需支撑 | PETG / PLA+ / 树脂；正面屏幕框朝下贴紧纹理 PEI 板（`R0.80mm` 圆角） |
| [`case_back_standard.stl`](stl/case_back_standard.stl) | `69.80 × 35.10 × 9.60` | `0.12 - 0.16 mm` | `100%` / 局部轻支撑 | PETG / PLA+；含**内侧** `27×27×0.45mm` NFC 贴片槽与 `M1` 压紧凸台（整机 `10.95 mm`） |
| [`case_back_longlife.stl`](stl/case_back_longlife.stl) | `69.80 × 35.10 × 12.60` | `0.12 - 0.16 mm` | `100%` / 局部轻支撑 | PETG / PLA+；加厚电池仓（适配 `603040` 800mAh，整机 `13.95 mm`），内侧 NFC 槽 |
| [`button_cap_func.stl`](stl/button_cap_func.stl) (**×2**) | `3.76 × 2.92 × 2.10` | `0.08 - 0.10 mm` | `100%` / 无需支撑 | 高韧性树脂或细喷嘴 PETG；加高 `1.82 mm` 侧键帽，打印 2 枚 (`SW2`/`SW3`) |
| [`switch_cap_slim.stl`](stl/switch_cap_slim.stl) | `4.80 × 2.97 × 2.10` | `0.08 - 0.10 mm` | `100%` / 无需支撑 | PETG / 树脂；`SW1` 垂直开口 U 型槽，加高 `1.82 mm` |
| [`lanyard_pin.stl`](stl/lanyard_pin.stl) | `6.56 × 2.48 × 2.68` | `0.08 - 0.10 mm` | `100%` / 无需支撑 | PETG；工字哑铃防脱挂绳锁销，建议多壁环打印增强抗拉 |
| [`light_pipe_rgb.stl`](stl/light_pipe_rgb.stl) | `2.12 × 2.12 × 1.06` | `0.08 - 0.10 mm` | `100%`（无气隙）/ 无需支撑 | **务必使用透明 PETG** 打印，卡入前壳 `LED1` 导光孔 |
| [`light_pipe_aux.stl`](stl/light_pipe_aux.stl) | `0.97 × 6.51 × 1.08` | `0.08 - 0.10 mm` | `100%`（无气隙）/ 无需支撑 | **务必使用透明 PETG** 打印，C 口旁 `LED2~5` 辅助灯导光件 |

---

## 🛠️ 组装顺序速览

1. 将 [`light_pipe_rgb.stl`](stl/light_pipe_rgb.stl) 从前壳内侧卡入 `LED1` 圆形导光孔，正面与前壳外表面齐平。
2. 将两枚 [`button_cap_func.stl`](stl/button_cap_func.stl) 与 [`switch_cap_slim.stl`](stl/switch_cap_slim.stl) 嵌入侧边开关/按键限位窗。
3. （如组装挂绳）先将挂绳穿过背壳顶边齐平孔并绕入 [`lanyard_pin.stl`](stl/lanyard_pin.stl) 中心凹腰，压入背壳卡座。
4. 屏幕排线穿过前壳对应 FPC 弯折槽接入主板（ZIF 版锁紧翻盖，直焊版提前焊好并通过测试后装入），放入电池并贴附背面 [`nfc_fpc/`](nfc_fpc/README.md) 软板后，将前壳与对应厚度的后盖四边卡扣对准压紧即可完成无螺丝合盖。

---

## 🏭 嘉立创 PCB / FPC 拼版与最低成本下单工艺指南 (JLCPCB / JLCEDA Ordering Guide)

> [!TIP]
> **为什么推荐打开 `.epro2` 下单而非直接传 Gerber ZIP？**
>
> 嘉立创「1–4 层免费打样券 / 沉金优惠券 / FPC 0 元体验券」直接上传第三方 KiCad Gerber 时会提示 **`-27（非 EDA 设计文件）`** 而无法使用。使用 **嘉立创 EDA 专业版** 导入对应工程（如 `pcb_zif` / `pcb_solder` / `pcb_combo` / `panel_combo_3up` / `nfc_fpc_universal`）即可走 EDA 通道下单；若无优惠券或直接按标准收费打样，也可直接上传对应 `Gerber_*.zip`。

### 0. 拼版方案总览（均满足 `< 100×100 mm`）

| 拼版类型 | 目录与生产包 | 尺寸与排列 | 验证与使用提示 |
| :--- | :--- | :--- | :--- |
| **2.13 二合一单设计板 (`pcb_combo`)** | [`pcb_combo/epd213_c6_combo.zip`](pcb_combo/epd213_c6_combo.zip) / [`Gerber_PCB_combo.zip`](pcb_combo/Gerber_PCB_combo.zip) | `65.00 × 30.60 mm` 单板；正面同时集成 `J3`（0.5mm ZIF）与 `J3_SLD`（0.8mm 焊接焊指），24/24 引脚 1:1 对应 | **`DRC 0/0/0`**；装 ZIF 模式时先用高温胶带贴住 `J3_SLD` 避免刷锡短路，装直焊模式时 `J3` 留空不焊 |
| **2.13 单设计 3 拼版 (`panel_combo_3up`)** | [`panel_combo_3up/epd213_panel_combo_3up.zip`](panel_combo_3up/epd213_panel_combo_3up.zip) / [`Gerber_Panel_Combo_3UP.zip`](panel_combo_3up/Gerber_Panel_Combo_3UP.zip) | **`75.00 × 95.80 mm`**；3× **完全相同** `epd213_c6_combo_v3` 横向并列无旋转，`2.0 mm` 铣槽、`3.0 mm` 工艺边、邮票孔 `NPTH Ø0.55 mm` + `4×Ø2.0 mm` 定位孔 + 双面 Mark 点（5 片 = 15 块板） | **`loops=9, bad_deg=0`、`DRC 0/0/0`**；纯单一设计合规拼版，非混拼 |
| **通用 NFC 天线 12 拼版 (`nfc_fpc_universal`)** | [`nfc_fpc_universal/Gerber_NFC_Universal_12up_Panel.zip`](nfc_fpc_universal/Gerber_NFC_Universal_12up_Panel.zip) / [`nfc_antenna_universal_12up_panel_EasyEDA_Pro_Import.zip`](nfc_fpc_universal/nfc_antenna_universal_12up_panel_EasyEDA_Pro_Import.zip) | **`98.8 × 98.8 mm`**；`3×4 = 12` 颗通用零交叉 v3 线圈（`29.6 × 19.5 mm`），`0.80 mm` 无铜 PI 断裂桥（5 片 = 60 颗），`2.13` / `3.98` 双平台通用 | **`DRC 0/0/0`**、全匝同心圆角、无 V-CUT，到货用剪刀剪断 PI 桥即分 |

### 1. 4 层 0.8 mm PCB 推荐下单工艺（最低成本 + 免费项全勾）

以下为当前成本最低且已勾选全部免费项的嘉立创实测参数（适用于 `pcb_zif`、`pcb_solder`、`pcb_combo`、`panel_combo_3up`）：

| 工艺项 | 推荐选项 | 工艺项 | 推荐选项 |
| :--- | :--- | :--- | :--- |
| **板材类型** | `FR-4` | **产品类型** | `工业/消费/其他类电子产品` |
| **板子层数** | `4` | **成品板厚** | `0.8mm` |
| **层压结构** | `JLC04081H-7628(通用/成品板厚0.77±0.10mm)` | **确认生产稿** | `不需要` |
| **阻焊颜色** | `绿色` | **字符颜色** | `白色` |
| **是否为半孔板** | `否` | **半孔边数量** | `0` |
| **金属包边** | `不需要` | **阻焊覆盖** | `过孔开窗（gerber文件按文件过孔属性生产）` |
| **焊盘喷镀** | `无铅OSP` | **线路测试** | `全部测试` |
| **是否需要SMT贴片** | `不需要` | **金手指斜边** | `不需要` |
| **外层铜厚** | `1盎司` | **内层铜厚** | `0.5盎司` |
| **是否需要收据和送货单和宣传单** | `不需要` | **需要阻抗** | `JLC04081H-7628(通用/成品板厚0.77±0.10mm)结构` |
| **阻抗管控** | `+/-20%（免费）` | **最小过孔** | `0.30 mm` 钻孔（外径 `0.50 mm`） |

> [!NOTE]
> - **`无铅OSP` 防氧化提醒**：OSP 成本最低（`pcb_solder` / `pcb_combo` 的 0.8 mm 裸焊指也可配合中低温锡膏焊接），拆封后易氧化，**建议密封防潮保存并尽快完成焊接**；若有免费沉金券可改选沉金（ENIG）。
> - **`过孔开窗（gerber文件按文件过孔属性生产）`**：板厂按 Gerber 阻焊属性生产，原设计已盖油的过孔会保持盖油。
> - **阻抗与免费结构**：`JLC04081H-7628` + `+/-20%（免费）` 与 `0.8 mm` 板厚射频走线匹配，无需额外付费升档。
> - **BOM / CPL**：单板 `pcb_zif` / `pcb_solder` 目录下含 `BOM_JLCSMT_{Pro,Lite}.csv`、`BOM_SZLCSC_{Pro,Lite}.csv` 与 `CPL_JLCSMT*.csv`（Pro 纯国产旗舰 / Lite 精简共板）。

### 2. 2 层 0.11 mm NFC 天线 FPC 推荐下单工艺（最低成本 + 免费项全勾）

以下为当前成本最低且已勾选全部免费项的嘉立创实测参数（适用于 `nfc_fpc_universal` 12 拼版与 `nfc_fpc` 单片）：

| 工艺项 | 推荐选项 | 工艺项 | 推荐选项 |
| :--- | :--- | :--- | :--- |
| **板材类型** | `FPC柔性板` | **产品类型** | `工业/消费/其他类电子产品` |
| **板子层数** | `2` | **成品板厚** | `0.11mm` |
| **确认生产稿** | `不需要` | **焊盘喷镀** | `沉金` |
| **字符颜色** | `白色` | **半孔管控** | `不需要` |
| **线路测试** | `全部测试` | **是否需要SMT贴片** | `不需要` |
| **FPC设计软件** | `嘉立创EDA专业版设计` | **外层铜厚** | `1/3盎司` |
| **补强方式** | `PI补强` | **插件孔补强避让** | `不需要避让（无插件孔）` |
| **插拔金手指** | `有` | **特殊基材** | `常规FPC` |
| **沉金厚度** | `1u"` | **成型方式** | `激光切割` |
| **3M胶型号** | `不需要` | **FR4补强厚度** | `不需要` |
| **钢片补强厚度** | `不需要` | **PI补强厚度** | `0.20mm` |
| **覆盖膜颜色** | `黄色` | **电磁屏蔽膜** | `不需要` |
| **覆盖膜厚度** | `PI:12.5um/AD:15um` | **铜箔类型** | `无胶电解铜箔` |
| **pi颜色** | `无要求` | **钢片工艺** | `无要求` |
| **电阻要求** | `无要求` | **阻抗管控** | `无要求` |

> [!NOTE]
> - **补强与插拔厚度**：`0.11 mm` 基材 + `0.20 mm` PI 补强 = **`0.31 mm`**，恰好匹配主板 `J4` / `J_NFC1`（`F0504-H-04-10G-R` 0.30 mm 标称 ZIF 座）；导入 EasyEDA Pro 后确认补强位于与金手指**异面**的底层补强层（弹“覆盖板框/去挖空”提示时选**继续导出**）。
> - **成本要点**：选 `1/3盎司` + `无胶电解铜箔` + `1u"` 沉金 + `激光切割` + `不需要 3M胶` 可将成本压到最低；`nfc_fpc_universal` 12 拼版按 5 片（60 颗）下单性价比最高，旧单颗 `nfc_fpc` 仅在有 5 片 0 元体验券时作为可选方案。

---

## 🚀 嘉立创 EDA / 打板入口

- **3 文件 KiCad 工程包（`.kicad_pcb` / `.kicad_prl` / `.kicad_pro`）**：[`pcb_combo_v3/epd213_c6_combo_v3.zip`](pcb_combo_v3/epd213_c6_combo_v3.zip)、[`panel_combo_3up/epd213_panel_combo_3up.zip`](panel_combo_3up/epd213_panel_combo_3up.zip)（均含最新 `CMB V3` 丝印与完整覆铜）。
- **EasyEDA Pro 导入包（无预生成 `.epro2`，请在专业版导入后自行保存）**：[`eda_pro/epd213_c6_combo_v3_EasyEDA_Pro_Import.zip`](eda_pro/epd213_c6_combo_v3_EasyEDA_Pro_Import.zip)、[`eda_pro/epd213_panel_combo_3up_EasyEDA_Pro_Import.zip`](eda_pro/epd213_panel_combo_3up_EasyEDA_Pro_Import.zip)（KiCad 8 清洗验证 **`DRC 0/0/0`**；原 `zif`/`solder` 已移至 `local/archive_hardware/`）。
- **直接上传生产 Gerber**：[`pcb_combo_v3/Gerber_PCB_combo_v3.zip`](pcb_combo_v3/Gerber_PCB_combo_v3.zip)、[`panel_combo_3up/Gerber_Panel_Combo_3UP.zip`](panel_combo_3up/Gerber_Panel_Combo_3UP.zip) 与 `Gerber_NFC_Universal_12up_Panel.zip` 均可直接上传嘉立创计价下单。
