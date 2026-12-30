# `dock_v4` V7 — 引脚映射、24P FPC 线序与核心参数

- **主板**：`90.0 × 74.0 mm` 4L `1.2 mm` FR-4 · **转轴小板**：[`dock_sensor_hinge`](../dock_sensor_hinge/README.md) V7（`68.0 × 20.0 mm`, 2L **`0.80 mm` FR-4**，打样必选 `0.8 mm` 匹配夹板公头）
- **转轴公头**：`J_PLUG` = `TYPE-C 24P-GTJB 040`（`C3151751`, 夹板阶梯舌片, `3 A`, `47 kΩ Rp C25792`）
- **主控**：`CH32V208RBT6`（`C5448615`, `LQFP-64M`, `160 KB Flash / 32 KB SRAM`, `C_X1/X2=DNP`, `C_32K1/2=18 pF C1549`）
- **双色温补光 PWM**：`U1.37 (PC6 / TIM3_CH1 remap)` → `Q_CW` (`AO3400A`, `100 kΩ` 下拉) → `LED_CW_K`；`U1.38 (PC7 / TIM3_CH2 remap)` → `Q_WW` (`AO3400A`, `100 kΩ` 下拉) → `LED_WW_K`
- **电源与电池**：`J2` `GT-A1002WRS-102SBT01`（`C41431902`, `SM02B-SRSS-TB`, 额定 **`1.0 A`**）+ `126065 5000 mAh` + `SY6970QCC`（`R_TS_PU=R_TS_PD=10 kΩ C25744`, `R_ILIM=330 Ω` 对应 `IINMAX ≈ 1.21 A`，固件需限 `ICHG ≤ 1.0 A`）+ `LM66200DRLR` + `INA226AIDGSR` + `CW2217BAAD`（`C_FG=4.7 µF 10 V`, `TH_FG=C695600`）+ `XC6220B331MR`（`C3040644`）
- **状态灯**：`LED_R` (`PC0`, `C51933292`) / `LED_G` (`PC1`, `C84267`) 居左、`LED_W` (`PC2`, `C84265`) / `LED_B` (`PA5 pin 21`, `C84266`) 居右（低有效，经 `1 kΩ` 串阻接 `VCC_3V3`）

## 1. `24P` 转轴 FPC 线序（`AFC24-S24FIA-00`, `C262683`, `0.5 mm`, `H=2.00 mm`，与 `2.13` 主体 `J3` 同料号）

- 排线规格：**同向（Type-A）`24P 0.5 mm` 间距、`0.30 mm` 厚**，U 型折弯连接主板 `J_HINGE` (`F.Cu`, 开口朝南) 与小板 `J_FPC_H` (`B.Cu`, 开口朝南)。
- 已直接从两块 PCB 焊盘交叉核对 `Main (25-i) ↔ Sub (i)`（**`0/24` 错位**）：

| 主板 `J_HINGE` | 小板 `J_FPC_H` | 信号 | 说明 |
| :---: | :---: | :--- | :--- |
| `24`, `23` | `1`, `2` | `VBUS_BADGE` | 主体 `5 V` 并联供电 |
| `22` | `3` | `GND` | USB 屏蔽地 |
| `21` | `4` | `FOLD_DP` | USB `D+`（经 `CH442E`） |
| `20` | `5` | `GND` | USB 屏蔽地 |
| `19` | `6` | `FOLD_DM` | USB `D-`（经 `CH442E`） |
| `18` | `7` | `GND` | 电源/高速隔离地 |
| `17` | `8` | `VCC_5V_RADAR` | 雷达 `5 V`（主板 `Q_RADAR` 门控） |
| `16` | `9` | `GND` | 雷达参考地 |
| `15` | `10` | `RADAR_OUT` | 雷达存在输出 |
| `14` | `11` | `RADAR_TX` | 主控 TX → 雷达 RX (`pin 3`) |
| `13` | `12` | `RADAR_RX` | 雷达 TX (`pin 2`) → 主控 RX |
| `12` | `13` | `PIR_OUT` | `S18-L262B-2` `REL` 输出 |
| `11` | `14` | `VCC_3V3` | ToF / PIR `3.3 V` 供电 |
| `10` | `15` | `I2C_SDA` | `I2C2`（`PB11`, `2.2 kΩ` 上拉在主板） |
| `9` | `16` | `I2C_SCL` | `I2C2`（`PB10`, `2.2 kΩ` 上拉在主板） |
| `8` | `17` | `TOF_INT` | `VL53L5CX` 中断（小板 `47 kΩ` 上拉） |
| `7` | `18` | `TOF_LPN` | `VL53L5CX` 低功耗使能（小板 `47 kΩ` 上拉） |
| `6` | `19` | `GND` | PWM 与 I²C 隔离地 |
| `5`, `4` | `20`, `21` | `VCC_SYS_IN` | 双色温补光灯阳极并联总线 |
| `3` | `22` | `GND` | PWM 回流地 |
| `2` | `23` | `LED_CW_K` | 冷白补光 PWM 阴极（`Q_CW`） |
| `1` | `24` | `LED_WW_K` | 暖白补光 PWM 阴极（`Q_WW`） |

## 2. 零冲突 I²C 地址表（`I2C2`: `PB10=SCL`, `PB11=SDA`, `2.2 kΩ` 上拉）

| 7-bit 地址 | 器件 | 所在板/位号 | 备注 |
| :---: | :--- | :---: | :--- |
| `0x29` | `VL53L5CXV0GC/1` | 小板 `U_TOF` | 经 `24P FPC` 接入 |
| `0x40` | `INA226AIDGSR` | 主板 `U4` | 测 `VBUS_BADGE` 双向功率 |
| `0x44` | `CHT40MEMS` / 外接 `SHT40` | 屏幕主体 `U7` / `J_I2C_EXT` | 主板已移除重复 `U11`；离线可外接 |
| `0x59` | `SGP41-D-R4` | 主板 `U9` | VOC + NOx |
| `0x64` | `CW2217BAAD` | 主板 `U5` | `1=FG_ALRT, 4=CW_CELL, 12=NC, EP=NC` |
| `0x65` | `STCC4-D-R3` | 主板 `U10` | `ADDR=3V3`；需每 `1 s` 经 `0xE000` 注入 T/RH |
| `0x6A` | `SY6970QCC` | 主板 `U2` | `OTG_EN=PB12`, `TS=10 kΩ/10 kΩ`, `R_ILIM=330 Ω` |
| `0x77` | `SPA06-003` | 主板 `U8` | 大气压（`CSB=SDO=3V3`） |

## 3. `TP_DBG` (`2×7`) 与按键

- Row 1：`GND`, `3V3`, `VSYS`, `5V`, `BAT`, `RST`, `BOOT`
- Row 2：`DIO`, `CLK`, `TX1`, `RX1`, `SCL`, `SDA`, `PG` (`LM_ST`)
- 按键：`SW3` (`RST`) + `SW4` (`BOOT`) 位于 `F.Cu` 右侧；`SW2` 模式键在左侧沿，`SW1` 总开关在右侧沿。

## 4. 关键固件与装配约束

- `CH32V208RBT6` LED 脚：`PC0=LED_R_N`、`PC1=LED_G_N`、`PC2=LED_W_N`、`PA5=LED_B_N`、`PC6 (TIM3_CH1 remap)=LED_CW_PWM`、`PC7 (TIM3_CH2 remap)=LED_WW_PWM`。
- `STCC4-D-R3` 入座时必须每秒推送主体 `CHT40MEMS` 的 T/RH（`0xE000`）。
- `HLK-LD2410B-P` 持续功耗约 `0.40 W`（均值 `79–82 mA`, 峰值 `130 mA`），建议由 `S18-L262B-2` (`PIR_OUT`) 门控 `Q_RADAR` 供电。
- `J2` 额定 `1.0 A`，固件须将 `SY6970` `REG04` 的 `ICHG` 限制在 **`≤ 1.0 A`**。
