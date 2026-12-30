# `dock_213_hinge`（原 `dock_sensor_hinge` V7）— 底座专用双色温 + 旋转传感器转轴小板（`68.0 × 20.0 mm`, 2L `0.80 mm`）

本小板专供 [`../dock_213/`](../dock_213/README.md) V7 底座使用，随屏幕翻转，同时集成**两侧对称双色温侧发光补光灯**与全部定向感知器件：`HLK-LD2410B-P` 24 GHz 雷达（直插母座、全正反无铜净空区）、`VL53L5CXV0GC/1` ToF、`S18-L262B-2` 贴片热释电 PIR（须配 `SB-SF-01`/`SB-F-14` 菲涅尔透镜），并通过与 `2.13` 主体 `J3` 同料号的 **`AFC24-S24FIA-00` (`C262683`, `24P 0.5 mm`)** 同向 FPC 连接底座主板。全板 24 个器件最小同面焊盘间距 **`+1.49 mm`**。

> **打样必读**：PCB 厚度 **必须选 `0.8 mm` FR-4**（匹配夹板式 USB-C 公头 `C3151751` 槽口）；本板不用于 `pad_213` 手柄。

## 高清渲染图（`populated` + `bare` 完整六视图）

| 正面 (`F.Cu`) | 背面 (`B.Cu`, `AFC24-24P`) | 等轴测 (`ISO`) |
| :---: | :---: | :---: |
| <img src="renders/dock_sensor_hinge_top.png" width="280" alt="Top"> | <img src="renders/dock_sensor_hinge_bottom.png" width="280" alt="Bottom"> | <img src="renders/dock_sensor_hinge_iso.png" width="280" alt="ISO"> |

| 裸板正面 (`bare_top`) | 裸板背面 (`bare_bottom`) | 裸板等轴测 (`bare_iso`) |
| :---: | :---: | :---: |
| <img src="renders/dock_sensor_hinge_bare_top.png" width="280" alt="Bare Top"> | <img src="renders/dock_sensor_hinge_bare_bottom.png" width="280" alt="Bare Bottom"> | <img src="renders/dock_sensor_hinge_bare_iso.png" width="280" alt="Bare ISO"> |

## 关键器件与装配

| 位号 | 型号 | 立创编号 | 工艺 | 说明 |
| :--- | :--- | :---: | :---: | :--- |
| `J_PLUG` | `TYPE-C_24P-GTJB040` | `C3151751` | SMT | 夹板阶梯舌片公头，配 `R_CC=47 kΩ (C25792)`、`D_DP/D_DM=PESD5V0S1BL` |
| `J_FPC_H` | `AFC24-S24FIA-00` | `C262683` | SMT (`B.Cu`) | `24P 0.5 mm` 下接翻盖座（与 `2.13` 主体 `J3` 同款），配同向 Type-A `0.30 mm` 排线 |
| `LED_CW1/CW2` | `E6X0602CWAY1UDA` | `C375469` | SMT | 侧发光冷白补光（`rot=0°`, 发光面朝 `-Y` 屏幕方向），配 `2× 100 Ω (C25076)` |
| `LED_WW1/WW2` | `TJ-S1606EXET5ALC3DW-A5` | `C48689640` | SMT | 侧发光暖白补光（`rot=0°`, 发光面朝 `-Y` 屏幕方向），配 `2× 100 Ω (C25076)` |
| `J_RADAR` | `HX PM1.27-1x5P T PH3.4-YQ` | `C46061714` | SMT | `1.27 mm` 立贴母座；正反 `X=0..32.6, Y=4.25..11.85` 保留无铜净空 |
| `P_RADAR` | `1271WR-5P` | `C7470099` | 手焊 | 卧式弯针，先焊到 `HLK-LD2410B-P` 后再平行插入 `J_RADAR` |
| `MOD_RADAR` | `HLK-LD2410B-P` | `C5183132` | 插装（不入 SMT） | 核对丝印 `5V/G/RX/TX/OUT` 方向，切勿反插 |
| `U_TOF` | `VL53L5CXV0GC/1` | `C3178303` | SMT | 配 `4.7 µF` (`AVDD`)、`0.1 µF` (`IOVDD`)、`4×47 kΩ` 上/下拉 |
| `U_PIR` | `S18-L262B-2` | `C2758472` | SMT | 贴片 `7×7×2.8 mm` PIR，`2.2–3.7 V`，`9.5 µA`（裸片仅 `3.6×3.6 mm` 平面窗，必须配菲涅尔透镜） |
| `LENS_PIR` | `SB-SF-01` / `SB-F-14` | 外购（淘宝/森霸） | 外壳装夹（不入 SMT） | 塑封/S18 专用 HDPE 菲涅尔透镜：`φ12.5 mm` 穹顶、`φ14.0 mm` 法兰、`f=6 mm`、`120°`、`5 m`（立创现货 TO-5 透镜内孔仅 `φ8.2 mm`，套不进 `7×7` 方形封装） |

## `24P FPC` 引脚定义（`J_FPC_H`, `B.Cu`, 开口朝南）

| `J_FPC_H` | 对应主板 `J_HINGE` | 信号 |
| :---: | :---: | :--- |
| `1`, `2` | `24`, `23` | `VBUS_BADGE` |
| `3` | `22` | `GND` |
| `4` | `21` | `FOLD_DP` |
| `5` | `20` | `GND` |
| `6` | `19` | `FOLD_DM` |
| `7` | `18` | `GND` |
| `8` | `17` | `VCC_5V_RADAR` |
| `9` | `16` | `GND` |
| `10` | `15` | `RADAR_OUT` |
| `11` | `14` | `RADAR_TX` |
| `12` | `13` | `RADAR_RX` |
| `13` | `12` | `PIR_OUT` |
| `14` | `11` | `VCC_3V3` |
| `15` | `10` | `I2C_SDA` |
| `16` | `9` | `I2C_SCL` |
| `17` | `8` | `TOF_INT` |
| `18` | `7` | `TOF_LPN` |
| `19` | `6` | `GND` |
| `20`, `21` | `5`, `4` | `VCC_SYS_IN` |
| `22` | `3` | `GND` |
| `23` | `2` | `LED_CW_K` |
| `24` | `1` | `LED_WW_K` |

## 产线交付物与 DRC

- DRC：**`0` errors / `31` warnings / `4` unconnected**（0 个信号断连，4 条仅为 `F.Cu` 不同优先级 `GND` 铺铜分区标记）。
- [Gerber_dock_sensor_hinge.zip](Gerber_dock_sensor_hinge.zip) · [dock_sensor_hinge.zip](dock_sensor_hinge.zip) · [EasyEDA Pro](../eda_pro/dock_sensor_hinge_EasyEDA_Pro_Import.zip)
- [BOM_SZLCSC_dock_sensor_hinge.csv](BOM_SZLCSC_dock_sensor_hinge.csv)（`13` 行 SMT + `3` 行外购/手焊/透镜）· [BOM_JLCSMT_dock_sensor_hinge.csv](BOM_JLCSMT_dock_sensor_hinge.csv) · [CPL_JLCSMT_dock_sensor_hinge.csv](CPL_JLCSMT_dock_sensor_hinge.csv)（`24` 颗）
- 交互式深色模式 BOM：[dock_sensor_hinge_ibom.html](dock_sensor_hinge_ibom.html)
