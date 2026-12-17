# 2.13-EPD 硬件设计与 3D 打印组装指南 (`hardware/`)

本目录包含 **2.13-EPD**（ESP32-C6 2.13 寸便携墨水屏胸牌/工牌）的完整硬件工程、2026-12-16 最新 `.epro2` 与 EasyEDA Pro 导入包、生产 Gerber/SMT、无螺丝卡扣外壳 STL 与 STEP 模型，以及最新产品级 3D 渲染预览图。

> 📘 **深入阅读电路与结构巧思**：详见 **[`DESIGN.md`](DESIGN.md)**（涵盖 `D5+Q3` 旁路供电、`CW2217BAAD` 开尔文采样、`NT3H2111` 单线圈 NFC、`AW9523B` 零待机设计、排线铣槽、双前壳/双后盖 `build123d` 结构、加高侧键及已知局限）。  
> 🧩 **跨版本通用附件**：**[通用 NFC 天线 FPC v3 & 12 拼版 (`nfc_fpc_universal/`)](nfc_fpc_universal/README.md)**（零交叉 `0.35/0.40mm` 全同心 `R` 圆角、`98.8×98.8mm` 12 拼） · **[通用超薄磁吸配重底座 v3 (`universal_v_stand/`)](universal_v_stand/README.md)**（`64×35×9.95mm ≤1cm`、适配 `Fe5×2+Fe10` 汽车铁块、独立侧暗线隧道、`4×N52` 墙面磁吸、`4×Ø6×0.5mm` 脚垫）。

## 🖼️ 最新硬件与外壳渲染画廊 (`renders/`)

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
├── pcb_zif/                   # ZIF 翻盖座主控板工程 (0.5mm 24P ZIF, DRC 0/0/0/0)
│   ├── README.md
│   ├── epd213_c6_zif.kicad_{pcb,pro,sch,prl}
│   ├── BOM_JLCSMT_{Pro,Lite}.csv / BOM_SZLCSC_{Pro,Lite}.csv / CPL_JLCSMT*.csv
│   ├── drc_zif.json           # KiCad DRC 验证报告 (Unconn=0, Errors=0, Parity=0)
│   ├── epd213_c6_zif.epro2    # 最新直开工程 (2026-12-16，已同步丝印与 4 层覆铜)
│   ├── Gerber_PCB_zif.zip     # 一键下单 Gerber 压缩包
│   └── gerber/                # 完整 Gerber + 钻孔文件
├── pcb_solder/                # 直焊金手指主控板工程 (0.8mm 24P ENIG, DRC 0/0/0/0)
│   ├── README.md
│   ├── epd213_c6_solder.kicad_{pcb,pro,sch,prl}
│   ├── BOM_JLCSMT_{Pro,Lite}.csv / BOM_SZLCSC_{Pro,Lite}.csv / CPL_JLCSMT*.csv
│   ├── drc_solder.json        # KiCad DRC 验证报告 (Unconn=0, Errors=0, Parity=0)
│   ├── epd213_c6_solder.epro2 # 最新直开工程 (2026-12-16，已同步丝印与 4 层覆铜)
│   ├── Gerber_PCB_solder.zip  # 一键下单 Gerber 压缩包
│   └── gerber/                # 完整 Gerber + 钻孔文件
├── nfc_fpc/                   # [非必要/可选增强] 2.13 专用 2 层 NFC 天线 FPC (47×25mm, 体验券/大面积保底)
├── nfc_fpc_universal/         # 🎯 [推荐主方案] 通用 2 层 NFC 天线 FPC v3 (29.6×19.5mm + 12 拼版, 共用 3.98)
│   ├── README.md
│   ├── nfc_antenna_213.kicad_{pcb,pro,prl}
│   ├── drc_nfc_fpc.json       # KiCad DRC 验证报告 (Unconn=0, Errors=0)
│   ├── nfc_antenna_213.epro2  # 最新直开工程 (2026-12-16，已含底层 0.20mm PI 补强)
│   ├── Gerber_NFC_FPC.zip     # 一键下单 Gerber 压缩包
│   └── gerber/                # 完整 Gerber + Stiffener + 钻孔文件
├── eda_pro/                   # KiCad 8 清洗兼容 EasyEDA Pro 导入包 (ZIF/Solder/NFC FPC 均 ERC=0/DRC=0)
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

1. **双主控接口可选**：
   - [`pcb_zif/`](pcb_zif/README.md)：板载 0.5mm 间距 24-Pin 双面接触 ZIF 翻盖座（`AFC24-S24FIC-00`），适合直接插拔常见 0.5mm 排线 2.13" 墨水屏。
   - [`pcb_solder/`](pcb_solder/README.md)：顶部边缘提供 0.8mm 间距 24-Pin 沉金焊接金手指，适配 `HINK-E0213A41-FPC` 等 0.8mm 排线拆机屏，无需转接板。
   - **Pro / Lite 双配置共板（已取消 `Std`）**：最新生产工程已全面升级为 **`CW2217BAAD` (`0x64`) + `NT3H2111W0FHKH` (`0x55`) + `QMI8658A` (`0x6B`, 4+3+4+3) + `MLT-5020` + `LCM0720A3134F` + `AW9523BTQR` (`0x5B`) + `TP4057`**，ZIF / Solder / NFC FPC 全部验证 **`DRC=0 / Unconn=0 / Parity=0 / ERC=0`**，详见 [`eda_pro/`](eda_pro/)。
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

## 🏭 嘉立创 PCB / FPC 打样与省钱下单指南 (JLCPCB / JLCEDA Ordering Guide)

> [!TIP]
> **为什么推荐打开 `.epro2` 下单而非直接传 Gerber ZIP？**
>
> 嘉立创「1–4 层免费打样券 / 沉金优惠券 / FPC 0 元体验券」直接上传第三方 KiCad Gerber 时会提示 **`-27（非 EDA 设计文件）`** 而无法使用。使用 **嘉立创 EDA 专业版**（网页端或桌面客户端）直接打开本仓库对应目录下的 **`.epro2`** 文件，点击顶部【下单】按钮即可享受 EDA 专享优惠券减免。

### 1. 4 层主控板下单参数（`pcb_zif` / `pcb_solder`）

| 参数项 | 推荐选项 | 说明 / 省钱避坑 |
| :--- | :--- | :--- |
| **工程文件** | [`epd213_c6_zif.epro2`](pcb_zif/epd213_c6_zif.epro2) / [`epd213_c6_solder.epro2`](pcb_solder/epd213_c6_solder.epro2) | 已补齐 `SW1` (`Ø0.85mm×2`) 与 `J1` Type-C (`Ø0.65mm×2`) 共 4 颗 NPTH 定位孔、合并闭合 `BOARD_OUTLINE` 板框，并将 `TP1..TP6` 设为不进 BOM（`pcb_solder` 亦已排除 `J3` 焊盘出 BOM） |
| **板子层数 / 尺寸** | **4 层**（`65.0 × 30.6 mm`） | 符合 `< 100×100 mm` 免费券范围；层序 `F.Cu / In1.Cu(GND) / In2.Cu(PWR) / B.Cu` |
| **层压顺序** | **我的文件中已有层压顺序** | 或按 `TOP-GND-VCC-BOT` |
| **嘉立创层压结构** | **`JLC04081H-7628 (免费)`** | 对应 `0.8 mm` 板厚免费阻抗压合结构 |
| **成品板厚** | **`0.8 mm`** | ⚠️ 必须选 `0.8 mm` 以适配超薄卡扣外壳及 USB-C 开孔高度 |
| **最小孔径 / 外径** | **`0.3mm (免费) (外径 0.4/0.45)`** | 全板所有过孔均已规范为 `0.30 mm` 钻孔（`0.55 mm` 外径）；⚠️ **切勿误选 `0.25mm`**，否则将额外触发高难度工艺费及强制「四线低阻全部测试」收费 |
| **焊盘喷镀** | **`pcb_zif`**：`无铅 OSP (免费)` / `有铅喷锡 (免费)`<br>**`pcb_solder`**：推荐 `沉金 (ENIG)` | ZIF 版选免费 `OSP` 即可零附加费打样；直焊版有 `J3` 0.8mm 24P 裸焊指，推荐配合 `.epro2` + 沉金券下单（手工涂低温锡膏亦可兼容 OSP） |
| **SMT / 采购 BOM** | `BOM_JLCSMT_{Pro,Lite}.csv`（SMT 贴片） / `BOM_SZLCSC_{Pro,Lite}.csv`（立创配单） + `CPL_JLCSMT.csv` | Pro 纯国产旗舰 / Lite 精简共板（注：PCB 版图待下周按 [`PCB_TODO.md`](PCB_TODO.md) 同步重编） |

### 2. 2 层 NFC 天线 FPC 下单参数（`nfc_fpc/nfc_antenna_213.epro2`）

| 参数项 | 推荐选项 | 说明 / 省钱避坑 |
| :--- | :--- | :--- |
| **工程文件** | [`nfc_antenna_213.epro2`](nfc_fpc/nfc_antenna_213.epro2) | 已修复原 KiCad 导入产生的 7 层错位问题，恢复正确 2 层 `Polyimide (0.12mm)` 叠层、底面丝印镜像、`BOARD_OUTLINE` 板框及 **Bottom 面 `0.20mm` PI 补强**（`P1` 金手指在 Top 面），并将 `P1` 设为不进 BOM |
| **工艺 / 层数 / 数量** | **FPC 软板 · 2 层 · `5 片`** | ⚠️ **务必选 `5 片`**：选 `20 片` 会因超出新手/体验档叠加约 `¥105+` 喷镀费与板费；打开 `.epro2` 选 `5 片` 可叠加 **`FPC 1-2 层 5 片免费 / 0 元体验券`** |
| **基材 / 板厚 / 铜厚** | **Polyimide · `0.12 mm` · `1/3 oz`** | `.epro2` 内核叠加为 `0.018 + 0.084 + 0.018 = 0.120 mm`；`1/3 oz` 为免费标准档（`1oz` 会显著增费） |
| **覆盖膜颜色** | **黄色 (Amber)** 或黑色 PI | 仅尾部 4 根 `P1` 金手指开窗 |
| **补强（关键）** | **`0.20 mm` PI 聚酰亚胺补强** | 补强区域 `2.50 × 3.20 mm` 已位于 **`Bottom Stiffener Layer` (Layer 59)**，压合总厚约 `0.32 mm`，适配主板 `J4` 0.5mm 翻盖座；确认下单页勾选 PI 补强 `0.20mm` |
| **表面处理 / SMT** | **`ENIG 沉金`** · **无需贴片** | 仅金手指露金，占比远低于优惠券限制 |

---

## 🚀 嘉立创 EDA / 打板入口

- **EDA 专业版领券下单（最新推荐）**：三块板卡均已提供校验通过的 2026-12-16 直开 `.epro2` 工程——[`pcb_zif/epd213_c6_zif.epro2`](pcb_zif/epd213_c6_zif.epro2)、[`pcb_solder/epd213_c6_solder.epro2`](pcb_solder/epd213_c6_solder.epro2)（均含最新丝印与重建完成的 4 层铺铜）及 [`nfc_fpc/nfc_antenna_213.epro2`](nfc_fpc/nfc_antenna_213.epro2)（已含 `Bottom Stiffener Layer` `0.20mm PI` 补强），可直接打开领券下单。
- **需要二次修改版图**：可使用各目录下打包好的 KiCad 完整工程 ZIP（[`epd213_c6_zif.zip`](pcb_zif/epd213_c6_zif.zip)、[`epd213_c6_solder.zip`](pcb_solder/epd213_c6_solder.zip)、[`nfc_antenna_213.zip`](nfc_fpc/nfc_antenna_213.zip)）。
- **免打开 EDA 直接上传**：各版本目录下的 `Gerber_PCB_*.zip` 与 `Gerber_NFC_FPC.zip` 可直接上传嘉立创计价下单（注意跳过优惠券报错 `-27`，并搭配 `BOM_*.csv` + `CPL_JLCSMT.csv` 贴片）。
