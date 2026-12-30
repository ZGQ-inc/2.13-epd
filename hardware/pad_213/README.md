# `pad_213` V5 — 超紧凑随身翻盖手柄（`74.0 × 54.0 mm` 4L `1.2 mm`）+ 通用转轴小板

V5 按最新需求完成全部硬件、结构与丝印升级，搭配 [`../pad_213_hinge/`](../pad_213_hinge/README.md)（原 `universal_hinge_pcb` V2）转轴小板（`0.80 mm` FR-4，保留整板 `52.0 × 10.5 mm`）：
- **单排 12 颗侧发光幻彩灯**：背面顶边改为无缝一字排开 **`12× SK6805SIDE-FRGBW-BW-P6` (`C7423108`)**，搭配全宽 `69.6 mm` 柔光导光条 `pad_213_rgb_lightbar.stl`。
- **`24°` 更陡喇叭楔背**：`3520BOXCF-2P1.25` 抬高倾斜至 **`24°`**（背脊高点 `Z=-18.8 mm`），在其下方开辟清晰隧道供 `10P 0.5 mm` FPC 排线直通转轴。
- **左移防遮挡麦克风 `MK1` (`ZTS6216`)**：移至正面左下靠边 `(19.8, 50.5)`，外壳同时预留正面/侧边拾音孔方案。
- **统一 `AFC24-S10FIA-00` (`C262680`)**：`J_FPC_M` 置于喇叭正下方 `(37.0, 21.8)`（`B.Cu`, 开口朝北），与 `2.13` 主体 `AFC24-S24FIA-00` 同系列、`L→R` 脚序与通用转轴小板 100% 一一对应。
- **补光灯外移与 V5 配套外壳**：`universal_hinge_pcb` V2 的 `2×CW + 2×WW` 已外移至边缘防光衰；新增卡扣式转轴小板盖 `pad_213_hinge_cover.stl`，全套 7 件 STL 100% 水密、**`12/12` 干涉检查 `= 0.000 mm³`**（含 `0°–180°` 全角度翻转）。

## 渲染与装配展示（100% 3D 元件模型 + `bare` 裸板）

| 主板正面 (`F.Cu`, `MK1` 左移) | 主板背面 (`B.Cu`, 单排 12 RGB) | 裸板背面 (`bare`, `AFC24-10P` 朝北) | 等轴测 (`ISO`, 齐边口) |
| :---: | :---: | :---: | :---: |
| <img src="renders/pad_213_top.png" width="210" alt="pad_213 Top"> | <img src="renders/pad_213_bottom.png" width="210" alt="pad_213 Bottom"> | <img src="renders/pad_213_bare_bottom.png" width="210" alt="pad_213 Bare Bottom"> | <img src="renders/pad_213_iso.png" width="210" alt="pad_213 ISO"> |

| 通用转轴小板正面 (`C3151751`+外移灯) | 通用转轴小板背面 (`AFC24-S10FIA-00`) | V5 成品外壳与 X-Ray（`24°` 楔背） | — |
| :---: | :---: | :---: | :---: |
| <img src="../pad_213_hinge/renders/universal_hinge_top.png" width="210" alt="pad_213_hinge Top"> | <img src="../pad_213_hinge/renders/universal_hinge_bottom.png" width="210" alt="pad_213_hinge Bottom"> | <img src="renders/pad_213_v5_enclosure_showcase.png" width="210" alt="pad_213 V5 Enclosure"> | — |

## V5 产线交付物与 DRC

- **统一全部 2P 连接器 (`J2` & `J_SPK` → `C41431902`)**：将原 `J2` (`C265007`) 与扬声器座 `J_SPK` (`C2845379` `HC-1.25-2PWT`) 全部更换为与 `2.13`/`3.98` 屏幕主体完全一致的 **`GT-A1002WRS-102SBT01`**（`SM02B-SRSS-TB` 卧贴，开口均朝左；`803450` 电池仓左移 `5 mm` 并新增 `J2` 避让槽，`J_SPK` 直接兼容现有 `4.4 mm` 腔体）。注意 `J2` 额定 **`1.0 A`**（固件需限 `SY6970` `ICHG ≤ 1.0 A`），组装 `3520BOXCF-2P1.25` 喇叭时需改压 JST SH1.0 2P 插头。
- **手柄主板 `epd_pad_213.kicad_pcb`**：DRC **`0` errors / `386` warnings / `2` unconnected**（仅剩 `J_FPC_M.7` 旁 1 处 `B.Cu` 细缝 GND 孤岛与 1 个可选调试串口输出测试点 **`DBG_TX`**：`U1.44 ↔ TP_DBG.9`；**`VCC_3V3` 全部 9 颗 `U1 VDD` 引脚、`SWDIO`/`SWCLK`/`USBFS`/`DBG_RX`、音频、TF、12× RGB、4× 状态灯、摇杆、按键矩阵、电源与 `J_FPC_M` 均 100% 连通且 `0` errors**）。
  - [Gerber_pad_213.zip](Gerber_pad_213.zip) · [epd_pad_213.zip](epd_pad_213.zip) · [EasyEDA Pro](../eda_pro/epd_pad_213_EasyEDA_Pro_Import.zip) · [BOM_JLCSMT_Pad_213.csv](BOM_JLCSMT_Pad_213.csv)（`55` 行 / `177` 颗 / `0` 缺失料号，`J2,J_SPK` 合并 `C41431902 ×2`）· [CPL_JLCSMT_Pad_213.csv](CPL_JLCSMT_Pad_213.csv)
- **配套转轴小板**：请统一使用 [`../pad_213_hinge/`](../pad_213_hinge/README.md)（**打样必选 `0.8 mm` 板厚**；旧 V4 小板已归档至 [`../old/pad_213_hinge_legacy/`](../old/pad_213_hinge_legacy/)）。
- **FPC 排线规格**：**同向（Type-A）`10P 0.5 mm` 间距、`0.30 mm` 厚**，推荐长度 `35–40 mm`。
- **注意**：`12× SK6805SIDE` 全白满功率约 `324 mA / 1.36 W @ 4.2 V`，建议固件对白光 PWM 限幅以兼顾舒适度与发热。
- 详细引脚与 `10P FPC` 脚序见 [`PINMAP_AND_BOM.md`](PINMAP_AND_BOM.md)。
