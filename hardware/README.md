# 2.13-EPD 硬件设计与 3D 打印组装指南 (`hardware/`)

本目录包含 **2.13-EPD**（ESP32-C6 四色/三色 2.13 寸便携墨水屏胸牌/工牌）的完整硬件工程、嘉立创 EDA 专业版导入包、生产 Gerber/SMT、无螺丝卡扣外壳 STL 与 STEP 模型，以及 PCB/FPC 3D 渲染预览图。

---

## 📂 目录结构说明

```text
hardware/
├── README.md                  # 本指南（硬件版本、打印参数、卡扣外壳组装与结构说明）
├── BOM.md                     # 核心物料选型与立创元器件清单
├── pcb_zif/                   # ZIF 翻盖座主控板工程 (0.5mm 24P ZIF，适配 HINK-E0213A07-A1 等)
│   ├── README.md
│   ├── epd213_c6_zif.kicad_{pcb,pro,sch,prl}
│   ├── BOM_JLCSMT_Pro.csv / BOM_JLCSMT_Lite.csv / CPL_JLCSMT.csv
│   ├── drc_zif.json           # KiCad DRC 验证报告 (Unconn=0, Errors=0)
│   ├── Gerber_PCB_zif.zip     # 一键下单 Gerber 压缩包
│   └── gerber/                # 完整 Gerber + 钻孔文件
├── pcb_solder/                # 直焊金手指主控板工程 (0.8mm 24P ENIG，适配 HINK-E0213A41-FPC 等)
│   ├── README.md
│   ├── epd213_c6_solder.kicad_{pcb,pro,sch,prl}
│   ├── BOM_JLCSMT_Pro.csv / BOM_JLCSMT_Lite.csv / CPL_JLCSMT.csv
│   ├── drc_solder.json        # KiCad DRC 验证报告 (Unconn=0, Errors=0)
│   ├── Gerber_PCB_solder.zip  # 一键下单 Gerber 压缩包
│   └── gerber/                # 完整 Gerber + 钻孔文件
├── nfc_fpc/                   # 独立 2 层 NFC 柔性天线 FPC (47.0 × 30.0 × 0.12 mm)
│   ├── README.md
│   ├── nfc_antenna_213.kicad_{pcb,pro,prl}
│   ├── drc_nfc_fpc.json       # KiCad DRC 验证报告 (Unconn=0, Errors=0)
│   ├── Gerber_NFC_FPC.zip     # 一键下单 Gerber 压缩包
│   └── gerber/                # 完整 Gerber + Stiffener + 钻孔文件
├── stl/                       # 8 个直接切片打印的水密 STL (watertight=True)
│   ├── case_front_zif.stl     # ZIF 版前壳 (14.4mm FPC 弯折槽，对称圆弧下沉 OPT3001 光窗)
│   ├── case_front_solder.stl  # 直焊版前壳 (21.4mm FPC 弯折槽，其余结构同 ZIF)
│   ├── case_back_standard.stl # 标准超薄后盖 (适配 303040 400mAh 电池，整机 10.85mm)
│   ├── case_back_longlife.stl # 长续航加厚后盖 (适配 603040 800mAh 电池，整机 13.85mm)
│   ├── button_cap_func.stl    # SW2 / SW3 圆润弧顶微动键帽 (需打印 ×2)
│   ├── switch_cap_slim.stl    # SW1 电源拨动开关滑帽 (圆润弧顶)
│   ├── lanyard_pin.stl        # 沙漏型防滑挂绳限位销 (侧面齐平卡槽安装，防晃动)
│   └── light_pipe_rgb.stl     # LED1 (SK6805 RGB) 圆形卡入式导光柱 (须透明 PETG 打印)
├── 3d_models/                 # 8 个壳体零件 STEP 与 components/ 元件 STEP/WRL 库
└── renders/                   # PCB / NFC FPC / 3D 装配与空间干涉检查渲染图
```

---

## ⚡ 主板版本与硬件亮点

1. **双主控接口可选**：
   - [`pcb_zif/`](pcb_zif/README.md)：板载 0.5mm 间距 24-Pin 双面接触 ZIF 翻盖座（`AFC24-S24FIC-00`），适合直接插拔常见 0.5mm 排线 2.13" 墨水屏。
   - [`pcb_solder/`](pcb_solder/README.md)：顶部边缘提供 0.8mm 间距 24-Pin 沉金焊接金手指，适配 `HINK-E0213A41-FPC` 等 0.8mm 排线拆机屏，无需转接板。
   - **Pro / Lite 双 BOM 共板**：两个版本均支持完整 43 位号 **Pro**（`ST25DV04KC` NFC + `MAX17048` 电量计 + `QMI8658C` + `SHT40` + `OPT3001` + `PCF8563`）与精简 **Lite** 贴片方案；全部三块板已通过 `kicad-cli pcb drc --refill-zones` 验证 **`Unconn=0, Errors=0`**。
2. **独立双 32.768kHz 晶振设计**：板载主晶振 `Y1` (40MHz) 与两颗 32.768kHz 晶振 **`Y_C6`（ESP32-C6RTC 低功耗时钟）+ `Y2`（`PCF8563T` 外置精准 RTC）**。
3. **B.Cu 背面测试点阵**：主板背面左上角（远离右上角 `ANT1` 陶瓷天线净空区）预留 2×3 沉金测试焊盘 `TP1..TP6`（`GND`, `3V3`, `EN`, `BOOT`, `5V`, `BAT`）。
4. **结构与光学细节**：
   - **无亚克力裸屏沉台 + 前壳直出屏框**：`69.80 × 35.10 mm` 紧凑卡扣壳体（`65.15 × 30.75 × 0.8 mm` 4 层板）。
   - **OPT3001 下沉斜坡视窗**：前壳在 `U8 OPT3001` 位置采用对称 `R=0.54mm` 圆弧下沉斜坡（约 `50°` 广角视场），直接露出 `2.0 × 2.0 mm` 感光芯片，**不遮挡进光也不需导光柱**。
   - **LED1 透明 PETG 导光柱**：仅 `LED1 SK6805` 处设计圆柱台阶导光柱 [`light_pipe_rgb.stl`](stl/light_pipe_rgb.stl)，印后卡入前壳导光孔。
   - **工字哑铃防滑挂绳销**：挂绳穿过背壳顶边齐平开孔并绕入 [`lanyard_pin.stl`](stl/lanyard_pin.stl) 中心凹腰，压入背壳卡座合盖后锁死零晃动。

---

## 🖨️ 3D 打印建议参数 (`hardware/stl/`)

| STL 文件名 | 尺寸 (`X × Y × Z mm`) | 层高 | 填充 / 支撑 | 建议材料与摆放 |
| :--- | :---: | :---: | :---: | :--- |
| [`case_front_zif.stl`](stl/case_front_zif.stl) / [`case_front_solder.stl`](stl/case_front_solder.stl) | `69.80 × 35.10 × 3.00` (外观包络厚 `2.80`) | `0.12 mm` | `100%` / 无需支撑 | PETG / PLA+ / 树脂；正面屏幕框朝下贴紧纹理 PEI 板 |
| [`case_back_standard.stl`](stl/case_back_standard.stl) | `69.80 × 35.10 × 9.60` | `0.12 - 0.16 mm` | `100%` / 局部轻支撑 | PETG / PLA+；仅 `Type-C` 圆角窗与侧键窗需局部树状支撑（适配 303040 400mAh，外底居中带 `27×27×0.45mm` NFC 贴纸下沉槽） |
| [`case_back_longlife.stl`](stl/case_back_longlife.stl) | `69.80 × 35.10 × 12.60` | `0.12 - 0.16 mm` | `100%` / 局部轻支撑 | PETG / PLA+；同上，对应加厚电池仓（适配 603040 800mAh），外底带 `27×27×0.45mm` NFC 贴纸下沉槽 |
| [`button_cap_func.stl`](stl/button_cap_func.stl) (**×2**) | `4.50 × 3.05 × 1.24` | `0.08 - 0.10 mm` | `100%` / 无需支撑 | 高韧性树脂或细喷嘴 PETG；圆润卵石弧顶侧键帽，打印 2 枚 (`SW2`/`SW3`) |
| [`switch_cap_slim.stl`](stl/switch_cap_slim.stl) | `6.30 × 3.30 × 1.24` | `0.08 - 0.10 mm` | `100%` / 无需支撑 | PETG / 树脂；`SW1` 圆顶胶囊电源拨动键帽 |
| [`lanyard_pin.stl`](stl/lanyard_pin.stl) | `6.56 × 2.48 × 2.68` | `0.08 - 0.10 mm` | `100%` / 无需支撑 | PETG；工字哑铃防脱挂绳锁销，建议多壁环打印增强抗拉 |
| [`light_pipe_rgb.stl`](stl/light_pipe_rgb.stl) | `2.16 × 2.16 × 1.12` | `0.08 - 0.10 mm` | `100%`（无气隙）/ 无需支撑 | **务必使用透明 PETG** 打印，Ø2.16mm 底座朝下从前壳内侧卡入 `Ø 1.72 mm` 圆孔 |

---

## 🛠️ 组装顺序速览

1. 将 [`light_pipe_rgb.stl`](stl/light_pipe_rgb.stl) 从前壳内侧卡入 `LED1` 圆形导光孔，正面与前壳外表面齐平。
2. 将两枚 [`button_cap_func.stl`](stl/button_cap_func.stl) 与 [`switch_cap_slim.stl`](stl/switch_cap_slim.stl) 嵌入侧边开关/按键限位窗。
3. （如组装挂绳）先将挂绳穿过背壳顶边齐平孔并绕入 [`lanyard_pin.stl`](stl/lanyard_pin.stl) 中心凹腰，压入背壳卡座。
4. 屏幕排线穿过前壳对应 FPC 弯折槽接入主板（ZIF 版锁紧翻盖，直焊版提前焊好并通过测试后装入），放入电池并贴附背面 [`nfc_fpc/`](nfc_fpc/README.md) 软板后，将前壳与对应厚度的后盖四边卡扣对准压紧即可完成无螺丝合盖。

---

## 🚀 嘉立创 EDA / 打板入口

- 需要二次修改版图：请直接使用各目录下打包好的 KiCad 完整工程 ZIP（[`epd213_c6_zif.zip`](pcb_zif/epd213_c6_zif.zip)、[`epd213_c6_solder.zip`](pcb_solder/epd213_c6_solder.zip)、[`nfc_antenna_213.zip`](nfc_fpc/nfc_antenna_213.zip)），可在 KiCad 或嘉立创 EDA 专业版中直接导入。
- 无需修改直接打样：各版本目录下的 `Gerber_PCB_*.zip` 与 `Gerber_NFC_FPC.zip` 可直接上传嘉立创下单，并搭配同目录 `BOM_*.csv` + `CPL_JLCSMT.csv` 一站 SMT 贴片。
