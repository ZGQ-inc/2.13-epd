# Hardware Abstraction Layer for 2.13-EPD V3 (pcb_213) MicroPython OS Demo
import binascii
import math
import struct
import time

import esp
import esp32
import network
from machine import I2C, Pin, PWM, SPI, bitstream

import epd2in13

# 硬件引脚（对齐 pcb_213 实际网表）
SW2_PIN = 2
SW3_PIN = 3
BZ_PIN = 4
NFC_GPO_PIN = 6
I2C_SDA_PIN = 8
I2C_SCL_PIN = 14
FLASH_CS_PIN = 15
EPD_DIN_PIN = 18
EPD_SCK_PIN = 19
SPI_MISO_PIN = 20
EPD_DC_PIN = 21
RGB_DIN_PIN = 22
AW_RSTN_PIN = 23

# I2C 地址表
ADDR_LTR = 0x29
ADDR_CHT = 0x44
ADDR_RTC = 0x51
ADDR_NFC = 0x55
ADDR_AW = 0x5B
ADDR_SEC = 0x60
ADDR_CW = 0x64
ADDR_SY = 0x6A
ADDR_QMI = 0x6B

# LiPo 开路电压 -> 估算 SOC（在 CW2217 未烧录专属电芯曲线时使用）
_OCV_LUT = (
    (4200, 100), (4150, 95), (4100, 89), (4020, 80), (3950, 72),
    (3880, 62), (3820, 50), (3770, 38), (3720, 24), (3660, 12),
    (3550, 5), (3300, 0),
)


def _v_to_soc(mv):
    if mv >= _OCV_LUT[0][0]:
        return 100
    if mv <= _OCV_LUT[-1][0]:
        return 0
    for i in range(len(_OCV_LUT) - 1):
        v0, s0 = _OCV_LUT[i]
        v1, s1 = _OCV_LUT[i + 1]
        if v1 <= mv <= v0:
            return int(round(s1 + (s0 - s1) * (mv - v1) / (v0 - v1)))
    return 0


def _bcd2int(b):
    return ((b >> 4) * 10) + (b & 0x0F)


def _int2bcd(v):
    return ((v // 10) << 4) | (v % 10)


class _AWOutPin:
    def __init__(self, hal, port_reg, state_key, bit):
        self.hal = hal
        self.reg = port_reg
        self.key = state_key
        self.mask = 1 << bit

    def value(self, v=None):
        cur = self.hal._aw_state[self.key]
        if v is None:
            return 1 if (cur & self.mask) else 0
        nxt = (cur | self.mask) if v else (cur & ~self.mask)
        if nxt != cur:
            self.hal._aw_state[self.key] = nxt
            self.hal._aw_write(self.reg, nxt)


class _AWBusyPin:
    def __init__(self, hal, bit, timeout_ms=8000):
        self.hal = hal
        self.mask = 1 << bit
        self.timeout_ms = timeout_ms
        self._busy_since = None
        self._low_streak = 0

    def value(self):
        # 墨水屏 ±20V 升压期间偶发 I2C 抖动，绝不能把 OSError 当成 BUSY=0 而提前断电截断刷新！
        try:
            reg = self.hal.i2c.readfrom_mem(ADDR_AW, 0x00, 1)[0]
            v = 1 if (reg & self.mask) else 0
        except OSError:
            v = 1
        now = time.ticks_ms()
        if v:
            self._low_streak = 0
            if self._busy_since is None:
                self._busy_since = now
            elif time.ticks_diff(now, self._busy_since) > self.timeout_ms:
                print("[EPD] BUSY timeout >%dms" % self.timeout_ms)
                self._busy_since = None
                return 0
            time.sleep_ms(8)
            return 1
        self._low_streak += 1
        if self._low_streak < 3:
            time.sleep_ms(6)
            return 1
        self._busy_since = None
        self._low_streak = 0
        return 0


class BadgeHAL:
    def __init__(self):
        self.muted = False
        self.invert = False
        self.auto_rotate = True
        self.swap_lr = False
        self.rotation = 1
        self.otg_on = False
        self.rgb_mode = 0  # 0=关,1=彩虹,2=青粉,3=暖白,4=蓝呼吸
        self.white_lvl = 0
        self.blue_lvl = 0
        self.chg_led_mode = 0  # 0=自动(充红/满绿), 1=强制绿(STAT_DIS=1), 2=关闭(P0_3=1)
        self._rgb_phase = 0
        self._last_rgb_ms = 0
        self._last_rot_ms = 0
        self._last_shake_ms = 0
        self._last_nfc_gpo = 1
        self.nfc_taps = 0
        self.boot_ms = time.ticks_ms()
        self._sim_t0 = self.boot_ms

        # 按键状态机
        self.sw2 = Pin(SW2_PIN, Pin.IN, Pin.PULL_UP)
        self.sw3 = Pin(SW3_PIN, Pin.IN, Pin.PULL_UP)
        self.nfc_gpo = Pin(NFC_GPO_PIN, Pin.IN, Pin.PULL_UP)
        self._btn_down_ms = {"L": 0, "R": 0}
        self._btn_long_sent = {"L": False, "R": False}
        self._both_consumed = False

        # I2C + AW9523B 初始化
        Pin(AW_RSTN_PIN, Pin.OUT, value=1)
        time.sleep_ms(30)
        self.i2c = I2C(0, scl=Pin(I2C_SCL_PIN), sda=Pin(I2C_SDA_PIN), freq=400000)
        self.devs = self.i2c.scan()
        self._aw_state = {"p0": 0x00, "p1": 0xF7}  # P1_3(OTG)=0, P1_5(RGB)=1, P1_6(EPD)=1, P1_0/1(LED)=1
        if ADDR_AW in self.devs:
            self.i2c.writeto_mem(ADDR_AW, 0x04, b"\x33")  # P0_0,1,4,5 输入; P0_2(MOT), P0_3(CHG_LED_OFF) 输出
            self.i2c.writeto_mem(ADDR_AW, 0x05, b"\x00")  # P1 全输出
            self.i2c.writeto_mem(ADDR_AW, 0x11, b"\x13")  # GCR: P0 推挽 + ISEL=11 (Imax≈9.2mA, 无串联限流电阻保护白蓝灯)
            self._aw_write(0x20, 0x00)  # DIM0 (P1_0 白灯 LED4) 预清零防切模式闪亮
            self._aw_write(0x21, 0x00)  # DIM1 (P1_1 蓝灯 LED5) 预清零
            self.i2c.writeto_mem(ADDR_AW, 0x13, b"\xFC")  # P1_0/P1_1 恒流 LED 模式; P1_2..7 保持 GPIO 模式
            self._aw_write(0x02, self._aw_state["p0"])
            self._aw_write(0x03, self._aw_state["p1"])

        # 唤醒 CW2217 与初始化 QMI8658A / LTR-303
        if ADDR_CW in self.devs:
            try:
                self.i2c.writeto_mem(ADDR_CW, 0x08, b"\x00")
            except OSError:
                pass
        if ADDR_QMI in self.devs:
            try:
                self.i2c.writeto_mem(ADDR_QMI, 0x02, b"\x40")  # ADDR_AI=1
                self.i2c.writeto_mem(ADDR_QMI, 0x03, b"\x15")  # 4g, 250Hz
                self.i2c.writeto_mem(ADDR_QMI, 0x04, b"\x55")  # 512dps, 250Hz
                self.i2c.writeto_mem(ADDR_QMI, 0x08, b"\x03")  # accel + gyro on
            except OSError:
                pass
        if ADDR_LTR in self.devs:
            try:
                self.i2c.writeto_mem(ADDR_LTR, 0x80, b"\x01")  # active, 1x gain
            except OSError:
                pass

        # 蜂鸣器 & RGB & 共享 SPI Flash
        self.bz_pwm = PWM(Pin(BZ_PIN))
        self.bz_pwm.duty(0)
        self.flash_cs = Pin(FLASH_CS_PIN, Pin.OUT, value=1)
        self.dc_pin = Pin(EPD_DC_PIN, Pin.OUT, value=0)
        # WS2812B-1313-V6 官方手册时序: T0H=220~380ns, T1H/T0L/T1L=580~1000ns, 周期>=1.25us, RES>280us
        # MicroPython 默认 neopixel (400,850,800,450) 超出 T0H 上限与 T1L 下限，改用 bitstream 精确发波
        self.rgb_pin = Pin(RGB_DIN_PIN, Pin.OUT, value=0)
        self.rgb_timing = (300, 950, 800, 650)
        self.flash_info = self.read_flash_info()

        # 共享 SPI（按需给墨水屏上电，空闲时 Q4 高边 P-MOS 彻底关断 VCC_EPD -> 0uA）
        self.spi = SPI(1, baudrate=10000000, polarity=0, phase=0,
                       sck=Pin(EPD_SCK_PIN), mosi=Pin(EPD_DIN_PIN), miso=Pin(SPI_MISO_PIN))
        self._epd_powered = False
        self._cached_prev = None
        # 切换为默认"solder"面板；若实测自定义 LUT 有残留，设 self.force_otp = True 可切纯原厂波形
        self.force_otp = False
        self.epd = None
        self._init_epd_obj()
        self.partial_count = 0

        # 检查 RTC 是否有效，未校时时置默认展示时间 2026-12-30 23:15:00
        rt = self.read_rtc()
        if rt["vl"] or rt["year"] < 2025:
            self.set_rtc(2026, 12, 30, 3, 23, 15, 0)

    def _init_epd_obj(self):
        # 仅在首次创建对象时上电初始化，随后立即断电待机；默认使用稳定的原厂 OTP 或快刷
        self.epd_power(True)
        try:
            self.epd = epd2in13.EPD_2in13(
                self.spi,
                _AWOutPin(self, 0x03, "p1", 2),
                self.dc_pin,
                _AWOutPin(self, 0x03, "p1", 4),
                _AWBusyPin(self, 4),
                rotation=self.rotation,
                panel="zif",
            )
            self.epd.sleep()
        finally:
            self.epd_power(False)

    def _aw_read(self, reg):
        try:
            return self.i2c.readfrom_mem(ADDR_AW, reg, 1)[0]
        except OSError:
            return 0

    def _aw_write(self, reg, val):
        try:
            self.i2c.writeto_mem(ADDR_AW, reg, bytes([val & 0xFF]))
        except OSError:
            pass

    def epd_power(self, on):
        p1 = self._aw_state["p1"]
        nxt = (p1 & ~(1 << 6)) if on else (p1 | (1 << 6))
        if nxt != p1 or on != self._epd_powered:
            self._aw_state["p1"] = nxt
            self._aw_write(0x03, nxt)
            self._epd_powered = on
            if on:
                time.sleep_ms(20)

    def refresh(self, mode="full_1"):
        """按需上电刷新：仅刷新期间开启 VCC_EPD，刷新结束立刻 sleep() 并切断 Q4 供电（0uA）。"""
        self.flash_cs.value(1)
        if self.force_otp:
            mode = "otp"
        elif mode == "partial" and (self.partial_count >= 10 or self._cached_prev is None):
            mode = "full_1"
        self.epd_power(True)
        try:
            self.epd.init_hw()
            if self._cached_prev is not None:
                self.epd._prev_buf[:] = self._cached_prev
                self.epd._has_frame = True
            if mode == "otp":
                # 原厂 OTP 波形保底清残影（黑底/开场过渡后必用，彻底无叠影）
                self.epd.display(mode="otp")
                self.partial_count = 0
            elif mode == "full_2":
                self.epd.display_full_2()
                self.partial_count = 0
            elif mode == "full_1":
                self.epd.display_full_1()
                self.partial_count = 0
            elif mode == "partial":
                # 必须先 power_on() (0xC0) 稳定 ±15V 升压，再走 0x0C 差分刷新，否则冷启 0xCF 会丢失 WB 写黑！
                self.epd._write_ram(0x26, self._cached_prev)
                self.epd.display_partial(keep_power=True, auto_clear=False)
                self.epd.power_off()
                self.partial_count += 1
            elif mode == "partial_invert":
                self.epd._write_ram(0x26, self._cached_prev)
                self.epd.display_partial_invert(keep_power=False)
                self.partial_count += 1
            else:
                self.epd.display(mode=mode)
                self.partial_count = 0
            # 缓存当前帧供下次局刷使用（仅 2.7KB）
            if self._cached_prev is None:
                self._cached_prev = bytearray(self.epd._prev_buf)
            else:
                self._cached_prev[:] = self.epd._prev_buf
            self.epd.sleep()
        finally:
            self.epd_power(False)

    def clear_fb(self, bg=None):
        c = (1 if self.invert else 0) if bg is None else bg
        self.epd.fill(c)
        return 0 if c else 1  # 返回前景色

    # ===== 声光触感外设 =====
    def tone(self, freq, ms, duty=300):
        if self.muted or freq <= 0:
            time.sleep_ms(ms)
            return
        try:
            self.bz_pwm.freq(int(freq))
            self.bz_pwm.duty(duty)
            time.sleep_ms(ms)
        finally:
            self.bz_pwm.duty(0)

    def sfx(self, kind="click"):
        if self.muted:
            return
        if kind == "click":
            self.tone(2000, 14, 260)
        elif kind == "ok":
            self.tone(1600, 30, 300)
        elif kind == "back":
            self.tone(1100, 30, 280)
        elif kind == "home":
            self.tone(1318, 28, 280)
            self.tone(1760, 42, 300)
        elif kind == "win":
            for fq, dm in ((523, 55), (659, 55), (784, 55), (1046, 120)):
                self.tone(fq, dm, 320)
        elif kind == "shake":
            self.tone(880, 26, 260)
        elif kind == "boot":
            self.tone(784, 45, 280)
            self.tone(1175, 70, 300)

    def vibrate(self, ms=45, level=2):
        """level: 1=弱短脉冲, 2=中脉冲, 3=强脉冲, 4=心跳, 5=双震（全程纯直流驱动，避免 PWM 滋滋异响）。"""
        if ADDR_AW not in self.devs:
            return
        p0_on = self._aw_state["p0"] | (1 << 2)
        p0_off = self._aw_state["p0"] & ~(1 << 2)
        if level == 4:
            for d in (55, 85):
                self._aw_write(0x02, p0_on); time.sleep_ms(d)
                self._aw_write(0x02, p0_off); time.sleep_ms(65)
        elif level == 5:
            for _ in range(2):
                self._aw_write(0x02, p0_on); time.sleep_ms(45)
                self._aw_write(0x02, p0_off); time.sleep_ms(55)
        else:
            dur = 25 if level == 1 else (50 if level == 2 else max(80, ms))
            self._aw_write(0x02, p0_on)
            time.sleep_ms(dur)
            self._aw_write(0x02, p0_off)
        self._aw_state["p0"] = p0_off

    def _vibe_pwm(self, ms, level):
        self.vibrate(ms, level)

    def _write_ws2812(self, r, g, b):
        self.rgb_pin.value(0)
        time.sleep_us(400)  # >280us 复位帧
        bitstream(self.rgb_pin, 0, self.rgb_timing, bytes((g & 0xFF, r & 0xFF, b & 0xFF)))
        self.rgb_pin.value(0)
        time.sleep_us(400)

    def set_rgb(self, r, g, b):
        if ADDR_AW not in self.devs:
            return
        on = (r > 0 or g > 0 or b > 0)
        p1 = self._aw_state["p1"]
        nxt = (p1 & ~(1 << 5)) if on else (p1 | (1 << 5))
        powered_up = (nxt != p1) and on
        if on:
            if nxt != p1:
                self._aw_state["p1"] = nxt
                self._aw_write(0x03, nxt)
            if powered_up:
                time.sleep_ms(8)  # 等 Q2 与 C34(0.1uF) 供电稳定
            self._write_ws2812(r, g, b)
            if powered_up:
                self._write_ws2812(r, g, b)
        else:
            if not (p1 & (1 << 5)):
                self._write_ws2812(0, 0, 0)
            self.rgb_pin.value(0)  # 断电前拉低 DIN 防止经 ESD 钳位二极管倒灌
            if nxt != p1:
                self._aw_state["p1"] = nxt
                self._aw_write(0x03, nxt)

    def set_aux_leds(self, white_on=None, blue_on=None):
        """AW9523B 恒流 LED 模式独立控制白灯(LED4, DIM0=0x20)与蓝灯(LED5, DIM1=0x21)，支持 bool 或 0..255。"""
        if ADDR_AW not in self.devs:
            return
        if white_on is not None:
            wl = (180 if white_on else 0) if isinstance(white_on, bool) else max(0, min(255, int(white_on)))
            if wl != self.white_lvl:
                self.white_lvl = wl
                self._aw_write(0x20, wl)
        if blue_on is not None:
            bl = (180 if blue_on else 0) if isinstance(blue_on, bool) else max(0, min(255, int(blue_on)))
            if bl != self.blue_lvl:
                self.blue_lvl = bl
                self._aw_write(0x21, bl)

    def set_chg_led_mode(self, mode):
        """控制背面 LED2(红)/LED3(绿)：0=自动(充红/满绿), 1=强制绿灯(STAT_DIS=1), 2=关闭(P0_3=1)；仅插 USB 5V 时有电。"""
        mode = mode % 3
        self.chg_led_mode = mode
        if ADDR_AW in self.devs:
            p0 = self._aw_state["p0"]
            nxt = (p0 | (1 << 3)) if mode == 2 else (p0 & ~(1 << 3))
            if nxt != p0:
                self._aw_state["p0"] = nxt
                self._aw_write(0x02, nxt)
        if ADDR_SY in self.devs:
            try:
                r07 = self.i2c.readfrom_mem(ADDR_SY, 0x07, 1)[0]
                nxt07 = (r07 | 0x40) if mode == 1 else (r07 & ~0x40)
                if nxt07 != r07:
                    self.i2c.writeto_mem(ADDR_SY, 0x07, bytes([nxt07]))
            except OSError:
                pass

    def flash_rgb(self, r, g, b, ms=120):
        self.set_rgb(r, g, b)
        time.sleep_ms(ms)
        if self.rgb_mode == 0:
            self.set_rgb(0, 0, 0)

    def tick_rgb(self):
        now = time.ticks_ms()
        if time.ticks_diff(now, self._last_rgb_ms) < 80:
            return
        self._last_rgb_ms = now
        self._rgb_phase = (self._rgb_phase + 8) & 0xFF
        m = self.rgb_mode
        if m == 0:
            # 不在此处覆盖 aux_leds，避免冲掉声光外设页单独开启的双灯！
            return
        if m == 1:  # 彩虹呼吸
            p = self._rgb_phase
            if p < 85:
                r, g, b = 255 - p * 3, p * 3, 0
            elif p < 170:
                p -= 85
                r, g, b = 0, 255 - p * 3, p * 3
            else:
                p -= 170
                r, g, b = p * 3, 0, 255 - p * 3
            self.set_rgb(r >> 2, g >> 2, b >> 2)
        elif m == 2:  # 赛博青粉
            k = (math.sin(self._rgb_phase * 0.049) + 1.0) * 0.5
            self.set_rgb(int(72 * k), int(56 * (1.0 - k)), 76)
        elif m == 3:  # 暖白常亮
            self.set_rgb(64, 44, 20)
        elif m == 4:  # 蓝灯呼吸
            k = (math.sin(self._rgb_phase * 0.049) + 1.0) * 0.5
            self.set_rgb(0, int(24 * k), int(84 * k))

    def set_otg(self, on):
        p1 = self._aw_state["p1"]
        if on:
            p1 |= (1 << 3)
        else:
            p1 &= ~(1 << 3)
        self._aw_state["p1"] = p1
        self._aw_write(0x03, p1)
        if ADDR_SY in self.devs:
            try:
                r03 = self.i2c.readfrom_mem(ADDR_SY, 0x03, 1)[0]
                r03 = (r03 | 0x20) if on else (r03 & ~0x20)
                self.i2c.writeto_mem(ADDR_SY, 0x03, bytes([r03]))
            except OSError:
                pass
        self.otg_on = on

    # ===== 按键与姿态 =====
    def _raw_lr(self):
        # 实拍 rot=1（屏朝上、排线在左、Type-C 在下、U7/LED1 在右）：SW2 在左，SW3 在右；翻转 180° (rot=3) 时对调
        s2 = self.sw2.value() == 0
        s3 = self.sw3.value() == 0
        flipped = (self.rotation == 3) ^ self.swap_lr
        if flipped:
            return s3, s2
        return s2, s3

    def poll_event(self):
        now = time.ticks_ms()
        # NFC_GPO 下降沿检测（手机碰一碰）
        gpo = self.nfc_gpo.value()
        if self._last_nfc_gpo == 1 and gpo == 0:
            self._last_nfc_gpo = gpo
            self.nfc_taps += 1
            return "NFC"
        self._last_nfc_gpo = gpo

        # 按键状态机：短左=L，短右=R，长右=OK，长左=BACK，双按=HOME
        left, right = self._raw_lr()
        if left and right:
            if not self._both_consumed:
                self._both_consumed = True
                self._btn_long_sent["L"] = True
                self._btn_long_sent["R"] = True
                self.sfx("home")
                self.vibrate(40, 2)
                return "HOME"
            return None
        if not left and not right:
            self._both_consumed = False

        for side, pressed in (("L", left), ("R", right)):
            if pressed:
                if self._btn_down_ms[side] == 0:
                    self._btn_down_ms[side] = now
                    self._btn_long_sent[side] = False
                elif (not self._btn_long_sent[side]) and time.ticks_diff(now, self._btn_down_ms[side]) >= 520:
                    self._btn_long_sent[side] = True
                    ev = "OK" if side == "R" else "BACK"
                    self.sfx("ok" if ev == "OK" else "back")
                    self.vibrate(32, 2)
                    return ev
            else:
                if self._btn_down_ms[side] != 0:
                    held = time.ticks_diff(now, self._btn_down_ms[side])
                    was_long = self._btn_long_sent[side]
                    self._btn_down_ms[side] = 0
                    self._btn_long_sent[side] = False
                    if (not was_long) and (not self._both_consumed) and held >= 25:
                        # 短按只发一声清脆提示音，不再叠弱 PWM 马达杂音
                        self.sfx("click")
                        return side

        # 自动旋转与摇一摇检测（每 220ms 采样一次，防抖）
        if ADDR_QMI in self.devs and time.ticks_diff(now, self._last_rot_ms) >= 180:
            self._last_rot_ms = now
            imu = self.read_imu()
            if imu["ok"]:
                mag = imu["mag"]
                if mag > 1.85 and time.ticks_diff(now, self._last_shake_ms) > 900:
                    self._last_shake_ms = now
                    self.sfx("shake")
                    self.vibrate(55, 3)
                    return "SHAKE"
                if self.auto_rotate:
                    # 实测 Type-C 在下 (rot=1) 与 Type-C 在上 (rot=3) 对应 ax 正负翻转（保留迟滞防抖）
                    ax = imu["ax"]
                    if ax > 0.58 and self.rotation != 3:
                        self.rotation = 3
                        self.epd.set_rotation(3)
                        self.sfx("click")
                        return "ROTATE"
                    elif ax < -0.58 and self.rotation != 1:
                        self.rotation = 1
                        self.epd.set_rotation(1)
                        self.sfx("click")
                        return "ROTATE"
        return None

    # ===== 传感器与电源 =====
    def read_imu(self):
        if ADDR_QMI not in self.devs:
            return {"ok": False, "ax": 0.0, "ay": 0.0, "az": -1.0, "gx": 0.0, "gy": 0.0, "gz": 0.0, "mag": 1.0, "temp": 0.0, "roll": 0.0, "pitch": 0.0}
        try:
            raw = self.i2c.readfrom_mem(ADDR_QMI, 0x33, 14)
            tr, ax, ay, az, gx, gy, gz = struct.unpack("<hhhhhhh", raw)
            axg, ayg, azg = ax / 8192.0, ay / 8192.0, az / 8192.0
            mag = (axg * axg + ayg * ayg + azg * azg) ** 0.5
            roll = math.degrees(math.atan2(ayg, -azg)) if (ayg or azg) else 0.0
            pitch = math.degrees(math.atan2(-axg, (ayg * ayg + azg * azg) ** 0.5))
            return {
                "ok": True, "ax": axg, "ay": ayg, "az": azg,
                "gx": gx / 64.0, "gy": gy / 64.0, "gz": gz / 64.0,
                "mag": mag, "temp": tr / 256.0, "roll": roll, "pitch": pitch,
            }
        except OSError:
            return {"ok": False, "ax": 0.0, "ay": 0.0, "az": -1.0, "gx": 0.0, "gy": 0.0, "gz": 0.0, "mag": 1.0, "temp": 0.0, "roll": 0.0, "pitch": 0.0}

    def read_light(self):
        if ADDR_LTR not in self.devs:
            return {"ok": False, "ch0": 0, "ch1": 0, "lux": 0}
        try:
            ch1 = self.i2c.readfrom_mem(ADDR_LTR, 0x88, 2)
            ch0 = self.i2c.readfrom_mem(ADDR_LTR, 0x8A, 2)
            c0 = ch0[0] | (ch0[1] << 8)
            c1 = ch1[0] | (ch1[1] << 8)
            if c0 == 0:
                lux = 0
            else:
                ratio = c1 / (c0 + c1)
                if ratio < 0.45:
                    lux = (1.7743 * c0 + 1.1059 * c1)
                elif ratio < 0.64:
                    lux = (4.2785 * c0 - 1.9548 * c1)
                elif ratio < 0.85:
                    lux = (0.5926 * c0 + 0.1185 * c1)
                else:
                    lux = max(0.0, c0 * 0.25)
            return {"ok": True, "ch0": c0, "ch1": c1, "lux": int(round(lux))}
        except OSError:
            return {"ok": False, "ch0": 0, "ch1": 0, "lux": 0}

    def read_env(self):
        # CHT40MEMS 暂由平滑环境曲线提供，待新版 PCB 回板直接切换 0x44
        t_s = time.ticks_diff(time.ticks_ms(), self._sim_t0) / 1000.0
        temp = 23.6 + 0.4 * math.sin(t_s * 0.07)
        rh = 52.0 + 2.2 * math.cos(t_s * 0.05)
        return {"temp": round(temp, 1), "rh": int(round(rh))}

    def read_power(self):
        out = {
            "vbus": 0, "vsys": 0, "vbat": 0, "ichg": 0, "ts": 0.0,
            "pg": False, "chrg_stat": 0, "ntc_f": 0,
            "cw_v": 0, "cw_soc": 0, "cw_temp": 0.0, "charging": False,
        }
        if ADDR_SY in self.devs:
            try:
                # 非阻塞读取：先读上一轮 ADC 结果，再启动下一轮转换，避免按键卡顿
                sy = self.i2c.readfrom_mem(ADDR_SY, 0x00, 0x15)
                if (sy[0x02] & 0x80) == 0:
                    self.i2c.writeto_mem(ADDR_SY, 0x02, bytes([sy[0x02] | 0x80]))
                out["vbus"] = 2600 + (sy[0x11] & 0x7F) * 100
                out["vsys"] = 2304 + (sy[0x0F] & 0x7F) * 20
                out["vbat"] = 2304 + (sy[0x0E] & 0x7F) * 20
                out["ichg"] = (sy[0x12] & 0x7F) * 50
                out["ts"] = 21.0 + (sy[0x10] & 0x7F) * 0.465
                out["pg"] = bool((sy[0x0B] >> 2) & 1)
                out["chrg_stat"] = (sy[0x0B] >> 3) & 3
                out["ntc_f"] = sy[0x0C] & 7
                out["charging"] = out["pg"] and (out["chrg_stat"] in (1, 2))
            except OSError:
                pass
        if ADDR_CW in self.devs:
            try:
                r = self.i2c.readfrom_mem(ADDR_CW, 0x00, 10)
                mv = int(round(((r[2] << 8) | r[3]) * 0.3125))
                soc_raw = r[4] + r[5] / 256.0
                out["cw_v"] = mv
                out["cw_temp"] = -40.0 + r[6] / 2.0
                if 0.0 <= soc_raw <= 100.0:
                    out["cw_soc"] = int(round(soc_raw))
                else:
                    out["cw_soc"] = _v_to_soc(mv if mv > 2500 else out["vbat"])
            except OSError:
                pass
        if out["cw_soc"] == 0 and out["vbat"] > 3000:
            out["cw_soc"] = _v_to_soc(out["vbat"])
        return out

    def read_rtc(self):
        if ADDR_RTC not in self.devs:
            return {"year": 2026, "month": 12, "day": 30, "wday": 3, "hour": 23, "minute": 15, "second": 0, "vl": 1}
        try:
            r = self.i2c.readfrom_mem(ADDR_RTC, 0x02, 7)
            return {
                "vl": (r[0] >> 7) & 1,
                "second": _bcd2int(r[0] & 0x7F),
                "minute": _bcd2int(r[1] & 0x7F),
                "hour": _bcd2int(r[2] & 0x3F),
                "day": _bcd2int(r[3] & 0x3F),
                "wday": r[4] & 0x07,
                "month": _bcd2int(r[5] & 0x1F),
                "year": 2000 + _bcd2int(r[6]),
            }
        except OSError:
            return {"year": 2026, "month": 12, "day": 30, "wday": 3, "hour": 23, "minute": 15, "second": 0, "vl": 1}

    def set_rtc(self, year, month, day, wday, hour, minute, second):
        if ADDR_RTC not in self.devs:
            return
        buf = bytes([
            _int2bcd(second), _int2bcd(minute), _int2bcd(hour),
            _int2bcd(day), wday & 7, _int2bcd(month), _int2bcd(year % 100),
        ])
        try:
            self.i2c.writeto_mem(ADDR_RTC, 0x02, buf)
        except OSError:
            pass

    def write_nfc_url(self, url="github.com/ZGQ-inc/2.13-epd"):
        """写入 NFC Forum Type-2 NDEF URI 记录到 NT3H2111 用户块 0x01..0x03。"""
        if ADDR_NFC not in self.devs:
            return False
        ub = url.encode("ascii")
        # 0x04 = "https://" prefix
        ndef = bytes([0xD1, 0x01, len(ub) + 1, 0x55, 0x04]) + ub
        tlv = bytes([0x03, len(ndef)]) + ndef + b"\xFE"
        # 对齐 16B 块
        while len(tlv) % 16 != 0:
            tlv += b"\x00"
        try:
            # 确保 CC 块有效 (0xE1 0x10 0x6D 0x00)
            for bi in range(len(tlv) // 16):
                blk = bytes([0x01 + bi]) + tlv[bi * 16:(bi + 1) * 16]
                self.i2c.writeto(ADDR_NFC, blk)
                time.sleep_ms(12)
            return True
        except OSError:
            return False

    def read_nfc_uid(self):
        if ADDR_NFC not in self.devs:
            return "NO NFC"
        try:
            self.i2c.writeto(ADDR_NFC, b"\x00")
            time.sleep_ms(2)
            b0 = self.i2c.readfrom(ADDR_NFC, 16)
            return ":".join("%02X" % x for x in b0[:7])
        except OSError:
            return "ERR"

    def read_flash_info(self):
        self.epd_power(False) if hasattr(self, "_epd_powered") and self._epd_powered else None
        spi = SPI(1, baudrate=20000000, polarity=0, phase=0,
                  sck=Pin(EPD_SCK_PIN), mosi=Pin(EPD_DIN_PIN), miso=Pin(SPI_MISO_PIN))
        try:
            self.flash_cs.value(0)
            spi.write(b"\x9F")
            jedec = spi.read(3)
            self.flash_cs.value(1)
            self.flash_cs.value(0)
            spi.write(b"\x4B\x00\x00\x00\x00")
            uid = spi.read(8)
            self.flash_cs.value(1)
            return {
                "jedec": jedec.hex(),
                "ok": jedec == b"\xEF\x40\x18",
                "uid": binascii.hexlify(uid).decode(),
                "int_mb": esp.flash_size() // (1024 * 1024),
            }
        finally:
            self.flash_cs.value(1)
            spi.deinit()

    def scan_wifi(self):
        try:
            w = network.WLAN(network.STA_IF)
            was = w.active()
            w.active(True)
            aps = w.scan()
            if not was:
                w.active(False)
            aps.sort(key=lambda a: -a[3])
            return [(a[0].decode("utf-8", "replace") or "<hidden>", a[3]) for a in aps[:5]]
        except Exception:
            return []

    def die_temp(self):
        try:
            return esp32.mcu_temperature()
        except Exception:
            return 0

    def uptime_s(self):
        return time.ticks_diff(time.ticks_ms(), self.boot_ms) // 1000
