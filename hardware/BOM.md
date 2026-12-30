# 2.13" E-Paper Hardware BOM & Pin Assignment (`ESP32-C6`)

> **PCB 工艺参数**：<br>
> 4 层板（`F.Cu / In1.Cu(GND) / In2.Cu(PWR) / B.Cu`）· 板厚 **0.8 mm**（推荐 `JLC04081H-7628` 免费叠层）· 外形 **65.15 × 30.75 mm** · 50Ω RF 线宽 **0.18 mm** · 全板过孔盖油 **0.50 mm / 钻孔 0.30 mm**<br>
> **配置版本（共板同位号 · 已移除 `Std`）**：**`Pro`（全功能旗舰）** / **`Lite`（极简低电分压采样）**；均已验证 **`DRC Violations=0 / Unconnected=0 / Parity=0 / ERC Errors=0`**。

---

## 一、 核心物料总表（LCSC / 嘉立创 SMT 已核验清单）

| 位号 | 型号 / 规格 | 封装 | LCSC (Pro) | Pro | Lite | 功能说明 |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **U1** | `ESP32-C6FH8` (Pro) / `ESP32-C6FH4` (Lite) | `QFN-32 (5×5mm)` | `C41459370` | ✅ (FH8) | ✅ (`C6908287` FH4) | **Pro 保留 8MB 105°C (`C41459370`)**；Lite 用 4MB FH4 (`C6908287`) |
| **ANT1** | `SLDA31-2R450G-S2TF` (顺络 2.45GHz) | `3216 (1206)` | `C6807751` | ✅ | ✅ | 陶瓷天线（Pin 2 `NC` 悬空不接地，无 `R4`） |
| **Y1** | `40 MHz ±10ppm 12pF` | `SMD-3225-4P` | `C18214314` | ✅ | ✅ | 扬兴 `XL2EL89COI-111YLC-40M` |
| **Y_C6 / Y2** | `32.768 kHz 12.5pF ±20ppm` | `SMD-3215-2P` | `C19723454` | ✅ (×2) | ✅ (`Y_C6`) | 华昕 `3K32.768XQ`（`Y_C6` 接 C6 RTC，`Y2` 接 `U9`） |
| **U2** | `USBLC6-2SC6` (UMW) | `SOT-23-6` | `C2687116` | ✅ | ✅ | USB 2.0 高速 ESD 保护 |
| **U3** | `TP4057 / LR4057` | `SOT-23-6` | 见 CSV | ✅ | ✅ | 关机 `VBUS` 自动红/绿充电指示，开机可经 `AW9523 P0_3` 静音 |
| **U4** | `CW2217BAAD` (赛微) | `DFN-12 (4.0×2.5mm)` | `C5203993` | ✅ | ❌ DNP | 单节锂电库仑计（**I²C `0x64`**, **EP Pad 13 悬空 NC**, 配 `R_SNS 10mΩ C51934131` 无交叉开尔文采样 + `TH_FG 10k B3435 C209959`） |
| **U5** | `ME6211C33M5G-N` | `SOT-23-5` | `C82942` | ✅ | ✅ | 3.3V / 500mA 低噪 LDO |
| **U6** | `QMI8658A` | `Bosch_LGA-14_3x2.5mm_P0.5mm` | `C3021082` | ✅ | ❌ DNP | 6 轴 IMU（4+3+4+3 原厂封装，`SA0=GND → 0x6B`） |
| **U7** | `CHT40MEMS` *(贴 `B.Cu`)* | `DFN-4 (1.5×1.5mm)` | `C54305346` | ✅ | ❌ DNP | 数字温湿度传感器（I²C `0x44`） |
| **U8** | `LTR-303ALS-01` *(贴 `B.Cu`)* | `DFN-6 (2×2mm)` | `C364577` | ✅ | ❌ DNP | 环境光传感器（I²C `0x29`） |
| **U9** | `BM8563EHA` | `TSSOP-8` | `C21390375` | ✅ | ❌ DNP | 实时时钟（I²C `0x51`，经 `D_RTC BAV70` 常供 `VDD_RTC`） |
| **U10** | `NT3H2111W0FHKH` (NXP) | `XQFN-8 (1.6×1.6mm)` | `C710403` | ✅ | ❌ DNP | ISO 14443-A + I²C **`0x55`** 双界面 NFC（内置 `Ci=50pF`，中心块禁焊，取消 `C_NFC`） |
| **U11** | `AW9523BTQR` (艾为) | `TQFN-24-EP (4×4mm)` | `C148077` | ✅ | ✅ | I²C 16 路 IO/LED 扩展（**`0x5B`**, 内部 `100kΩ` 下拉使 `RSTN=GND` 待机 `0.1µA`） |
| **BZ1** | `MLT-5020` (华能) | `5.0×5.0×2.0mm SMD` | `C94598` | ✅ | ❌ DNP | 无源电磁蜂鸣器（`4kHz / 12Ω`, `rot=180°` `+` 朝右上接 `VCC_3V3`） |
| **M1** | `LCM0720A3134F` (立得) | `Coin_Motor_2Pad` | `C2895081` | 手焊 | ❌ DNP | `Ø7×2.1mm` 扁平震动马达（贴 `J2` 旁，不进 `CPL`，已移除 `PAD_BAT`） |
| **J4** | `F0504-H-04-10G-R` | `FPC_0.5mm_4P` | `C510961` | ✅ | ❌ DNP | **首选通用 [`nfc_fpc_universal/`](nfc_fpc_universal/README.md) v3**（12 拼约 ¥4/颗）；旧 `nfc_antenna_213` 为**非必要/可选大面积增强版** |
| **J2** | `GT-A1002WRS-102SBT01` | `SH 1.0mm 2P` | `C41431902` | ✅ | ✅ | 锂电池接口 |
| **J3** | `AFC24-S24FIA-00` *(ZIF)* / `ENIG` *(Solder)* | `0.5mm` / `0.8mm 24P` | `C262683` / `—` | 按版 | 按版 | 墨水屏连接座或板缘直焊金手指 |
| **J1** | `TYPE-C16PIN` (首韩) | `16P 卧贴` | `C393939` | ✅ | ✅ | USB Type-C 接口（5V/3A） |
| **SW1** | `MSK12C02` (首韩) | `卧式侧拨 3P` | `C431540` | ✅ | ✅ | 现货电源硬切断开关（外壳滑帽适配 `1.0–1.5mm` 柄） |
| **SW2, SW3** | `TSC4A 160gf-WZ 016` | `侧按微动 4P SMD` | `C2906284` | ✅ | ✅ | 无定位柱侧按微动 |
| **SW4** | `GT-TC024S-H0060-L1` | `0.6mm` 超薄轻触 | `C963197` | ✅ | ✅ | 硬件复位键（`CHIP_PU`） |
| **LED1** | `SK6805-EC15` *(贴 `B.Cu`)* | `1515 RGB (3.5-5.5V)` | `C2890035` | ✅ | ✅ | 单线幻彩 RGB 指示灯（`RGB_PWR_EN` 门控供电；库存充足，3.3V 低于手册下限 `3.5V`，首版建议实测） |
| **LED2~5** | `GL0603UR01` / `NCD0603{G,W,B}1` | `0603` | 见 CSV | ✅ | ✅ | C 口旁红/绿（充/满）、白/蓝（辅助）指示灯 |
| **D_RTC** | `BAV70` | `SOT-23` | `C68978` | ✅ | ❌ DNP | 共阴极双二极管构成常供 `VDD_RTC` |
| **D2, D_BZ, D_MOT** | `BAT54WS` | `SOD-323` | `C22629` | ✅ | 按版 | `SW2` 唤醒隔离与蜂鸣/马达续流 |
| **Q1 / Q2, Q3…** | `AO3400A` / `AO3401A` | `SOT-23` | `C347475` / `C347476` | ✅ | ✅ | 升压、蜂鸣、马达、灯控与电源门控 MOS |
| **D1, D3, D4, D5** | `MBR0540` | `SOD-123F` | `C77337` | ✅ | ✅ | 肖特基二极管 |
| **R_ADC1/2** | `1 MΩ 1%` (×2) | `0402` | `C26083` | ❌ DNP | ✅ | Lite 版复用 `IMU_INT` (`GPIO5 / ADC1_CH5`) 电池分压采样 |

> **BOM 统计**：`pcb_combo_v3`（`SY6970 + OTG_EN + R_ILIM 330Ω + W25Q128 + R_EPDCS + PPTC/OTG/ESD + ATECC608B + 2.2kΩ I²C + J_EXT`）Pro **63 行 / 137 颗**（`CPL` **136** 颗，含 `J3`，详见 [`pcb_combo_v3/BOM_SZLCSC_Pro_v3.csv`](pcb_combo_v3/BOM_SZLCSC_Pro_v3.csv)、[`pcb_combo_v3/BOM_JLCSMT_Pro_v3.csv`](pcb_combo_v3/BOM_JLCSMT_Pro_v3.csv) 与 [`pcb_combo_v3/CPL_JLCSMT_Pro_v3.csv`](pcb_combo_v3/CPL_JLCSMT_Pro_v3.csv)）；原 `pcb_zif`/`pcb_solder` 已归档至 `local/archive_hardware/`。完整采购与单套参考见 [`PRICE_REFERENCE.md`](PRICE_REFERENCE.md)。

---

## 一（补）、 `pcb_combo_v3`（`SY6970QCC` + `W25Q128JVPIQ` 原型）相对 `pcb_combo` 补充采购 BOM 与改线

基于 [`pcb_combo/`](pcb_combo/) 新建，背面保持平整（`U12`/`C_FL`/`R_FL_CS` 全在正面 `F.Cu` 天线左侧），**DRC `0 / 0 / 0`**（78 脚网表 0 不匹配）。相对现有 `pcb_combo` / `pcb_zif` Pro BOM 的物料增减如下：

| 动作 | 位号 | 型号 / 规格 | 封装 | LCSC 编号 | 单套变更 | 5 套补买 | 备注 |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **新增** | `U3` | `SY6970QCC` | `QFN-24-1EP_4x4mm` | `C5357542` | `+1` | **5** | 替换原 `TP4057`（`C440390`），支持 `5V OTG` 反向供电（I²C `0x6A`） |
| **新增** | `U12` | `W25Q128JVPIQ` | `WSON-8-1EP_6x5mm` | `C190862` | `+1` | **5** | 3.3V `128Mbit (16MB)` SPI NOR Flash，贴正面 `F.Cu` 天线左侧 |
| **新增** | `L_CHG` | `WPN252012H1R0MT` (`1.0µH 4.2A`) | `L_2520_2.5x2mm` | `C98348` | `+1` | **5** | `SY6970` 同步升降压电感 |
| **新增/升级** | `C4,C17,C24,C_PMID` | `CL10A106MA8NRNC` (`10µF 25V X5R`) | `0603` | `C96446` | `+4` | **20** | 新增 `C_PMID`，并将原 `C4/C17/C24` 统一升级为 25V 耐压 |
| **增补** | `Q_STAT_INV` | `AO3400A` | `SOT-23` | `C347475` | `+1`（5→6） | **5**\* | 充电完成反相驱动 `LED3`；原余料足够可免补 |
| **修正** | `R_ILIM` | `0402WGF3300TCE` (`330Ω 1%`) | `0402` | `C25104` | `+1`（替代原 `1kΩ`） | **5** | `SY6970` 硬件 `ILIM` 由 `~355mA` 升至 `~1.07A`（`R22/R24` 仍为 `C2906864` ×2） |
| **增补** | `R_OTG_PD` | `0402WGF1003TCE` (`100kΩ 1%`) | `0402` | `C25741` | `+1`（10→11） | **5**\* | `OTG_EN` 下拉，复位期间硬件关闭升压；立创 MOQ=100，已买过通常免补 |
| **增补** | `R_CINT,R_EPDCS,R_FL_CS,R_STAT_PU,R_TS_PD,R_TS_PU` | `0402WGF1002TCE` (`10kΩ 1%`) | `0402` | `C25744` | `+6`（8→14） | **30**\* | 含 `EPD_CS` 上拉；立创 MOQ=100，已买过通常免补 |
| **替换** | `R2,R3` | `0402WGF2201TCE` (`2.2kΩ 1%`) | `0402` | `C25879` | `2`（替换 `C25900`） | **10** | I²C 强上拉，适配板载多从机与外置 `J_EXT` 模块总线 |
| **新增** | `D_VBUS,D_EXT_SDA,D_EXT_SCL` | `PESD5V0S1BL,315` (`5V` 双向 TVS) | `DFN1006` | `C84374` | `+3` | **15** | `J1` `VBUS` + `J_EXT` I²C 线双向 ESD 防护 |
| **新增** | `F_BAT` | `SL0805200` (`2.0A/4.0A 6V` PPTC) | `0805` | `C70158` | `+1` | **5** | `J2.1 (BAT_FUSED)` ↔ `BAT_RAW` 自恢复保护（`4–45 mΩ`） |
| **新增** | `F_EXT` | `0603L050/6AR` (`0.5A 6V` PPTC) | `0603` | `C7472536` | `+1` | **5** | `VBUS` ↔ `J_EXT.1 (EXT_5V)` OTG 模块限流隔离 |
| **新增** | `U13` | `ATECC608B-MAHDA-S` (I²C `0x60`) | `UDFN-8 2×3mm` | `C1518773` | `+1` | **5** | 硬件安全加密芯片（`EP=GND`，配 `C_SEC 0.1µF`） |
| **新增（裸焊盘）** | `J_EXT` | `EXT_I2C_4P_P1.27_SMD_Pad` | `B.Cu 4P` | — | `0` | **0** | 背面齐平扩展焊盘（`EXT_5V/GND/SDA/SCL`），无锡膏、不进 BOM/CPL |
| **增补** | `C_BTST,C_FL,C_SEC` | `CL05B104KO5NNNC` (`0.1µF 16V X7R`) | `0402` | `C1525` | `+3`（9→12） | **15**\* | 含 `U13` 去耦；立创 MOQ=100，已买过通常免补 |
| **复用** | `C_REGN` | `CL10A475KO8NNNC` (`4.7µF 16V X5R`) | `0603` | `C19666` | `0`（仍 2） | **0** | 复用原 `C4` 的 `C19666` |
| **取消** | `U3(旧),D5,Q3,R5,R6,R_CHRG_PU,C17/C24(旧10V)` | `TP4057/MBR0540/AO3401A/3.3k/100k/10uF_10V` | — | — | `-1/-1/-1/-1/-2/-2` | — | 省去旧线性充电与旁路件（`C19702` 4→2、`C25741` 12→11(含 `R_OTG_PD`)、`C77337` 4→3、`C347476` 4→3、`C25890` 1→0） |

> \* 号阻容与 `AO3400A` 为原有同编号物料，若此前已按立创 MOQ 采购通常无需额外补单。`pcb_combo_v3` 引脚改线：`U1.19 (GPIO15) → FLASH_CS`、`U1.25 (GPIO20) → SPI_MISO`、`U11.3 (P1_2) → EPD_CS`、`U11.4 (P1_3) → OTG_EN`、`U11.10 (P0_4) → EPD_BUSY`、`U11.11 (P0_5) → CHG_INT`。

---

## 二、 ESP32-C6FH8 (QFN-32) 全引脚分配表（与 `build_213epd_pcbs.py` / `sch_builder.py` 1:1 同步）

| ESP32-C6 引脚 | QFN-32 Pin | 分配信号 | 硬件/软件说明 |
| :--- | :---: | :--- | :--- |
| **`GPIO0`** | 6 | `XTAL_32K_P` | 接 `Y_C6` 32.768 kHz 晶振 |
| **`GPIO1`** | 7 | `XTAL_32K_N` | 接 `Y_C6` 32.768 kHz 晶振 |
| **`GPIO2`** | 8 | `SW2_WAKE` (`LP_IO2`) | 经 `D2` (`BAT54WS`) 耦合自 `SW2` 深睡唤醒 |
| **`GPIO3`** | 9 | `SW3_BTN` (`LP_IO3`) | `SW3` 功能键（支持深睡唤醒） |
| **`GPIO4`** | 10 | `BZ_PWM` (`LP_IO4`) | `MLT-5020` 无源蜂鸣器 PWM 驱动 |
| **`GPIO5`** | 11 | `IMU_INT` (`LP_IO5 / ADC1_CH5`) | Pro 接 `QMI8658A` 中断；Lite 复用为 `R_ADC1/R_ADC2` 分压采样（互斥贴装） |
| **`GPIO6`** | 12 | `NFC_GPO` (`LP_IO6`) | `NT3H2111` `FD` 场检测唤醒 |
| **`GPIO7`** | 13 | `RTC_INT` (`LP_IO7`) | `BM8563EHA` 定时唤醒 |
| **`GPIO8`** | 14 | `I2C_SDA` | Strapping（`4.7 kΩ` 上拉至 `3.3V`） |
| **`GPIO9`** | 15 | `SW2_BOOT` | Strapping（`10 kΩ` 上拉，接 `SW2`） |
| **`GPIO12`** | 16 | `USB_D-` | 原生 USB Serial/JTAG |
| **`GPIO13`** | 17 | `USB_D+` | 原生 USB Serial/JTAG |
| **`GPIO14`** | 18 | `I2C_SCL` | I²C 时钟线（`4.7 kΩ` 上拉至 `3.3V`） |
| **`GPIO15`** | 19 | `EPD_BUSY` | Strapping，墨水屏忙状态回读 |
| **`GPIO16 (U0TXD)`** | 21 | `UART0_TX` | 背面调试/救砖测试点 `TP7` |
| **`GPIO17 (U0RXD)`** | 22 | `UART0_RX` | 背面调试/救砖测试点 `TP8` |
| **`GPIO18`** | 23 | `EPD_DIN` | 墨水屏 SPI MOSI |
| **`GPIO19`** | 24 | `EPD_SCK` | 墨水屏 SPI SCK |
| **`GPIO20`** | 25 | `EPD_CS` | 墨水屏片选 |
| **`GPIO21`** | 26 | `EPD_DC` | 墨水屏数据/命令 |
| **`GPIO22`** | 27 | `RGB_DIN` | `SK6805-EC15` 单总线数据 |
| **`GPIO23`** | 28 | `AW_RSTN` | `AW9523BTQR` 复位（无外下拉；芯片内部 `100kΩ` 下拉保持 `ISTB=0.1µA`） |

> **AW9523BTQR (`U11`, `0x5B`) 扩展分配**：`P1_0 (1) = LED_W_K` · `P1_1 (2) = LED_B_K` · `P0_0 (5) = CHG_STAT_MCU` · `P0_1 (6) = FG_ALRT` · `P0_2 (7) = MOT_EN` · `P0_3 (8) = CHG_LED_OFF` · `P1_4 (14) = EPD_RST` · `P1_5 (15) = RGB_PWR_EN` · `P1_6 (16) = EPD_PWR_EN`（`AD1=AD0=VCC` 时 `P1_0..P1_7` 上电默认为推挽高电平，保证屏幕与 RGB 默认断电）。

---

## 三、 电池选型对照（标准后盖 vs 长续航后盖）

| 后盖型号 | 推荐锂电池规格 | 预留电池仓尺寸 (L×W×H) | 参考容量 | 整机总厚度 | 备注 |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **`case_back_standard`** | **`303040` / `303048`** | `49.2 × 30.6 × 3.35 mm` | 350–600 mAh | **10.95 mm** | 含 `M1` 压紧突起与内侧 `27×27×0.45mm` NFC 贴片槽 |
| **`case_back_longlife`** | **`603040` / `603048`** | `49.2 × 30.6 × 6.35 mm` | 750–1000 mAh | **13.95 mm** | 同上（原 ESL `14.00 mm`） |
