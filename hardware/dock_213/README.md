# `dock_213`（原 `dock_v4` V7）— 桌面 / 铁墙磁吸智能家居底座（`90.0 × 74.0 mm` 4L `1.2 mm`）+ 双色温与旋转传感器转轴小板

V7 移除了与 `2.13`/`3.98` 主体 `U7`（`CHT40MEMS` `0x44`）重复的板载 `SHT40`（`U11`/`C_SHT`），将全部定向感知器件（`HLK-LD2410B-P` 24G 雷达、`VL53L5CXV0GC/1` ToF、`S18-L262B-2` 热释电）以及**两侧对称双色温侧发光补光灯**（`LED_CW1/2` `C375469`、`LED_WW1/2` `C48689640`）全部集成在独立旋转的 [`../dock_213_hinge/`](../dock_213_hinge/README.md) V7 转轴小板上；两板统一复用与 `2.13` 主体 `J3` 完全同款的 **`AFC24-S24FIA-00` (`C262683`, `24P 0.5 mm`, `H=2.00 mm`)** 同向 FPC 连接。`pad_213` 手柄继续保留原 `10P` 灯翼小板 [`../pad_213_hinge/`](../pad_213_hinge/README.md)。

## 渲染与装配展示（`populated` + `bare` 六视图）

| 主板正面 (`F.Cu`) | 裸板正面 (`bare`) | 等轴测 (`ISO`) | 主板背面 (`B.Cu`) |
| :---: | :---: | :---: | :---: |
| <img src="renders/dock_v4_top.png" width="210" alt="dock_v4 V7 Top"> | <img src="renders/dock_v4_bare_top.png" width="210" alt="dock_v4 V7 Bare Top"> | <img src="renders/dock_v4_iso.png" width="210" alt="dock_v4 V7 ISO"> | <img src="renders/dock_v4_bottom.png" width="210" alt="dock_v4 V7 Bottom"> |

| 转轴小板正面 (`F.Cu`) | 转轴小板裸板正面 (`bare`) | 转轴小板背面 (`AFC24-24P`) | V7 成品外壳（`96×80×22.0 mm`） |
| :---: | :---: | :---: | :---: |
| <img src="../dock_213_hinge/renders/dock_sensor_hinge_top.png" width="210" alt="dock_213_hinge V7 Top"> | <img src="../dock_213_hinge/renders/dock_sensor_hinge_bare_top.png" width="210" alt="dock_213_hinge V7 Bare Top"> | <img src="../dock_213_hinge/renders/dock_sensor_hinge_bottom.png" width="210" alt="dock_213_hinge V7 Bottom"> | <img src="renders/dock_v4_v6_enclosure_showcase.png" width="210" alt="dock_213 V7 Enclosure"> |

## V7 核心架构与变更

- **恢复双色温补光灯驱动**：主板右侧新增 `Q_CW` / `Q_WW`（`AO3400A`, `C347475`）与 `R_CW_PD` / `R_WW_PD`（`100 kΩ`, `C25741`），由 `CH32V208RBT6` `U1.37 (PC6 / TIM3_CH1 remap)` 与 `U1.38 (PC7 / TIM3_CH2 remap)` 独立 PWM 调光；阳极经 `2× VCC_SYS_IN` 并联直供转轴小板。
- **统一 `24P AFC24-S24FIA-00` (`C262683`)**：与 `2.13` 主体 `J3` 同一立创料号（零新增 FPC SKU）；增加 `GND` 隔离脚把高速 USB / I²C 与 PWM 补光灯严格分开。已直接从两块 PCB 交叉核对 `Main (25-i) ↔ Sub (i)` **`0/24` 错位**。
- **去掉重复 `SHT40`**：入座时主控每 `1 s` 读取屏幕主体 `CHT40MEMS` (`0x44`) 并通过 `0xE000`（`set_rht_compensation`）写入 `STCC4-D-R3` (`U10`, `0x65`)；离线独立运行可经底边 `J_I2C_EXT` 外接 `SHT40`。
- **电源与保护修正**：`R_TS_PU` = `R_TS_PD` = **`10 kΩ` (`C25744`)**；`J2` 为 **`GT-A1002WRS-102SBT01` (`C41431902`, 额定 `1.0 A`)**，固件需限制 `SY6970` `ICHG ≤ 1.0 A`（`R_ILIM = 330 Ω` 对应输入限流约 `1.21 A`）。
- **V7 外壳**（`96 × 80 × 22.0 mm`）：铰链 FPC 槽扩宽至 `17.6 mm` 适配 `24P AFC24-S24FIA-00`，旋转下巴扩至 `72.0 mm`（匹配 `68.0×20.0 mm` V7 小板），**新增前缘左右双色温导光槽**（`X=±19.6..±32.2`）+ 修正后 `VL53L5CX` 光孔（`8.6×6.4 mm`）+ **`S18-L262B-2` 专用 `SB-SF-01`/`SB-F-14` 菲涅尔透镜限位压环与 `φ12.9 mm` 出光孔** + 雷达 `0.65 mm` 透波罩。`6/6` STL 水密（`wt=True`），`17/17` 项 `manifold3d` 干涉检查均为 **`0.000 mm³`**。

## 产线交付物与 DRC

- **主板 `epd_dock_v4.kicad_pcb`**：DRC **`0` errors / `198` warnings / `0` unconnected**
  - [Gerber_dock_v4.zip](Gerber_dock_v4.zip) · [epd_dock_v4.zip](epd_dock_v4.zip) · [EasyEDA Pro](../eda_pro/epd_dock_v4_EasyEDA_Pro_Import.zip)
  - [BOM_SZLCSC_Dock_v4.csv](BOM_SZLCSC_Dock_v4.csv) / [BOM_JLCSMT_Dock_v4.csv](BOM_JLCSMT_Dock_v4.csv)（`48` 行 / `97` 颗 `+2` DNP `C_X1/C_X2` / `0` 缺失料号）· [CPL_JLCSMT_Dock_v4.csv](CPL_JLCSMT_Dock_v4.csv)
  - 交互式深色模式 BOM：[epd_dock_v4_ibom.html](epd_dock_v4_ibom.html)
- **配套转轴小板**：[`../dock_213_hinge/`](../dock_213_hinge/README.md)（**打样必选 `0.8 mm` 板厚**；旧 V4 小板已归档至 [`../old/dock_v4_hinge_legacy/`](../old/dock_v4_hinge_legacy/)）。
- 详细引脚与 `24P FPC` 线序见 [`PINMAP_AND_BOM.md`](PINMAP_AND_BOM.md)。
