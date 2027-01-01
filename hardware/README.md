# 2.13-EPD 硬件设计与 3D 打印组装指南 (`hardware/`)

本目录包含 **2.13-EPD**（ESP32-C6 2.13 寸便携墨水屏胸牌/工牌）的完整硬件工程、2026-12-16 最新 `.epro2` 与 EasyEDA Pro 导入包、生产 Gerber/SMT、无螺丝卡扣外壳 STL 与 STEP 模型，以及最新产品级 3D 渲染预览图。

> 📘 **深入阅读电路与结构巧思**：详见 **[`DESIGN.md`](DESIGN.md)**（涵盖 `D5+Q3` 旁路供电、`CW2217BAAD` 开尔文采样、`NT3H2111` 单线圈 NFC、`AW9523B` 零待机设计、排线铣槽、双前壳/双后盖 `build123d` 结构、加高侧键及已知局限）。  
> 🧩 **当前保留主线模块**：**[2.13" 主体 PCB (`pcb_213/`)](pcb_213/README.md)**（`CHT40MEMS` 焊盘已修复，DRC `0/0/0`） · **[通用 NFC 天线 FPC v3 (`nfc_fpc_universal/`)](nfc_fpc_universal/README.md)**（`98.8×98.8mm` 12 拼，共用 `3.98`） · **[2.13 翻盖扩展手柄 V5 (`pad_213/`)](pad_213/README.md)** + **[10P 灯翼小板 (`pad_213_hinge/`)](pad_213_hinge/README.md)** · **[智能传感器底座 V7 (`dock_213/`)](dock_213/README.md)** + **[24P 旋转传感器+补光小板 (`dock_213_hinge/`)](dock_213_hinge/README.md)**。历史废弃工程统一归档在 **[`old/`](old/README.md)**。

## 🖼️ 最新硬件与外壳渲染画廊

| `pcb_213` 主板正面 (`F.Cu`) | `pcb_213` 主板背面 (`B.Cu`) | `pcb_213` 等轴测 (`ISO`) | `dock_213` 底座 V7 |
| :---: | :---: | :---: | :---: |
| <img src="pcb_213/renders/combo_v3_top.png" width="210" alt="pcb_213 Top"> | <img src="pcb_213/renders/combo_v3_bottom.png" width="210" alt="pcb_213 Bottom"> | <img src="pcb_213/renders/combo_v3_iso.png" width="210" alt="pcb_213 ISO"> | <img src="dock_213/renders/dock_v4_top.png" width="210" alt="dock_213 Top"> |

| `pcb_213` 裸板正面 (`bare`) | `pcb_213` 裸板背面 (`bare`) | `pcb_213` 裸板等轴测 (`bare`) | `pad_213` 手柄 V5 |
| :---: | :---: | :---: | :---: |
| <img src="pcb_213/renders/combo_v3_bare_top.png" width="210" alt="pcb_213 Bare Top"> | <img src="pcb_213/renders/combo_v3_bare_bottom.png" width="210" alt="pcb_213 Bare Bottom"> | <img src="pcb_213/renders/combo_v3_bare_iso.png" width="210" alt="pcb_213 Bare ISO"> | <img src="pad_213/renders/pad_213_top.png" width="210" alt="pad_213 Top"> |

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
├── pcb_213/                   # 🎯 [当前主线] 2.13" 主体 PCB（SY6970 + W25Q128 16MB + J_EXT + CHT40MEMS 焊盘修复, DRC 0/0/0）
│   ├── README.md
│   ├── epd213_c6_combo_v3.kicad_{pcb,pro,prl}
│   ├── epd213_c6_combo_v3.zip # 3 文件 KiCad 工程包
│   ├── BOM_SZLCSC_Pro_v3.csv / BOM_JLCSMT_Pro_v3.csv  # 63 行 / 137 颗
│   ├── CPL_JLCSMT_Pro_v3.csv  # 136 颗贴片坐标
│   ├── Gerber_PCB_combo_v3.zip # 一键下单 Gerber 压缩包
│   ├── epd213_c6_combo_v3_ibom.html # 深色模式交互式 BOM
│   ├── drc_combo_v3.json      # KiCad DRC 验证报告 (0 errors / 0 warnings / 0 unconn)
│   └── renders/               # 正反面与等轴测 3D 渲染图（含 bare）
├── nfc_fpc_universal/         # 🎯 通用 2 层 NFC 天线 FPC v3 (29.6×19.5mm + 12 拼版, 98.8×98.8mm, 共用 3.98)
├── pad_213/                   # 🎯 2.13" 翻盖扩展手柄 V5 (74×54mm 4L 1.2mm, 12× RGB, 24° 喇叭楔背, 7件STL/STEP)
├── pad_213_hinge/             # 🎯 手柄 10P 翻盖灯翼小板 (52×10.5mm 2L 0.8mm, AFC24-S10FIA-00)
├── dock_213/                  # 🎯 桌面/铁墙磁吸智能底座 V7 (90×74mm 4L 1.2mm, 6件STL/STEP)
├── dock_213_hinge/            # 🎯 底座 V7 24P 旋转传感器+双色温补光小板 (68×20mm 2L 0.8mm, AFC24-S24FIA-00)
├── firmware_skeleton/         # 底座/手柄 USBFS CDC-ACM COBS+CRC16 协议与固件参考骨架
├── eda_pro/                   # 主线 EasyEDA Pro 导入包（pcb_213 / dock_213 / dock_213_hinge / pad_213 / pad_213_hinge / universal NFC）
├── old/                       # 历史废弃工程归档（pcb_combo / panel_combo_3up / nfc_fpc / universal_v_stand / 旧 hinge 等，见 old/README.md）
├── stl/                       # 9 个直接切片打印的水密 STL (watertight=True, V3.0，方案 3 大尺寸一体弹性支架)
│   ├── case_front_zif.stl     # ZIF 版前壳 (2.70mm 厚, 14.4mm 槽, 正面朝下 Z=0 直切, 已切通 Q_REV/FPC 间 L 形台阶, U8 亚克力槽, LED1 Ø3.4 柔光罩窗, U7 削薄透气槽 & PCB 压筋)
│   ├── case_front_solder.stl  # 直焊版前壳 (21.4mm FPC 弯折槽，已切通 Q_REV/FPC 间 L 形台阶，其余结构同 ZIF)
│   ├── case_back_standard.stl # 标准后盖 (全平电池仓, SW4 细径防歪导引套管, 左侧 P 字挂绳柱, J4 NFC排线弯折槽, BZ1 顶边槽, LED2..5 顶部敞口 U 型槽, 整机 11.65mm)
│   ├── case_back_longlife.stl # 长续航加厚后盖 (全平电池仓兼容 603040/603048, SW4 锥根导引套管, 左侧 P 字挂绳柱, J4 NFC排线弯折槽, 整机 14.65mm)
│   ├── button_cap_sw2.stl     # SW2 方案 3 大号卡罩 + 0.80mm 南伸 L 型长臂一体按键 (Y=5.00..14.95, 避开 LED2/SW1, 5.5gf, 零支撑)
│   ├── button_cap_sw3.stl     # SW3 方案 3 大号卡罩 + 0.80mm L 型长臂一体按键 (向左伸出 10.5mm, 间隙 1.55mm, 零支撑)
│   ├── switch_cap_slim.stl    # SW1 方案 3 大号卡罩 + 外侧 2 臂 0.80mm 超大 U 型滑钮 (Y=3.00..16.10, 臂间 1.00mm, 倒扣零支撑)
│   ├── diffuser_rgb_led1.stl  # 共用 LED1 (SK6805-EC15) Ø3.32mm 微弧柔光罩 (乳白/半透材料，与 3.98 共用)
│   └── acrylic_als_window.stl # 共用 U8 (LTR-303ALS-01) 3.40×3.40×0.80mm (R0.35) 亚克力透光片参考件 (与 3.98 共用)
├── 3d_models/                 # 9 个壳体零件 STEP 与 components/ 元件 STEP/WRL 库
└── renders/                   # PCB / NFC FPC / 3D 装配与空间干涉检查渲染图
```

---

## ⚡ 主板版本与硬件亮点

1. **唯一保留主线（旧板已全部归入 [`old/`](old/README.md)）**：
   - [`pcb_213/`](pcb_213/README.md)：**唯一主线**（原 `pcb_combo_v3`；`SY6970QCC` OTG + 正面 `W25Q128JVPIQ` 16MB + `R_EPDCS` + `D_VBUS` + `2.2kΩ` I²C + `J_EXT` 4P 扩展焊盘 + 加粗 `BAT_NEG` + **`CHT40MEMS` 官方图 8 焊盘修复** + **完整 `65×30.6mm` 老 ZIF 板形（去除 `J4` 凹槽）** + **`J2` 左移避让 `M1`** + **`J3_SLD` 右移** + **`SK6805-EC15` (`C2890035`)**），**DRC `0/0`**。
   - [`old/pcb_combo/`](old/pcb_combo/) 与 [`old/panel_combo_3up/`](old/panel_combo_3up/)：历史归档。
2. **独立双 32.768kHz 晶振设计**：板载主晶振 `Y1` (40MHz) 与两颗 32.768kHz 晶振 **`Y_C6`（ESP32-C6RTC 低功耗时钟）+ `Y2`（`PCF8563T` 外置精准 RTC）**。
3. **B.Cu 背面测试点阵**：主板背面左上角（远离右上角 `ANT1` 陶瓷天线净空区）预留 2×3 沉金测试焊盘 `TP1..TP6`（`GND`, `3V3`, `EN`, `BOOT`, `5V`, `BAT`）。
4. **结构与光学细节**：
   - **无亚克力裸屏沉台 + 前壳直出屏框**：`69.80 × 35.10 mm` 紧凑卡扣壳体（`65.15 × 30.75 × 0.8 mm` 4 层板）。
   - **LTR-303ALS-01 下沉斜坡视窗**：前壳在 `U8 LTR-303ALS-01` 位置采用对称 `R=0.54mm` 圆弧下沉斜坡（约 `50°` 广角视场），直接露出 `2.0 × 2.0 mm` 感光芯片，**不遮挡进光也不需导光柱**。
   - **LED1 透明 PETG 导光柱**：仅 `LED1 SK6805-EC15` 处设计圆柱台阶导光柱 [`light_pipe_rgb.stl`](stl/light_pipe_rgb.stl)，印后卡入前壳导光孔。
   - **一体式 “P” 字形倒扣挂绳柱**：位于左侧壁（`-X`）`Y=0.0` 且挂绳口下移至背壳自身垂直中心（标准版 `Z=-4.875 mm` / 长续航版 `Z=-6.375 mm`）；立柱（`1.75×2.70 mm`）顶部向 `+X` 拉力侧伸出 **45° 自支撑倒扣帽头 + `0.28 mm` 止退齿**（呈 “P” 字形），柱顶仅 **`-3.30 / -4.80 mm`**（距 PCB **`2.50 / 4.00 mm`**），挂绳绕入卡槽即勾紧（也可补胶永久固定），**无需独立 `lanyard_pin` 零件**。

---

## 🖨️ 3D 打印建议参数 (`hardware/stl/`)

> **最新 `build123d` 外壳状态 (V3.0 / 方案 3 大尺寸双墙弹性支架 + 左侧 P 字挂绳钩版)**：已通过 [`scripts/build_enclosure_213_b123d.py`](scripts/build_enclosure_213_b123d.py) 直接读取最新对称圆弧双耳版（`BZ1` / `J2` 双耳均外伸至 `X_k=-2.90`，全 8 拐角真圆弧）`epd213_c6_combo_v3.kicad_pcb` 参数化生成全部 **9 件**水密 STL 与 STEP（整机 **`72.90 × 35.10 × 11.65 / 14.65 mm`**）。经 **321 个真实 PCB 实体（含 `ATECC608B`）+ 官方 LCSC `J3/J4` + `M1` + 电池包络**校验 **0 碰撞**、**16/16 射线通过**、**`manifold3d` 合盖与三件支架间零干涉（`SW1` 居中打印位仅与实板 `-0.80` 拨柄有预期重叠）**（注：[`renders/enclosure_b123d_*.png`](renders/) 尚未按本版重渲，请以 `stl/` 与 `3d_models/` 为准）。

| STL 文件名 | 实测尺寸 (`X × Y × Z mm`) | 层高 | 填充 / 支撑 | 建议材料与摆放 |
| :--- | :---: | :---: | :---: | :--- |
| [`case_front_zif.stl`](stl/case_front_zif.stl) / [`case_front_solder.stl`](stl/case_front_solder.stl) | `72.90 × 35.10 × 3.50` | `0.12 mm` | `100%` / 无需支撑 | PETG / PLA+ / 树脂；**2930.3 / 2930.0 mm³**，正面朝下平放于 `Z=0`（已对称切通 `Y=-10..+10` 排线折弯区双侧 L 形台阶；含 `U7` 削薄槽、`U8` 亚克力槽 & `LED1` 柔光罩槽） |
| [`case_back_standard.stl`](stl/case_back_standard.stl) | `72.90 × 35.10 × 9.60` | `0.12 - 0.16 mm` | `100%` / 局部轻支撑 | PETG / PLA+；**5533.4 mm³**，全平电池仓（**`SW4` `Ø2.60/Ø1.24mm` 短导管** + **左侧 `Z=-4.875` “P” 字倒扣挂钩柱**，柱顶 `-3.30mm`）、**`J4` NFC 排线弯折槽**、**`BZ1` 顶边长条槽**、**`LED2..5` 顶部敞口 U 型槽**（整机 `11.65 mm`） |
| [`case_back_longlife.stl`](stl/case_back_longlife.stl) | `72.90 × 35.10 × 12.60` | `0.12 - 0.16 mm` | `100%` / 局部轻支撑 | PETG / PLA+；**6729.2 mm³**，全平电池仓（兼容 `603040/603048` 等电芯）+ **`J4` NFC 排线弯折槽** + **`SW4` 锥根短导管** + **左侧 `Z=-6.375` “P” 字倒扣挂钩柱**，柱顶 `-4.80mm`（整机 `14.65 mm`） |
| [`button_cap_sw2.stl`](stl/button_cap_sw2.stl) | `9.27 × 13.67 × 1.95` | `0.10 - 0.12 mm` | `100%` / 无需支撑 | PETG；**38.0 mm³**，倒扣平放 `Z=0` 零支撑；`0.80mm` 双墙南伸 L 型长臂（`Y=5.00..14.95`，避开 `LED2`/`SW1`，满行程 `5.5gf`，`bodies=1`） |
| [`button_cap_sw3.stl`](stl/button_cap_sw3.stl) | `13.38 × 6.27 × 1.95` | `0.10 - 0.12 mm` | `100%` / 无需支撑 | PETG；**35.5 mm³**，倒扣平放 `Z=0` 零支撑；`0.80mm` 双墙 L 型长臂左伸至 `X=-26.80`，间隙 `1.55mm`（`bodies=1`） |
| [`switch_cap_slim.stl`](stl/switch_cap_slim.stl) | `11.02 × 15.65 × 1.97` | `0.10 - 0.12 mm` | `100%` / 无需支撑 | PETG；**48.5 mm³**，倒扣平放 `Z=0` 零支撑；外侧 2 臂 `0.80mm` 超大 U 型臂（`X=17.90/19.70, Y=3.00..16.10`，臂间 `1.00mm`，`bodies=1`） |
| [`diffuser_rgb_led1.stl`](stl/diffuser_rgb_led1.stl) | `3.32 × 3.32 × 0.96` | `0.08 - 0.10 mm` | `100%` / 无需支撑 | **乳白/半透明 PETG 或光敏树脂**；卡入前壳 `Ø3.40mm` 柔光罩台阶窗（与 `3.98` 共用） |
| [`acrylic_als_window.stl`](stl/acrylic_als_window.stl) | `3.40 × 3.40 × 0.80` | — | 激光切割参考 | **透明 PMMA 亚克力片**（`3.40×3.40×0.80 mm, R0.35`）压入 `U8` 压筋槽（与 `3.98` 共用，亦可透明树脂打印） |

---

## 🛠️ 组装与灌胶顺序速览

1. **灌注 `LED2..5` 导光胶**（合盖/装板前进行）：后盖 4 条水平 U 型槽顶部（分模面侧）完全敞开，封住外侧出光口即可**从上往下直灌透明 UV 胶/光学环氧胶**排净气泡并固化；不再需要旧版松散 `light_pipe_aux.stl`。
2. **前壳光学件**：将乳白柔光罩 [`diffuser_rgb_led1.stl`](stl/diffuser_rgb_led1.stl) 压入 `LED1` `Ø3.40mm` 槽，将 `3.40×3.40×0.80mm` 透明亚克力片压入 `U8` 压筋槽（内缩 `0.05mm` 防刮）。
3. **PCB 预装方案 3 大号弹性支架**：先将 [`switch_cap_slim.stl`](stl/switch_cap_slim.stl) 扣在 `SW1` 上（拨柄套入内槽），再将 [`button_cap_sw2.stl`](stl/button_cap_sw2.stl) 与 [`button_cap_sw3.stl`](stl/button_cap_sw3.stl) 分别扣在 `SW2` / `SW3` 本体上（均凌空于 `lz=1.65..2.25mm` 避开周围矮件）。
4. **装板与电池**：挂绳穿过顶边开孔直接套到后盖一体挂绳柱上；屏幕排线穿入前壳 FPC 槽并将主板轻按卡入前壳防晃压筋；锂电池（`303040`/`303048`/`603040`/`603048`）平放于全平无凸起的后盖电池仓内（引线接 `J2`），`J4` NFC 排线尾端自然折入底边内壁的排线弯折凹槽，连同预装好的 `SW1..3` 一起落入后盖宽口槽位，四边 6 卡扣咔哒锁紧。

---

## 🏭 嘉立创 PCB / FPC 拼版与最低成本下单工艺指南 (JLCPCB / JLCEDA Ordering Guide)

> [!TIP]
> **为什么推荐打开 `.epro2` 下单而非直接传 Gerber ZIP？**
>
> 嘉立创「1–4 层免费打样券 / 沉金优惠券 / FPC 0 元体验券」直接上传第三方 KiCad Gerber 时会提示 **`-27（非 EDA 设计文件）`** 而无法使用。使用 **嘉立创 EDA 专业版** 导入对应工程（如 `pcb_213` / `nfc_fpc_universal` / `dock_213` / `pad_213`）即可走 EDA 通道下单；若无优惠券或直接按标准收费打样，也可直接上传对应 `Gerber_*.zip`。

### 0. 拼版方案总览（均满足 `< 100×100 mm`）

| 拼版类型 | 目录与生产包 | 尺寸与排列 | 验证与使用提示 |
| :--- | :--- | :--- | :--- |
| **2.13 主体二合一单板 (`pcb_213`)** | [`pcb_213/epd213_c6_combo_v3.zip`](pcb_213/epd213_c6_combo_v3.zip) / [`Gerber_PCB_combo_v3.zip`](pcb_213/Gerber_PCB_combo_v3.zip) | `65.00 × 30.60 mm` 单板；正面同时集成 `J3`（0.5mm ZIF）与 `J3_SLD`（0.8mm 焊接焊指），`U7 CHT40MEMS` 已修复官方 `1.4×0.8mm` 焊盘 | **`DRC 0/0/0`**；装 ZIF 模式时先用高温胶带贴住 `J3_SLD` 避免刷锡短路，装直焊模式时 `J3` 留空不焊 |
| **2.13 历史 3 拼版 (`old/panel_combo_3up`)** | [`old/panel_combo_3up/epd213_panel_combo_3up.zip`](old/panel_combo_3up/epd213_panel_combo_3up.zip) / [`Gerber_Panel_Combo_3UP.zip`](old/panel_combo_3up/Gerber_Panel_Combo_3UP.zip) | **`75.00 × 95.80 mm`**；归档备查 | **`DRC 0/0/0`**（基于修复后 `pcb_213` 生成） |
| **通用 NFC 天线 12 拼版 (`nfc_fpc_universal`)** | [`nfc_fpc_universal/Gerber_NFC_Universal_12up_Panel.zip`](nfc_fpc_universal/Gerber_NFC_Universal_12up_Panel.zip) / [`nfc_antenna_universal_12up_panel_EasyEDA_Pro_Import.zip`](nfc_fpc_universal/nfc_antenna_universal_12up_panel_EasyEDA_Pro_Import.zip) | **`98.8 × 98.8 mm`**；`3×4 = 12` 颗通用零交叉 v3 线圈（`29.6 × 19.5 mm`），`0.80 mm` 无铜 PI 断裂桥（5 片 = 60 颗），`2.13` / `3.98` 双平台通用 | **`DRC 0/0/0`**、全匝同心圆角、无 V-CUT，到货用剪刀剪断 PI 桥即分 |

### 1. 4 层 0.8 mm PCB 推荐下单工艺（最低成本 + 免费项全勾）

以下为当前成本最低且已勾选全部免费项的嘉立创实测参数（适用于 `pcb_213`）：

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

- **3 文件 KiCad 工程包（`.kicad_pcb` / `.kicad_prl` / `.kicad_pro`）**：[`pcb_213/epd213_c6_combo_v3.zip`](pcb_213/epd213_c6_combo_v3.zip)、[`dock_213/epd_dock_v4.zip`](dock_213/epd_dock_v4.zip)、[`dock_213_hinge/dock_sensor_hinge.zip`](dock_213_hinge/dock_sensor_hinge.zip)、[`pad_213/epd_pad_213.zip`](pad_213/epd_pad_213.zip)、[`pad_213_hinge/universal_hinge.zip`](pad_213_hinge/universal_hinge.zip)。
- **EasyEDA Pro 导入包**：[`eda_pro/epd213_c6_combo_v3_EasyEDA_Pro_Import.zip`](eda_pro/epd213_c6_combo_v3_EasyEDA_Pro_Import.zip)、[`eda_pro/epd_dock_v4_EasyEDA_Pro_Import.zip`](eda_pro/epd_dock_v4_EasyEDA_Pro_Import.zip)、[`eda_pro/dock_sensor_hinge_EasyEDA_Pro_Import.zip`](eda_pro/dock_sensor_hinge_EasyEDA_Pro_Import.zip)、[`eda_pro/epd_pad_213_EasyEDA_Pro_Import.zip`](eda_pro/epd_pad_213_EasyEDA_Pro_Import.zip)、[`eda_pro/universal_hinge_EasyEDA_Pro_Import.zip`](eda_pro/universal_hinge_EasyEDA_Pro_Import.zip)。
- **直接上传生产 Gerber**：[`pcb_213/Gerber_PCB_combo_v3.zip`](pcb_213/Gerber_PCB_combo_v3.zip)、[`nfc_fpc_universal/Gerber_NFC_Universal_12up_Panel.zip`](nfc_fpc_universal/Gerber_NFC_Universal_12up_Panel.zip)、[`dock_213/Gerber_dock_v4.zip`](dock_213/Gerber_dock_v4.zip)、[`dock_213_hinge/Gerber_dock_sensor_hinge.zip`](dock_213_hinge/Gerber_dock_sensor_hinge.zip)、[`pad_213/Gerber_pad_213.zip`](pad_213/Gerber_pad_213.zip)、[`pad_213_hinge/Gerber_universal_hinge_pcb.zip`](pad_213_hinge/Gerber_universal_hinge_pcb.zip)。
