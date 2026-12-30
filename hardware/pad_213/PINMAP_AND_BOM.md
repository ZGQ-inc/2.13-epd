# `pad_213` V5 — 引脚映射、10P FPC 线序与核心参数

- **主板**：`74.0 × 54.0 mm` 4L `1.2 mm` FR-4 · **通用转轴小板**：[`universal_hinge_pcb`](../universal_hinge_pcb/README.md) V2（保留整板 `52.0 × 10.5 mm`, 2L **`0.80 mm` FR-4**，必选 `0.8 mm` 匹配夹板公头！）
- **转轴公头与核心 IC**：**`J_PLUG` = `TYPE-C 24P-GTJB 040`（`C3151751`, 夹板式阶梯舌片 `6.10×0.90 mm`, `3 A`, `47 kΩ Rp C25792`）**；`CH32V317WCU6` (`C49188393`), `AW9523BTQR` (`C148077`, `0x5B`), `SY6970QCC` (`C5357542`, `0x6A`), `LM66200DRLR` (`C3235556`), `INA226AIDGSR` (`C49851`, `0x40`), `CW2217BAAD` (`C5203993`, `0x64`), `XC6220B331MR` (`C3040644`), `CH442E` (`C150097`), `ES8311` (`C962342`, `0x18`), `NS4150B` (`C189961`), `MLX90393` (`C2654971`, `0x0C`)
- **V5 关键元件与改动**：
  - `RGB1..12`：单排无缝 12 颗 **`SK6805SIDE-FRGBW-BW-P6`**（**`C7423108`**, `4.8×1.8×1.6 mm`, `R/G/B=5 mA, W=12 mA`, `V_DD=3.7–5.5 V, V_IH≥0.65×VDD`, `R_RGB_DIN=330 Ω C25104`；全亮峰值约 `324 mA / 1.36 W @ 4.2 V`）
  - `J_FPC_M / J_FPC_H`：**`AFC24-S10FIA-00`**（**`C262680`**, 与主体 `AFC24-S24FIA-00` 同系列、`0.5 mm 10P`, **`H=2.00 mm`**, 下接后翻、`0.30 mm` FPC）
  - `J2` 电池座 & `J_SPK` 扬声器座：全部统一为 **`GT-A1002WRS-102SBT01`**（**`C41431902`**, 与 `2.13`/`3.98` 屏幕主体完全同款，JST SH `1.0 mm 2P` 卧贴 `SM02B-SRSS-TB`, **`H=2.95–3.16 mm`**, **`1.0 A`**）：
    - `J2` 位于 `(67.2, 46.5)` `B.Cu`, `rot=90°`, 开口朝左直对左移 `5 mm` 后的 `803450` 电池仓（固件需限 `SY6970` `ICHG ≤ 1.0 A`）。
    - `J_SPK` 位于 `(61.0, 17.2)` `B.Cu`, `rot=90°`, 开口朝左（`Pin 1=SPK_P, Pin 2=SPK_N, MP=GND`；组装时需将 `3520BOXCF-2P1.25` 喇叭插头改压为 **JST SH 1.0 2P** `SHR-02V-S-B`）。
  - `MK1` 麦克风：`ZTS6216`（**`C481302`**, 左移至 **`(19.8, 50.5)`** 防握持遮挡，壳体兼容正面/侧边开孔）
  - `LED_CW1/2`：`E6X0602CWAY1UDA`（**`C375469`**, 外移至小板 `X=2.6 / 45.8 mm`, `100 Ω` 串阻）
  - `LED_WW1/2`：`TJ-S1606EXET5ALC3DW-A5`（**`C48689640`**, 外移至小板 `X=6.2 / 49.4 mm`, `100 Ω` 串阻）
  - `LED_R/G/W/B`：`GL0603UR01` (`C51933292`) / `NCD0603G1` (`C84267`) / `NCD0603W1` (`C84265`) / `NCD0603B1` (`C84266`)
  - V5 壳体结构：喇叭倾角提升至 **`24°`**（背脊 `Z=-18.8 mm`），新增 `pad_213_hinge_cover.stl` 与 `69.6 mm` 全宽 `pad_213_rgb_lightbar.stl`，`12/12` 干涉检查 `0.000 mm³`。

## 1. 10P `0.5 mm` 同向 FPC（Type-A）线序（已核验 `L→R` 一一对应）

| 物理顺序 (`L→R`) | 主板 `J_FPC_M` 脚 (`B.Cu`, 开口朝北) | 小板 `J_FPC_H` 脚 (`B.Cu`, 开口朝南) | 网络名 | 说明 |
| :---: | :---: | :---: | :--- | :--- |
| 1 | 10 | 1 | `LED_WW_K` | 暖白灯低边（主控 `Q_WW` PWM） |
| 2 | 9 | 2 | `LED_CW_K` | 冷白灯低边（主控 `Q_CW` PWM） |
| 3 | 8 | 3 | `VCC_SYS_IN` | 补光灯共阳电源（≤ 80 mA） |
| 4 | 7 | 4 | `GND` | 屏蔽地 |
| 5 | 6 | 5 | `TOP_DM` | USB D-（两侧包地） |
| 6 | 5 | 6 | `GND` | 屏蔽地 |
| 7 | 4 | 7 | `TOP_DP` | USB D+（两侧包地） |
| 8 | 3 | 8 | `GND` | 电源地 |
| 9 | 2 | 9 | `VBUS_BADGE` | `5 V` 并联供电 |
| 10 | 1 | 10 | `VBUS_BADGE` | `5 V` 并联供电 |

## 2. 零冲突 I²C 地址表（`I2C2`: `PB10=SCL`, `PB11=SDA`, `2.2 kΩ` 上拉）

| 7-bit 地址 | 器件 | 位号 | 备注 |
| :---: | :--- | :---: | :--- |
| `0x0C` | `MLX90393ELW-ABA-011-RE` | `U10` | 右侧拇指摇杆（气隙 `1.8 mm`, `|Bz|=19.8 mT`, 上电归零） |
| `0x18` | `ES8311` | `U8` | `MCLK=GND`（`Reg 0x01[7]=1`） |
| `0x40` | `INA226AIDGSR` | `U4` | 测 `VBUS_BADGE` 满电滞回停充 |
| `0x5B` | `AW9523BTQR` | `U11` | `P1_0..3=LED_R/G/W/B`（上电高阻灭灯）, `P1_4=SD_CD`, `P1_5=BTN_MODE`, `P1_6=LM_ST`, `P0_0..3=CHG_INT/FG_ALRT/INA_ALRT/CHG_STAT` |
| `0x64` | `CW2217BAAD` | `U5` | `1=FG_ALRT, 4=CW_CELL, 12=NC, EP=NC` |
| `0x6A` | `SY6970QCC` | `U2` | `TS=5.6 kΩ / 33 kΩ`, `R_ILIM=330 Ω` |

## 3. `CH32V317WCU6` (`QFN-68`) 关键引脚与 `TP_DBG` (`2×6`)
- `PC13 (2)=AW_INTN`、`PA8 (43)=AW_RSTN`、`PA0/1=LED_CW/WW_PWM`、`PA2/3=RGB_DIN/PWR_EN`、`SPI1 MicroSD (PA4..7, SD_PWR_EN=PD2)`、`I2S2 TX (PB12/13/15)` + `I2S3 RX (PA15/PB3/PB5)`、`AMP_CTRL=PB14`、`I2C2=PB10/11`、`USBFS=PA11/12`、`USB_MUX_SEL=PB6`、`OTG_EN=PB7`、`SWD=PA13/14`、`UART1=PA9/10`（注：V5 `DBG_TX` `U1.44 ↔ TP_DBG.9` 未连，可通过 `SWD`/`USBFS` 调试）。
- `TP_DBG` Row 1：`G`, `3V3`, `SYS`, `5V`, `BAT`, `RST` · Row 2：`DIO`, `CLK`, `TX`, `RX`, `SCL`, `SDA`。
- 背面测试按键：`SW_RST`、`SW_BOOT`、`SW_MODE`（`GT-TC024S-H0060-L1` `C963197`）。
