# `pcb_213`（原 `pcb_combo_v3`）— 2.13" 主体 PCB（`SY6970QCC` + `W25Q128JVPIQ` + 模块化 `J_EXT`）

基于 [`../old/pcb_combo/`](../old/pcb_combo/) 迭代优化的当前唯一主线主板（旧 `pcb_combo/`、`panel_combo_3up/` 已移至 [`../old/`](../old/README.md)；早期 `pcb_zif/` 与 `pcb_solder/` 位于 `2.13epd/local/archive_hardware/`）：

- **`U7 (CHT40MEMS, C54305346)` 封装与走线修复（2026-12-30 / 12-31 修订）**：对照官方 PDF 图 1/图 7（底部暴露焊盘 `D2=1.00×E2=0.40 mm`、`K=0.25 REF`）与图 8（旋转 90° 后 4 颗信号焊盘 `X=±0.70, Y=±0.40 mm`、`0.50×0.30 mm`），**补回居中 Pin 5 (`GND`) 暴露焊盘 `0.40×1.00 mm`**（距 4 颗信号焊盘均保持 `K=0.25 mm` 净距；`B.Paste` 缩窗 `-0.08 mm/边` 即 `0.24×0.84 mm` ≈ 50% 钢网率防锡膏过多浮高），并由下方 `B.Cu` 短线引出至 `GND` 走线（无盘内过孔防吸锡）；芯片下方保持无其他走线穿过。
- **结构与器件修订（2026-12-31）**：
  - **恢复 `solder` 凹槽板形 + 突出底耳 (`J2` 外移) & 满板覆铜重建**：`Edge.Cuts` 改为 **`solder` 左沿凹槽 + 突出底耳轮廓**（顶耳 `BZ1` `X_k=0.00..2.40, Y_k=0.00..5.80`；中部 FPC 凹槽 `X_k=3.20, Y_k=6.60..23.00`；底部突出耳 `X_k=-2.90..+1.80, Y_k=24.40..30.60`，底部 `J4` 凹槽保持取消），同步**重建全部 4 层覆铜区多边形（`F.Cu`/`B.Cu`/`GND_Plane`/`PWR_Plane`，仅避让 `ANT1` 禁布区）**并保留 `0.35 mm` 倒角安全边距。
  - **删除遗留 DNP 元件**：从 PCB 与 iBOM 屏蔽列表中彻底删除已废弃的 **`R_ADC1`、`R_ADC2`、`C19`** 及死线残桩（保留 `U13` `ATECC608B` 与 `C_SEC`）。
  - **防碰撞布局、全工况电池防反接与丝印修正**：`J2`（`SH 1.0mm`）沿突出底耳外移至 **`(0.50, 27.60) rot=90°`**（插口前至 `Q_RGB_INV` 净空 **`4.06 mm`**）；新增 **0 新增料号全工况电池防反接保护**：`Q_REV`（`AO3401A`, `B.Cu (-0.68, 26.10)`）+ `Q_REV_EN`（`AO3400A`, `B.Cu (0.12, 28.88)`）+ `R_REV`/`R_REV_PD`（`100k 0402`, `F.Cu (-1.25, 25.55/29.60)`），`J2.1 (BAT_CONN_P) → Q_REV (D→S) → BAT_FUSED → F_BAT → BAT_RAW`，连插着 USB 热插反接电池也能 100% 阻断（`R_REV`/`R_REV_PD` 可同封装改用 `1MΩ` 降静默电流至 `~7µA`）；官方 KiCad DRC 实测 **`0 errors / 9 warnings / 0 unconnected`**。
  - **`LED1 (SK6805-EC15, C2890035)` 切换 `5V PMID` 供电与 3.3V→5V 电平转换**：
    - 电源改接 `PMID`（`U3.23`：USB/OTG 态 `5.0 V`，电池态 `3.7–4.2 V`，全工况满足 `3.5–5.5 V`）；
    - 新增 **`Q_RGB_INV`（`AO3400A`, `C347475`, `F.Cu (9.10, 27.65)`）** + **`R_RGB_PU`（`100k`, `C25741`, `F.Cu (61.42, 25.73)`）**，将 `R10 (100k)` 改为下拉至 `GND`、`Q2.1` 改接 `RGB_GATE`、`Q2.2` 改接 `PMID`，彻底隔离 `AW9523B P1_5`（`3.3 V` 上限）并确保复位默认关断；
    - ⚠️ **固件极性反转**：因新增 `Q_RGB_INV`，新版板 **`P1_5 = 1` 导通点亮 `LED1`**、**`P1_5 = 0`/高阻关断**（现版手焊老板仍为低有效）；
    - 新增 **`U_RGB_LS`（`SN74LV1T34DCKR`, `C78541`, `SOT-353_SC-70-5`, `F.Cu (38.75, 29.15)`）**，`VCC` 接受控 `RGB_VDD`（支持 `I_off` 掉电隔离防倒灌），将 `U1.27 (RGB_DIN_3V3)` 升至 `RGB_DIN`（`5.0 V` USB 态稳过 `0.7×VDD=3.5 V` 门限）。
  - **DRC**：经 FreeRouting + 4 层 A* 收尾与重灌覆铜达成 **`errors=0, unconnected=0`**（见 [`drc_combo_v3.json`](drc_combo_v3.json)）。

- **充电与反向供电**：以 `SY6970QCC`（`U3`, `QFN-24 4×4mm`, I²C `0x6A`, `C5357542`）+ `L_CHG`（`1.0 µH 2520`, `C98348`）替代 `TP4057 + D5 + Q3 + R6`，支持 `5V OTG` 反向供电与 NVDC 电源路径管理，保留 `CW2217BAAD` 与充电/满电双指示灯（新增 `Q_STAT_INV`）。
- **外置 Flash**：`W25Q128JVPIQ`（`U12`, `WSON-8 6×5mm`, `3.3V / 16MB`, `C190862`）+ `C_FL` + `R_FL_CS` 全部置于**正面 `F.Cu` 天线左侧**（`U12` `rot=180°`，SPI 脚远离 `ANT1`；背面屏幕下方保持完全平整）。
- **本轮深审优化**：
  - `R2, R3`（I²C 上拉）由 `4.7 kΩ` 升级至 **`2.2 kΩ`（`0402WGF2201TCE`, `C25879`）**，适配板载多从机 + 外置模块化总线电容负载。
  - 新增 `R_EPDCS`（`10 kΩ 0402`, `C25744`, `F.Cu (22.50, 15.50)`）将 `EPD_CS` 上拉至 `VCC_3V3`，避免启动阶段 `AW9523B` 配置 `P1_2` 前片选悬空误触发。
  - 新增 `D_VBUS`（`PESD5V0S1BL,315`, `DFN1006`, `C84374`, `F.Cu (39.50, 7.75)`）于 `J1.A4/A1` 旁提供 `5V VBUS` 双向 ESD 防护。
  - 新增背面 `B.Cu` 齐平 4P `1.27 mm` 裸焊盘扩展口 **`J_EXT`**（`(25.50, 1.90)`，`1=EXT_5V, 2=GND, 3=I2C_SDA, 4=I2C_SCL`，丝印 `EXT:5V G SDA SCL`，无锡膏、不进 BOM/CPL、不改外壳）；`J1` `CC1/CC2` 保持标准 `5.1 kΩ Rd`、`SBU` 悬空。
  - **PPTC / OTG 防护与硬件加密**：
    - `F_BAT`（`SL0805200`, `2.0A/4.0A 6V 0805`, `C70158`, `F.Cu (6.80, 24.40)`）：串于 `J2.1 (BAT_FUSED)` 与 `BAT_RAW` 之间（`4–45 mΩ`），防板端短路同时不误触发 `SY6970` `5V OTG` 大电流。
    - `F_EXT`（`0603L050/6AR`, `0.5A 6V 0603`, `C7472536`, `F.Cu (21.90, 5.20)`）：串于 `VBUS` 与 `J_EXT.1 (EXT_5V)` 之间，外接 OTG 模块短路仅断开扩展口而不拖死整机。
    - `D_EXT_SDA` / `D_EXT_SCL`（`PESD5V0S1BL,315`, `DFN1006`, 复用 `C84374`，`F.Cu (21.15, 18.45)` / `(22.65, 18.30)`）：暴露在 `J_EXT` 的 I²C 线双向 ESD 防护。
    - `U13`（**`ATECC608B-MAHDA-S`**, `UDFN-8 3.0×2.0mm P0.5mm`, I²C `0x60`, `C1518773`, `F.Cu (45.55, 15.30)`, `EP=1.40×1.60mm=GND`；已按 Microchip `DS40002239A` / 立创 `C1518773` 修正为短边 4 脚封装，左移 `0.45 mm` 同步 `R_VEN1` 至 `(43.15, 15.80)` 以留足右侧走线通道）+ 去耦 `C_SEC`（`0.1 µF 0402`, `C1525`, `(22.65, 24.20)`，位于 `M1` 外 `+0.27 mm`）：已从原 `M1` 马达圆圈干涉位置迁至 `U1`/`C16` 旁 I²C 枢纽区（`M1` `r=3.50 mm` 内现已 0 异物焊盘）。
  - **投板前关键缺陷修复**：
    - **`SY6970` `Pin 8 (OTG)` 改接可控使能 `OTG_EN`**：从 `GND` 断开，连至 `U11.4 (P1_3)` 并新增下拉电阻 `R_OTG_PD`（`100 kΩ 0402`, `C25741`, `F.Cu (45.80, 12.50) rot=90°`）至 `GND`（复位/高阻阶段硬件关闭 OTG，使能需同时拉高 `OTG_EN` 与置位 `REG03[5]=1`）。
    - **`R_ILIM` 限流阻值修正**：由 `1 kΩ (C2906864)` 改为 **`330 Ω`（`0402WGF3300TCE`, `C25104`, `F.Cu (31.20, 18.40)`）**，将硬件输入限流上限由 `~355 mA` 提升至 `~1.07 A`（`I_INMAX ≈ 355 / R_ILIM`）。
  - **量产 DFM 与载流加固（复审轮）**：
    - **焊盘内过孔清减**：有锡膏 SMD 焊盘内 `0.30 mm` 过孔由 **17 处降至 1 处**（仅 `U13` 迁移重布后 `U1.12 NFC_GPO` 剩 1 颗，其余全部清零；无锡膏裸焊盘 `J_EXT.3` 保留）。
    - **散热地过孔与残线清理**：`U1.33`（`ESP32-C6FH8` `EP`）增至 `2` 颗、`U3.25`（`SY6970` `EP`）增至 `2` 颗、`U11.25`（`AW9523B` `EP`）增至 `4` 颗 `GND` 过孔；删除 `12` 段 `<0.005 mm` 零长度残线。
    - **电源主干分段加宽（总计 `+136.16 mm`）**：`BAT_NEG`（`J2.2→R_SNS.1`）`135.9 → 59.4 mΩ`（**-56%**）、`VBUS`（`J1.A4→F_EXT.1`）`231.9 → 154.6 mΩ`（**-33%**）、`BAT_RAW`（`F_BAT.2→U3.13`）`118.5 → 91.6 mΩ`（**-23%**）、`BAT_FUSED` `19.3 → 15.4 mΩ`、`EXT_5V` `43.3 → 36.3 mΩ`。
- **引脚重分配**（复用 `AW9523BTQR` 空脚）：`U1.19 → FLASH_CS`、`U1.25 → SPI_MISO`、`U11.3 (P1_2) → EPD_CS`、`U11.4 (P1_3) → OTG_EN`、`U11.10 (P0_4) → EPD_BUSY`、`U11.11 (P0_5) → CHG_INT`。
- **生产与导入交付**：
  - DRC：`kicad-cli pcb drc --severity-error` **`errors=0, unconnected=0`**（见 [`drc_combo_v3.json`](drc_combo_v3.json)）。
  - BOM / CPL：[`BOM_SZLCSC_Pro_v3.csv`](BOM_SZLCSC_Pro_v3.csv) · [`BOM_JLCSMT_Pro_v3.csv`](BOM_JLCSMT_Pro_v3.csv)（**66 行 / 144 颗**，含 `J3`、`LED1=SK6805-EC15`、`Q_RGB_INV`、`R_RGB_PU`、`U_RGB_LS=SN74LV1T34DCKR / C78541` 以及防反接 `Q_REV`/`Q_REV_EN`/`R_REV`/`R_REV_PD`；`BOM - PCB = []`）· [`CPL_JLCSMT_Pro_v3.csv`](CPL_JLCSMT_Pro_v3.csv)（**143 颗**贴片，排除 `M1`/`J3_SLD`/`J_EXT`/`TP*`）· [`epd213_c6_combo_v3_ibom.html`](epd213_c6_combo_v3_ibom.html)。
  - Gerber / KiCad 3 文件包：[`Gerber_PCB_combo_v3.zip`](Gerber_PCB_combo_v3.zip)（25 文件）· [`epd213_c6_combo_v3.zip`](epd213_c6_combo_v3.zip)。
  - EasyEDA Pro 导入包（⚠️ 2026-12-30 前历史快照，未含本轮 12-31 外框/`J2`/`J3_SLD`/`SK6805` 修订）：[`../eda_pro/epd213_c6_combo_v3_EasyEDA_Pro_Import.zip`](../eda_pro/epd213_c6_combo_v3_EasyEDA_Pro_Import.zip)（历史 3 拼板包见 [`../old/eda_pro_legacy/epd213_panel_combo_3up_EasyEDA_Pro_Import.zip`](../old/eda_pro_legacy/epd213_panel_combo_3up_EasyEDA_Pro_Import.zip)）。
  - 渲染图（`3136×1792` 高清大图 + 无元件裸板，含 `CHT40MEMS` 修复与本轮布局更新）：[`renders/combo_v3_top.png`](renders/combo_v3_top.png)、[`renders/combo_v3_bottom.png`](renders/combo_v3_bottom.png)、[`renders/combo_v3_iso.png`](renders/combo_v3_iso.png)、[`renders/combo_v3_bare_top.png`](renders/combo_v3_bare_top.png)、[`renders/combo_v3_bare_bottom.png`](renders/combo_v3_bare_bottom.png)、[`renders/combo_v3_bare_iso.png`](renders/combo_v3_bare_iso.png)。

## 正式投板前说明

1. 原理图（`.kicad_sch`）与固件未在本轮同步，导入包仅包含已验证零错误的 PCB 与 BOM/CPL（避免旧原理图网表冲突）；`.epro2` 由用户在 EasyEDA Pro 导入后自行保存。
2. 密集焊盘出口处仍有少量 `0.115–0.128 mm` 颈缩短段；`U12` 距 `ANT1` 禁布区约 `0.92 mm`，建议首版实测 BLE / Wi-Fi 6 射频表现。
3. `J1` `CC1/CC2` 仍为标准 `5.1 kΩ Rd`、`SBU` 与 `SY6970` `D+/D-` / `QON#` 悬空：支持 `J_EXT` 扩展口与无源 `C-to-A / A-to-C` OTG，不支持 `C-to-C` 直连手机/平板反向协商（DRP）。
4. `ATECC608B-MAHDA-S` 的 Config Zone 锁定不可逆，建议首版先用开发板验证配置槽位后再锁片。
5. `CW2217BAAD`（`U4.13` `EP`）保持悬空 NC（防止与 `GND`/`BAT_NEG` 误接短接 `R_SNS` `10 mΩ`）；`U12`（`W25Q128JVPIQ`）`EP` 采用 4 块分格钢网且下方 0 过孔，符合 Winbond 手册规范；Gerber `gbrjob` 元数据标注 `ENIG`，实际下单在嘉立创页面选择 `无铅OSP` 即可。
