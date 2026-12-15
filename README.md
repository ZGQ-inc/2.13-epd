# 2.13" 墨水屏随身伴侣 · Open 2.13" E-Badge (`ESP32-C6`)

<p align="center">
  <img src="hardware/renders/pcb_zif_iso.png" width="410" alt="2.13英寸 ESP32-C6 ZIF 主板 3D 渲染">
  <img src="hardware/renders/spatial_audit_stack.png" width="410" alt="2.13英寸 整机空间堆叠与外壳对齐审计图">
</p>

<p align="center">
  <b>ESP32-C6FH8 裸芯片集成设计 · 超薄四层沉金主板 · 2×2×2 全兼容模块化硬件 · 软件与固件 WIP</b><br>
  专为 2.13 英寸单色电子墨水屏（<code>212×104</code>，兼容 <code>HINK-E0213A07-A1</code> / <code>E213A18</code> / <code>HINK-E0213A41-FPC</code>）打造的极致轻薄随身工牌、NFC 名片与桌面标签硬件开源方案。
</p>

<p align="center">
  <a href="#-硬件物料清单-bom"><img src="https://img.shields.io/badge/MCU-ESP32--C6FH8_(BLE_5.3%20%2F%208MB)-005ac1.svg" alt="ESP32-C6"></a>
  <a href="#-2--2--2-模块化组合矩阵"><img src="https://img.shields.io/badge/E--Ink-2.13%22_212%C3%97104_SSD1675A-2e7d32.svg" alt="Screen"></a>
  <a href="#-自动化验证与生产文件状态"><img src="https://img.shields.io/badge/Hardware-Ready_(DRC_0_Errors)-success.svg" alt="Hardware Ready"></a>
  <a href="#-软件与固件-wip"><img src="https://img.shields.io/badge/Software%20%26%20Firmware-WIP-orange.svg" alt="Software WIP"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="MIT License"></a>
</p>

---

## 🌟 项目亮点 (Highlights)

1. **2 × 2 × 2 全兼容模块化硬件矩阵**:
   - 一套机械边界与核心电路同时支持 **0.5 mm 24P 双面触点 ZIF 插接屏**（`HINK-E0213A07-A1` / `E213A18`）与 **0.8 mm 24P 裸排线焊接屏**（`HINK-E0213A41-FPC`）。
   - 同板支持 **Pro（全传感 + 温湿度 + RTC + 电量计 + 动态 NFC · 纯国产性价比方案）** 与 **Lite（极简显示 + 分压低电监测）** 两套 BOM 配置（同步附带 `BOM_JLCSMT_*.csv` 贴片单与 `BOM_SZLCSC_*.csv` 立创采买配单表；已移除原 `Std` 档位）。
   - 配齐 **Standard (`10.95 mm`)** 与 **Long-Life (`13.95 mm`)** 两款卡扣后盖，兼容 `303040/303048` 至 `603040/603048` 锂电，整机依然薄于原装电子价签（`14.00 mm`）。
2. **ESP32-C6FH8 裸芯片 + 2.4 GHz 陶瓷天线极简 4 层板 (`65.0 × 30.6 × 0.8 mm`)**:
   - 采用 `QFN-32 (5×5×0.85 mm)` `ESP32-C6FH8` 裸芯片直驱（内置 8MB Flash，省去外置 Flash 占用与布线），严格按照 **嘉立创 4 层 0.8 mm 沉金券规范** 设计（`< 100×100 mm`、最小线宽/间距 `0.127 mm / 5 mil`、最小信号孔 `0.30 mm`）。
   - 主频 `40 MHz ±10ppm` 晶振串接 `24 nH` 谐波抑制电感，配合 `CLCCL` 射频匹配与左上角 `RFANT3216120A5T` 全层禁铜净空区；同时将 `Y_C6` 与 `PCF8563T` (`Y2`) 两颗 `32.768 kHz` 晶振物理隔离解耦，避免共振停振风险。
3. **屏幕背面超薄 `0.12 mm` NFC 天线 FPC（正面刷卡）**:
   - 配套独立设计双层 `47.0 × 25.0 mm`、4 匝/层 NFC 线圈 FPC，可连同 `0.10 mm` 抗金属铁氧体磁片直接贴合在墨水屏背面。
   - 尾部弯折引线精准优化至 `5.0 mm`，**4 根 `0.50 mm` 独立镀金手指**直插主板底部 `J4` 卧贴座，与 `ST25DV04KC` 及 `NFC_GPO` 中断联动实现无线触碰唤醒。
4. **物理零漏电供电架构 + 真 `JST SH 1.0mm` 电池座 + PCB 排线侧走线铣槽**:
   - 电源链路包含 `USBLC6-2SC6` ESD 保护、`TP4054`（`~300 mA`）锂电充电、`AO3401A` 电源路径切换与 `ME6211C33M5G` 500 mA LDO。
   - 电池接入采用 **JST `SM02B-SRSS-TB` (`J2`, `SH 1.0mm 2P`, LCSC `C160402`)**，位于主板正面左下角（朝向外侧 `-X_k`）；**PCB 在墨水屏 FPC 同侧（`X_k = 0`）直接内凹铣出阶梯缺口槽**（`ZIF` 退让 `3.20 mm`、`SOLDER` 排线段退让 `4.80 mm` / `J2` 段 `3.20 mm`，保留顶部完整板角定位耳），让屏幕 24P FPC 与电池引线直接在 PCB 轮廓槽内平顺折入背盖 `-0.50 mm` 走线槽，彻底免除硬边挤压。
   - 拨动开关 `SW1` 可物理硬切断电池供电实现 **0 μA** 关断；底面（朝向正面前盖 `B.Cu`）同列集成 `SK6805-EC15`（`Q2` P-MOS 高端断电）、`LTR-303ALS-01` 数字环境光传感器与 **`SHT40-AD1B-R3` 温湿度传感器**，配合前盖独立传感开窗与 FR4 基板隔离彻底远离背面 ESP32-C6 / 电源芯片发热区；`SW2` 通过 `BAT54WS` 与 `SW3` 共用深睡唤醒并支持独立/组合多手势输入。
   - **背面免拆机测试点位 (`B.Cu`)**：背面左上角天线净空区外侧排布 1 组 `2×3`（`2.54 mm` 间距，`Ø 1.00 mm` 沉金焊盘）测试点，引出 `GND`、`VCC_3V3 (3V3)`、`CHIP_PU (EN)`、`SW2_BOOT (BOOT)`、`VBUS (5V)` 与 `BAT_RAW (BAT)`，方便探针量测、夹具烧录与串口/电源排查。
5. **极致窄边框、圆角 Type-C、顶边齐平防晃挂绳与免螺丝卡扣 3D 打印外壳**:
   - 外轮廓收窄至 **`69.80 × 35.10 mm`**，取消独立亚克力罩与 M2 热熔铜螺母，通过 6 组悬臂卡扣实现前框与后盖直接咔哒咬合；前盖左侧边框竖向对齐安排 `LED1 圆形透明 PETG 导光柱孔（配卡装圆柱导光柱 light_pipe_rgb.stl） + LTR-303ALS-01 同心 R=0.54mm 曲面下沉露芯片大窗（2.56×2.56mm 完整露出 2.0×2.0mm 芯片） + SHT40 感温透气窗`。
   - Type-C 口改为**贴合金属壳体的 XZ 圆角跑道形精密开口**（前沿壳壁精准收紧至 **`1.00 mm`**），并与圆润胶囊卵石弧顶化的 **`SW1 / SW2 / SW3`** 键帽及倒角背壳窗以及**顶边齐平跑道形挂绳孔 (`3.80 × 2.10 mm`, `Z_c = -2.40 mm`)** 成排对齐，触感圆润且外部零凸出挂耳。
   - 挂绳采用**分体式「工字哑铃锁销」[`lanyard_pin.stl`](hardware/stl/lanyard_pin.stl)**：组装时先将挂绳穿过齐平挂绳孔、绕扣于销钉中心凹腰，压入背壳带预卡爪的哑铃沉槽，再合上前壳双压肋正交顶紧，`X/Y/Z` 三向锁死零晃动、抗拉不滑脱。

---

## 🧩 2 × 2 × 2 模块化组合矩阵

| 维度 | 选项 1 | 选项 2 | 说明 |
| :--- | :--- | :--- | :--- |
| **屏幕接口 PCB** | **`pcb_zif`** (0.5mm 上下双接座) | **`pcb_solder`** (0.8mm 沉金焊盘) | 4 层 0.8mm 沉金，65.0×30.6 mm，已完整生成工程/Gerber/BOM/CPL |
| **功能等级 BOM** | **`Pro` 纯国产旗舰** | **`Lite` 极简版** | 同板布局，通过 `BOM_JLCSMT_{Pro,Lite}.csv` 与 `BOM_SZLCSC_{Pro,Lite}.csv` 一键区分 |
| **前盖 (`Front`)** | **`case_front_zif.stl`** | **`case_front_solder.stl`** | `69.80 × 35.10 × 2.80 mm`，针对 ZIF 座与裸 FPC 弯折区分别建模让位 |
| **后盖 (`Back`)** | **`case_back_standard.stl`** (整机 **10.95 mm**) | **`case_back_longlife.stl`** (整机 **13.95 mm**) | 适配 `303040/303048` (`350–600 mAh`) 与 `603040/603048` (`750–1000 mAh`)，排线侧含电池走线槽 |

---

## 🖼️ 硬件 3D 渲染与空板预览

| ZIF 版带元件正面 (`Top`) | ZIF 版空板正面 (`Bare Top`) | Solder 版带元件正面 (`Top`) | Solder 版空板正面 (`Bare Top`) |
| :---: | :---: | :---: | :---: |
| <img src="hardware/renders/pcb_zif_top.png" width="210" alt="ZIF Top"> | <img src="hardware/renders/pcb_zif_bare_top.png" width="210" alt="ZIF Bare Top"> | <img src="hardware/renders/pcb_solder_top.png" width="210" alt="Solder Top"> | <img src="hardware/renders/pcb_solder_bare_top.png" width="210" alt="Solder Bare Top"> |

| ZIF 版背面 (`Bottom`) | ZIF 版空板背面 (`Bare Bottom`) | Solder 版背面 (`Bottom`) | NFC FPC 天线线圈 |
| :---: | :---: | :---: | :---: |
| <img src="hardware/renders/pcb_zif_bottom.png" width="210" alt="ZIF Bottom"> | <img src="hardware/renders/pcb_zif_bare_bottom.png" width="210" alt="ZIF Bare Bottom"> | <img src="hardware/renders/pcb_solder_bottom.png" width="210" alt="Solder Bottom"> | <img src="hardware/renders/nfc_fpc_top.png" width="210" alt="NFC FPC"> |

---

## 🗂️ 规范项目目录结构 (Repository Layout)

```text
.
├── README.md                          # 项目主说明文档 (硬件架构、装配指南与软件 WIP 状态)
├── LICENSE                            # MIT 开源授权协议
├── .gitignore                         # Git 忽略规则
│
├── hardware/                          # 全部硬件设计、3D 打印 STL、嘉立创打样与 EDA Pro 导入工程包
│   ├── README.md                      # 硬件总览、3D 打印参数推荐与无螺丝卡扣组装指南
│   ├── BOM.md                         # 详尽硬件 BOM、LCSC 编号、C6 全引脚分配与电池选型对照
│   ├── PRICE_REFERENCE.md             # 顶配 (Pro) 单套硬件成本与立创/淘宝逐行报价参考
│   ├── PCB_TODO.md                    # 下周 PCB 封装/原理图/外壳改版规格书核对清单
│   ├── pcb_zif/                       # 0.5mm 插接版 KiCad 工程、BOM/CPL、Gerber 包与 README.md
│   ├── pcb_solder/                    # 0.8mm 焊接版 KiCad 工程、BOM/CPL、Gerber 包与 README.md
│   ├── nfc_fpc/                       # 贴于屏幕背面的 0.12mm NFC 线圈 FPC KiCad 工程、Gerber 包与 README.md
│   ├── stl/                           # 🎯 独立 3D 打印 STL 目录 (2 前盖 × 2 后盖 × 4 附件，共 8 个水密 STL)
│   ├── 3d_models/                     # 可编辑参数化 .step 结构文件与自建器件 3D 模型 (components/)
│   └── renders/                       # KiCad 全器件 & 空板 3D 实物渲染图 + 外壳空间堆叠验证图
│
└── demo/                              # 临时硬件点屏验证用的历史 MicroPython 测试脚本 (非最终固件)
    ├── epd2in13.py                    # HINK-E0213A07-A1 基础驱动参考
    └── eink*.py / ufont.py            # 时钟/字库屏幕基础点亮示例
```

> 📌 规划中的固件源码 (`src/` / `firmware/`) 与前端控制端 (`cf_pages/` / `tools/`) 目前处于留空 **WIP** 状态，待软件开发完成后补充接入。

---

## 📋 硬件物料清单 (BOM)

关于全部 **Pro / Lite** 版本贴片器件的型号、封装、LCSC 物料编号（`ESP32-C6FH8/FH4`、`CW2217BAAD`、`NT3H2111W0FHKH`、`QMI8658A`、`MLT-5020`、`LCM0720A3134F`、`AW9523BTQR`、`TP4057`、`CHT40MEMS`、`TSC4A`、`SLDA31` 等）、**ESP32-C6FH8/FH4 QFN-32 全 22 路 GPIO 无冲突分配表**及电池尺寸选型对照，请直接参阅单一事实来源文档与进度清单：

> [!IMPORTANT]
> **进度提示**：`BOM_JLCSMT_{Pro,Lite}.csv` 与 `BOM_SZLCSC_{Pro,Lite}.csv` 已按纯国产降本方案更新并推送；对应的 KiCad 原理图/PCB 新封装与外壳开窗同步改版清单见 [`hardware/PCB_TODO.md`](hardware/PCB_TODO.md)（计划下周重编 PCB/Gerber/STL）。

👉 **[硬件物料清单与 ESP32-C6 引脚分配总表 (`hardware/BOM.md`)](hardware/BOM.md)** · **[顶配 (`Pro`) 单套价格参考 (`hardware/PRICE_REFERENCE.md`)](hardware/PRICE_REFERENCE.md)**

---

## 🖨️ 3D 打印外壳、焊接与组装指南 (Hardware & Enclosure Guide)

### 1. 3D 打印参数推荐 ([`hardware/stl/`](hardware/stl/) · 可编辑 STEP 位于 [`hardware/3d_models/`](hardware/3d_models/))

<p align="center">
  <img src="hardware/renders/enclosure_3d_preview.png" width="560" alt="2.13英寸 全套 3D 打印外壳组件预览">
</p>

| 打印部件 | 外观实测包络 (mm) | 推荐层高 | 填充率 | 支撑设置 | 打印朝向与配合提示 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`case_front_zif.stl`** / **`solder`** | `69.80 × 35.10 × 2.80` | 0.12 mm | 100% | 无需支撑 | 正面屏幕框朝下贴紧热床（配纹理 PEI 板可获磨砂面板质感；含对称 `R=0.54mm` 曲面下沉露芯片 `LTR-303ALS-01` 窗与 `LED1` 圆形导光柱沉孔） |
| [`case_back_standard.stl`](hardware/stl/case_back_standard.stl) | `69.80 × 35.10 × 9.60` | 0.12 - 0.16 mm | 100% | 局部轻支撑 | 仅顶部 `Type-C` 圆角窗与侧键窗需局部树状支撑；内底含 `0.40 mm` 天线禁区棱与右侧排线面 `0.50 mm` 电池走线槽；外底居中集成 **`27.0 × 27.0 × 0.45 mm`（R2.0 mm / 0.25 mm 倒角）NFC 贴纸下沉槽**（兼配 Ø25 mm 圆贴与 25×25 mm 方贴） |
| [`case_back_longlife.stl`](hardware/stl/case_back_longlife.stl) | `69.80 × 35.10 × 12.60` | 0.12 - 0.16 mm | 100% | 局部轻支撑 | 同上，对应加厚电池仓（适配 `603040 / 603048` 锂电），外底同样包含 `27.0 × 27.0 × 0.45 mm` NFC 贴纸下沉槽 |
| **`switch_cap_slim.stl`** | `6.30 × 3.30 × 1.24` | 0.08 - 0.10 mm | 100% | 无需支撑 | `SW1` 圆顶胶囊拨动键帽（探出 `+0.90 mm` 带曲面过渡，滑动顺手）；若 FDM 存在 XY 溢料可微调 `-0.03~-0.05 mm` 水平扩展 |
| **`button_cap_func.stl`** *(×2)* | `4.50 × 3.05 × 1.24` | 0.08 - 0.10 mm | 100% | 无需支撑 | `SW2 / SW3` 圆润卵石弧顶侧按键帽（打印 2 枚，探出 `+0.75 mm` 曲面按键面）；建议高韧性树脂或细喷嘴 PETG/PLA+ |
| **`lanyard_pin.stl`** | `6.56 × 2.48 × 2.68` | 0.08 - 0.10 mm | 100% | 无需支撑 | 工字哑铃防脱挂绳锁销；先将挂绳穿过顶边齐平孔并绕入中心凹腰，压入背壳卡座再合盖锁死零晃动 |
| **`light_pipe_rgb.stl`** | `2.16 × 2.16 × 1.12` | 0.08 - 0.10 mm | 100% (透明) | 无需支撑 | **透明 PETG（`Ø 2.16 mm` 底座朝下）** 打印；从前壳内侧卡入 `Ø 1.72 mm` 圆孔并与正面齐平，4 条微压紧筋防脱、底圈自锁止推且距 `SK6805` 留 `0.16 mm` 气隙 |

### 2. 打样下单与焊接工艺建议 (PCB + FPC + SMT)

1. **推荐首选嘉立创 EDA 专业版直开工程 (`.epro2`) 或 KiCad 原生工程与嘉立创 SMT 贴片加工**：
   - **嘉立创 EDA 专业版一键领券下单（已审计修复）**：各板卡目录已预置经过完整校验的 `.epro2` 工程（[`epd213_c6_zif.epro2`](hardware/pcb_zif/epd213_c6_zif.epro2)、[`epd213_c6_solder.epro2`](hardware/pcb_solder/epd213_c6_solder.epro2)、[`nfc_antenna_213.epro2`](hardware/nfc_fpc/nfc_antenna_213.epro2)），在嘉立创 EDA 专业版中「打开本地工程」即可正常使用 EDA 免费打样/沉金/FPC 体验券；详细参数选择、过孔/表面处理避坑说明请参阅 **[`hardware/README.md` 嘉立创下单指南](hardware/README.md)**。
   - **导入嘉立创 EDA / KiCad 查看二次编辑**：可使用各板卡目录的 KiCad 工程归档（[`epd213_c6_zif.zip`](hardware/pcb_zif/epd213_c6_zif.zip)、[`epd213_c6_solder.zip`](hardware/pcb_solder/epd213_c6_solder.zip)、[`nfc_antenna_213.zip`](hardware/nfc_fpc/nfc_antenna_213.zip)）。
   - **免打开 EDA 直接上传 Gerber 下单**（注意 Gerber 无法使用仅限 EDA 文件的优惠券）：直接上传对应目录 `Gerber_PCB_*.zip`、`BOM_JLCSMT_*.csv` 与 `CPL_JLCSMT.csv`，最小过孔选 **`0.3mm(免费)`**、板厚 **`0.8 mm`**（详见 [`hardware/README.md`](hardware/README.md)）。
2. **2.13" 裸排线焊接款 (`pcb_solder` + `HINK-E0213A41-FPC`) 工艺警告**：
   - `0.8 mm 24-Pin` 排线必须采用**低温/中温锡膏回流焊（恒温加热台 `200~230°C` 或热风枪小风速均匀扫吹）**；严禁用普通大功率电烙铁长时间硬拖焊，避免聚酰亚胺 FPC 起泡脱铜。
   - 若直接选用 `pcb_zif` 版本配 `AFC24-S24FIA-00` 连接器（`C262683`, MOQ=5 编带），插入屏幕排线锁紧即可免焊。
3. **屏幕背面 NFC 组装与电池安全检查清单**：
   - 在 `2.13"` 墨水屏金属/塑料背板上居中贴好 `0.10 mm` 铁氧体抗金属吸波片，再贴上 [`Gerber_NFC_FPC.zip`](hardware/nfc_fpc/Gerber_NFC_FPC.zip)（0.12 mm 聚酰亚胺柔性线路板打样，无补强区弯曲半径留足 `1.8 mm`），尾端 4P 金手指插入主板 `J4` 即可。
   - **锂电池与极性核对**：务必确认自带保护板的 `3.7V` 锂电池所配 **JST SH 1.0mm 2P 公头**线序与主板丝印一致（**`Pin 1 = B+ (BAT_RAW 红线)`**，**`Pin 2 = B- (GND 黑线)`**），且电池铝塑壳与主板芯片/天线区域之间建议隔垫一条耐高温 Kapton 绝缘胶带。
   - 拨至 `ON` 上电前，请用万用表蜂鸣档抽测 `3V3-GND`、`VBUS-GND`、`B+/B-` 确认无短路。

---

## ✅ 自动化验证与生产文件状态

- **`pcb_zif` / `pcb_solder` / `nfc_fpc`**：已全部升级至 `CW2217BAAD` / `NT3H2111W0FHKH` / `QMI8658A (4+3+4+3)` / `MLT-5020` / `AW9523BTQR` / `TP4057` 并通过 KiCad 10 + FreeRouting 全绿验证（`Unconn=0, Errors=0, Parity=0, Warnings=0`）；主板领券下单可直接使用 2026-12-16 新版 `.epro2`（已含最新背面丝印与重建完成的 4 层铺铜）；`nfc_antenna_213.epro2` 仍待更新为底层 `0.20mm PI` 补强。
- **`nfc_fpc`**：KiCad 10 DRC 全绿零违规（**`Unconnected: 0 | Errors: 0 | Violations: 0`**），已生成 [`Gerber_NFC_FPC.zip`](hardware/nfc_fpc/Gerber_NFC_FPC.zip)。
- **`hardware/stl` & `3d_models`**：8 个 `.stl` / `.step` 实体（含 `lanyard_pin`、`light_pipe_rgb` 及双款带 `27×27×0.45 mm` 后盖 NFC 贴纸下沉槽的背壳）全部通过 `trimesh` 水密检验（`watertight=True`）及空间对齐审计。
- **工程与 EDA 直开工程包**：各板卡均提供可直接打开领券下单的嘉立创 EDA 专业版工程（[`epd213_c6_zif.epro2`](hardware/pcb_zif/epd213_c6_zif.epro2)、[`epd213_c6_solder.epro2`](hardware/pcb_solder/epd213_c6_solder.epro2)、[`nfc_antenna_213.epro2`](hardware/nfc_fpc/nfc_antenna_213.epro2)），以及包含源码与生产包在内的 KiCad 工程 ZIP（[`epd213_c6_zif.zip`](hardware/pcb_zif/epd213_c6_zif.zip)、[`epd213_c6_solder.zip`](hardware/pcb_solder/epd213_c6_solder.zip)、[`nfc_antenna_213.zip`](hardware/nfc_fpc/nfc_antenna_213.zip)）。

---

## 🚧 软件与固件 (WIP)

> [!NOTE]
> 本项目当前已完成并交付全套**硬件工程（ZIF / Solder 主板、NFC 天线 FPC、BOM/CPL 及水密 3D 打印外壳）**；**嵌入式固件与上位机控制软件部分目前尚未开发完成，以下模块均保留为 WIP 占位状态，将在后续硬件打样回板调试阶段逐步开放。**

### 1. ESP32-C6 嵌入式主固件 (`WIP / 待开发`)
- 🚧 **状态**：`Work In Progress`（计划采用 Rust ESP-IDF 或 ESP-IDF C/C++ 实现，待板载验证后提交至 `src/` 与 `firmware/`）。
- **硬件接口预留特性**：
  - `SSD1675A / IL3897` `212×104` 黑白（含快刷/局刷波形）硬件 SPI 驱动；
  - BLE 5.3 GATT 无线传图、动态 PIN 配对与 `ST25DV04KC` NFC 一碰唤醒（`NFC_GPO`）；
  - `QMI8658C` 姿态唤醒、`LTR-303ALS-01` 自动环境光、`SHT40` 温湿度采样、`SK6805` 指示灯控制、`PCF8563T` 低功耗走时与 `MAX17048` / 分压电量计；
  - `SW2 / SW3` 深睡单键与双键组合唤醒交互。
- **编译与烧录指引**：`WIP` — 待固件代码落地后补充分区表、`sdkconfig` 与一键烧录命令。

### 2. BLE / WebBLE 控制端与开放 API (`WIP / 待开发`)
- 🚧 **状态**：`Work In Progress`（拟对齐 [3.98" BWRY 大屏仓库](https://github.com/ZGQ-inc/3.98-epd) 的离线 PWA 控制台与 HTTP/BLE 推送协议，适配 `212×104` 单色工牌、桌面便签、时钟卡片与抖动画板）。
- **部署与配对说明**：`WIP — 待前端工坊与协议确定后补充。`

### 3. `demo/` 临时验证脚本说明
- 仓库 [demo/](demo/) 目录当前保留着早先在 MicroPython 下针对盒马 2.13" `HINK-E0213A07-A1` 的基础点屏驱动与字库测试代码，**仅作屏幕引脚时序验证参考，不代表本仓库最终 ESP32-C6 量产固件**。

---

## 📄 开源许可证 (License)

本项目采用 [MIT 许可证](LICENSE) 开源，欢迎自由打样、修改、二次开发与非商业/商业衍生分享！

> 💡 **关于版权与署名说明**：<br>
> 版权声明中的 `ZGQ Inc.` 仅为作者个人昵称（Author Handle）。本项目硬件工程文件、结构模型及后续软件代码均遵循宽松的 **MIT 许可证** 开放授权，任何人均可在保留版权与许可声明的前提下自由使用与衍生开发。
