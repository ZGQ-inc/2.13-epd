# 2.13英寸墨水屏通用驱动（支持 "zif": HINK-E0213A07-A1 / "solder": HINK-E0213A41-FPC）
# By ZGQ Inc.
# https://t.me/ZGQinc

import framebuf
import time

_PHYS_W = 104
_PHYS_H = 212
_VALID_PANELS = ("zif", "solder")

# 4 种标准刷新模式（仿成熟墨水屏产品：全刷1次 / 全刷2次 / 局部反色刷新 / 局部刷新）
MODE_FULL_1 = "full_1"                  # 全刷 1 次（单周期 AC 快刷：zif ~0.82s / solder ~0.90s）
MODE_FULL_2 = "full_2"                  # 全刷 2 次（双周期 AC 强力清残影：zif ~1.44s / solder ~1.58s）
MODE_PARTIAL_INVERT = "partial_invert"  # 局部反色刷新（仅目标区域先反色再落墨，区域外严格 0V 不闪）
MODE_PARTIAL = "partial"                # 局部刷新（纯差分无闪：zif ~0.35s / solder ~0.46s 热态）
MODE_OTP = "otp"                        # 原厂波形保底（供深度洗屏或对比）

_MODE_ALIASES = {
    "full_1": MODE_FULL_1, "full1": MODE_FULL_1, "full": MODE_FULL_1, "fast": MODE_FULL_1, "1": MODE_FULL_1,
    "full_2": MODE_FULL_2, "full2": MODE_FULL_2, "clear": MODE_FULL_2, "2": MODE_FULL_2,
    "partial_invert": MODE_PARTIAL_INVERT, "partial_inv": MODE_PARTIAL_INVERT,
    "local_invert": MODE_PARTIAL_INVERT, "invert": MODE_PARTIAL_INVERT, "3": MODE_PARTIAL_INVERT,
    "partial": MODE_PARTIAL, "4": MODE_PARTIAL,
    "otp": MODE_OTP,
}

# HINK-E0213A07-A1 (ZIF, SSD1675A 70B) 外部全刷/快刷/双周期清屏/局刷波形表
_ZIF_VOLT_CFG = (0x15, 0x41, 0xA8, 0x32)  # 0x03 (VGH), 0x04 (VSH1/VSH2/VSL)
_LUT_ZIF_FULL = bytearray([
    0x80, 0x60, 0x40, 0x00, 0x00, 0x00, 0x00,
    0x10, 0x60, 0x20, 0x00, 0x00, 0x00, 0x00,
    0x80, 0x60, 0x40, 0x00, 0x00, 0x00, 0x00,
    0x10, 0x60, 0x20, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x03, 0x03, 0x00, 0x00, 0x02,
    0x09, 0x09, 0x00, 0x00, 0x02,
    0x03, 0x03, 0x00, 0x00, 0x02,
    0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00,
    0x15, 0x41, 0xA8, 0x32, 0x30, 0x0A,
])

# ZIF (SSD1675A 70B, 93.9Hz: 0x3A=0x1A, 0x3B=0x08) 快刷全刷表（~820ms）
_LUT_ZIF_FAST = bytearray(70)
_LUT_ZIF_FAST[0]  = 0x80; _LUT_ZIF_FAST[1]  = 0x40  # BB: W -> B
_LUT_ZIF_FAST[7]  = 0x40; _LUT_ZIF_FAST[8]  = 0x80  # BW: B -> W
_LUT_ZIF_FAST[14] = 0x80; _LUT_ZIF_FAST[15] = 0x40  # WB: W -> B
_LUT_ZIF_FAST[21] = 0x40; _LUT_ZIF_FAST[22] = 0x80  # WW: B -> W
_LUT_ZIF_FAST[35] = 25;   _LUT_ZIF_FAST[36] = 2
_LUT_ZIF_FAST[40] = 32;   _LUT_ZIF_FAST[41] = 2

# ZIF (SSD1675A 70B, 93.9Hz) 双周期 AC 抗残影清屏表（~1.47s）
_LUT_ZIF_CLEAR = bytearray(70)
_LUT_ZIF_CLEAR[0:4]   = b"\x80\x40\x80\x40"
_LUT_ZIF_CLEAR[7:11]  = b"\x40\x80\x40\x80"
_LUT_ZIF_CLEAR[14:18] = b"\x80\x40\x80\x40"
_LUT_ZIF_CLEAR[21:25] = b"\x40\x80\x40\x80"
_LUT_ZIF_CLEAR[35] = 26; _LUT_ZIF_CLEAR[36] = 2
_LUT_ZIF_CLEAR[40] = 26; _LUT_ZIF_CLEAR[41] = 2
_LUT_ZIF_CLEAR[45] = 26; _LUT_ZIF_CLEAR[46] = 2
_LUT_ZIF_CLEAR[50] = 36; _LUT_ZIF_CLEAR[51] = 2

# ZIF (SSD1675A 70B, 93.9Hz) 差分局刷表（250ms 实测清晰档 + BW 补白 5 帧防发灰）
_LUT_ZIF_PARTIAL = bytearray(70)
_LUT_ZIF_PARTIAL[7]  = 0x80; _LUT_ZIF_PARTIAL[8]  = 0x80  # BW: VSL 主擦 + 补白
_LUT_ZIF_PARTIAL[14] = 0x40; _LUT_ZIF_PARTIAL[15] = 0x00  # WB: VSH1 主写
_LUT_ZIF_PARTIAL[35] = 25;   _LUT_ZIF_PARTIAL[36] = 1
_LUT_ZIF_PARTIAL[40] = 5;    _LUT_ZIF_PARTIAL[41] = 1

# HINK-E0213A41-FPC (SOLDER, SSD1675B 100B) 定制快刷全刷表（100Hz: 0x3A=0x1A, 0x3B=0x08，实测 ~890ms）
_LUT_SOLDER_FAST = bytearray(100)
_LUT_SOLDER_FAST[0] = 0x80; _LUT_SOLDER_FAST[1] = 0x40    # BB (0->0): W -> B
_LUT_SOLDER_FAST[10] = 0x40; _LUT_SOLDER_FAST[11] = 0x80  # BW (0->1): B -> W
_LUT_SOLDER_FAST[20] = 0x80; _LUT_SOLDER_FAST[21] = 0x40  # WB (1->0): W -> B
_LUT_SOLDER_FAST[30] = 0x40; _LUT_SOLDER_FAST[31] = 0x80  # WW (1->1): B -> W
_LUT_SOLDER_FAST[50] = 25; _LUT_SOLDER_FAST[51] = 3       # G0: 反转清残影 + 短休止
_LUT_SOLDER_FAST[55] = 35; _LUT_SOLDER_FAST[56] = 2       # G1: 写入目标 + 短休止

# HINK-E0213A41-FPC (SOLDER, SSD1675B 100B) 双周期 AC 抗残影清屏表（100Hz，完整 2 轮黑白反转，实测 ~1.57s）
_LUT_SOLDER_CLEAR = bytearray(100)
# 目标黑 (BB/WB): W -> B -> W -> B；目标白 (BW/WW): B -> W -> B -> W
_LUT_SOLDER_CLEAR[0:4]   = b"\x80\x40\x80\x40"
_LUT_SOLDER_CLEAR[10:14] = b"\x40\x80\x40\x80"
_LUT_SOLDER_CLEAR[20:24] = b"\x80\x40\x80\x40"
_LUT_SOLDER_CLEAR[30:34] = b"\x40\x80\x40\x80"
_LUT_SOLDER_CLEAR[50] = 28; _LUT_SOLDER_CLEAR[51] = 2
_LUT_SOLDER_CLEAR[55] = 28; _LUT_SOLDER_CLEAR[56] = 2
_LUT_SOLDER_CLEAR[60] = 28; _LUT_SOLDER_CLEAR[61] = 2
_LUT_SOLDER_CLEAR[65] = 40; _LUT_SOLDER_CLEAR[66] = 2

# HINK-E0213A41-FPC (SOLDER, SSD1675B 100B) 差分局刷表（100Hz，非对称擦除补偿防发灰，热态实测 ~457ms）
_LUT_SOLDER_PARTIAL = bytearray(100)
_LUT_SOLDER_PARTIAL[10] = 0x80; _LUT_SOLDER_PARTIAL[11] = 0x80  # BW (0->1): VSL 主擦 + 补白消除残灰
_LUT_SOLDER_PARTIAL[20] = 0x40; _LUT_SOLDER_PARTIAL[21] = 0x00  # WB (1->0): VSH1 主写，G1 保持 0V 防过驱
_LUT_SOLDER_PARTIAL[50] = 34;   _LUT_SOLDER_PARTIAL[51] = 2     # G0: 34 帧主驱动 + 2 帧休止
_LUT_SOLDER_PARTIAL[55] = 6;    _LUT_SOLDER_PARTIAL[56] = 2     # G1: 仅 BW 再补 6 帧白，净白更彻底


@micropython.viper
def _pack_rot0(src: ptr8, dst: ptr8, pw: int, ph: int):
    n: int = ((pw + 7) >> 3) * ph
    for i in range(n):
        dst[i] = src[i] ^ 0xFF


@micropython.viper
def _pack_rot1(src: ptr8, dst: ptr8, pw: int, ph: int):
    stride: int = (ph + 7) >> 3
    ram_w: int = pw >> 3
    ph_m1: int = ph - 1
    pos: int = 0
    for hy in range(ph):
        lx: int = ph_m1 - hy
        s_off: int = lx >> 3
        s_mask: int = 0x80 >> (lx & 7)
        ly: int = 0
        for _ in range(ram_w):
            b: int = 0xFF
            if src[ly * stride + s_off] & s_mask: b ^= 0x80
            if src[(ly + 1) * stride + s_off] & s_mask: b ^= 0x40
            if src[(ly + 2) * stride + s_off] & s_mask: b ^= 0x20
            if src[(ly + 3) * stride + s_off] & s_mask: b ^= 0x10
            if src[(ly + 4) * stride + s_off] & s_mask: b ^= 0x08
            if src[(ly + 5) * stride + s_off] & s_mask: b ^= 0x04
            if src[(ly + 6) * stride + s_off] & s_mask: b ^= 0x02
            if src[(ly + 7) * stride + s_off] & s_mask: b ^= 0x01
            dst[pos] = b
            pos += 1
            ly += 8


@micropython.viper
def _pack_rot2(src: ptr8, dst: ptr8, pw: int, ph: int):
    ram_w: int = pw >> 3
    for hy in range(ph):
        s_row: int = (ph - 1 - hy) * ram_w
        d_row: int = hy * ram_w
        for xb in range(ram_w):
            v: int = src[s_row + ram_w - 1 - xb]
            r: int = 0
            for bit in range(8):
                if v & (1 << bit):
                    r |= (0x80 >> bit)
            dst[d_row + xb] = r ^ 0xFF


@micropython.viper
def _pack_rot3(src: ptr8, dst: ptr8, pw: int, ph: int):
    stride: int = (ph + 7) >> 3
    ram_w: int = pw >> 3
    pw_m1: int = pw - 1
    pos: int = 0
    for hy in range(ph):
        lx: int = hy
        s_off: int = lx >> 3
        s_mask: int = 0x80 >> (lx & 7)
        ly: int = pw_m1
        for _ in range(ram_w):
            b: int = 0xFF
            if src[ly * stride + s_off] & s_mask: b ^= 0x80
            if src[(ly - 1) * stride + s_off] & s_mask: b ^= 0x40
            if src[(ly - 2) * stride + s_mask] & s_mask: b ^= 0x20
            if src[(ly - 3) * stride + s_off] & s_mask: b ^= 0x10
            if src[(ly - 4) * stride + s_off] & s_mask: b ^= 0x08
            if src[(ly - 5) * stride + s_off] & s_mask: b ^= 0x04
            if src[(ly - 6) * stride + s_off] & s_mask: b ^= 0x02
            if src[(ly - 7) * stride + s_off] & s_mask: b ^= 0x01
            dst[pos] = b
            pos += 1
            ly -= 8


_PACKERS = (_pack_rot0, _pack_rot1, _pack_rot2, _pack_rot3)


class EPD_2in13:
    def __init__(self, spi, cs, dc, rst, busy, rotation=1, panel="zif",
                 fast_otp=False, phys_w=_PHYS_W, phys_h=_PHYS_H,
                 x_offset=0, y_offset=0, src_mode=0x00):
        mode = panel.strip().lower()
        if mode not in _VALID_PANELS:
            raise ValueError(f"Unsupported panel {panel!r}, expected one of {_VALID_PANELS}")

        self.spi = spi
        self.cs = cs
        self.dc = dc
        self.rst = rst
        self.busy = busy
        self.panel = mode
        self.fast_otp = fast_otp
        self.phys_w = phys_w
        self.phys_h = phys_h
        self._ram_w_bytes = (phys_w + 7) // 8  # 104 -> 13 bytes (0x00..0x0C)
        self._frame_len = self._ram_w_bytes * phys_h  # 2756 bytes
        self.x_offset = x_offset
        self.y_offset = y_offset
        self.src_mode = src_mode

        # 竖屏 13*212=2756 bytes；横屏 framebuf stride=27*104=2808 bytes，保留 4096 字节兼容
        self.buffer = bytearray(4096)
        self._tx_buf = bytearray(self._frame_len)
        self._prev_buf = bytearray(b"\xFF" * self._frame_len)
        self._inv_buf = bytearray(self._frame_len)
        self._cmd_buf = bytearray(1)
        self._data_buf = bytearray(1)
        self._has_frame = False
        self._power_on = False
        self._lut_mode = None
        self._border_val = None  # None: 随模式自动 (全刷0x05白 / 局刷0x80高阻)
        self.partial_count = 0
        self.auto_clear_every = 0  # >0 时每连续局刷 N 次自动执行一次抗残影快刷全刷

        self.init_hw()
        self.set_rotation(rotation)

    def set_rotation(self, rotation):
        self.rotation = rotation % 4
        if self.rotation % 2 == 0:
            self.width, self.height = self.phys_w, self.phys_h
        else:
            self.width, self.height = self.phys_h, self.phys_w

        self.fb = framebuf.FrameBuffer(self.buffer, self.width, self.height, framebuf.MONO_HLSB)

    def fill(self, c): self.fb.fill(c)
    def pixel(self, x, y, c=None):
        if c is None:
            return self.fb.pixel(x, y)
        self.fb.pixel(x, y, c)
    def text(self, s, x, y, c=1): self.fb.text(s, x, y, c)
    def rect(self, x, y, w, h, c): self.fb.rect(x, y, w, h, c)
    def fill_rect(self, x, y, w, h, c): self.fb.fill_rect(x, y, w, h, c)
    def line(self, x1, y1, x2, y2, c): self.fb.line(x1, y1, x2, y2, c)
    def hline(self, x, y, w, c): self.fb.hline(x, y, w, c)
    def vline(self, x, y, h, c): self.fb.vline(x, y, h, c)
    def blit(self, fbuf, x, y): self.fb.blit(fbuf, x, y)
    def show(self): self.display()

    def _send_cmd(self, cmd):
        self._cmd_buf[0] = cmd
        self.cs.value(0)
        self.dc.value(0)
        self.spi.write(self._cmd_buf)
        self.cs.value(1)

    def _send_data(self, data):
        self._data_buf[0] = data
        self.cs.value(0)
        self.dc.value(1)
        self.spi.write(self._data_buf)
        self.cs.value(1)

    def _send_bytes(self, data):
        self.cs.value(0)
        self.dc.value(1)
        self.spi.write(data)
        self.cs.value(1)

    def _wait_busy(self, poll_ms=2):
        time.sleep_ms(poll_ms)
        while self.busy.value() == 1:
            time.sleep_ms(poll_ms)

    def _set_cursor(self, x_byte=0, y=0):
        self._send_cmd(0x4E)
        self._send_data(x_byte & 0xFF)
        self._send_cmd(0x4F)
        self._send_data(y & 0xFF)
        self._send_data((y >> 8) & 0xFF)

    def _write_ram(self, cmd, buf):
        self._set_cursor(0, 0)
        self._send_cmd(cmd)
        self._send_bytes(buf)

    def _pack_frame(self):
        if (self.x_offset == 0 and self.y_offset == 0
                and (self.phys_w & 7) == 0 and self.phys_w == _PHYS_W and self.phys_h == _PHYS_H):
            _PACKERS[self.rotation](self.buffer, self._tx_buf, self.phys_w, self.phys_h)
            return

        rot = self.rotation
        pw = self.phys_w
        ph = self.phys_h
        pw_max = pw - 1
        ph_max = ph - 1
        ram_w_bytes = self._ram_w_bytes
        x_off = self.x_offset
        y_off = self.y_offset
        tx_buf = self._tx_buf
        fb_pixel = self.fb.pixel

        for hy in range(ph):
            py = hy - y_off
            row_off = hy * ram_w_bytes
            for hx_byte in range(ram_w_bytes):
                out_byte = 0
                base_x = hx_byte * 8
                if 0 <= py < ph:
                    for bit in range(8):
                        px = base_x + bit - x_off
                        if 0 <= px < pw:
                            if rot == 0:    # 排线在下
                                lx, ly = px, py
                            elif rot == 1:  # 排线在左（实拍校验一致）
                                lx, ly = ph_max - py, px
                            elif rot == 2:  # 排线在上
                                lx, ly = pw_max - px, ph_max - py
                            else:           # 排线在右
                                lx, ly = py, pw_max - px
                            if fb_pixel(lx, ly):
                                out_byte |= (0x80 >> bit)
                tx_buf[row_off + hx_byte] = out_byte ^ 0xFF

    def set_border(self, color="auto"):
        """控制外圈 ~1mm (约 3px) BD 边框电极："white"(0x05) / "black"(0x00) / "hold"(0x80) / "auto"。"""
        key = str(color).strip().lower()
        mapping = {"white": 0x05, "black": 0x00, "hold": 0x80, "hiz": 0x80, "auto": None}
        if key not in mapping:
            raise ValueError(f"Unsupported border {color!r}, expected white/black/hold/auto")
        self._border_val = mapping[key]
        if self._border_val is not None:
            self._send_cmd(0x3C)
            self._send_data(self._border_val)

    def _border_for(self, default_val):
        return default_val if self._border_val is None else self._border_val

    def _load_solder_lut(self, mode):
        if self._lut_mode == mode:
            return
        if mode == "fast":
            self._send_cmd(0x3C)
            self._send_data(self._border_for(0x05))
            self._send_cmd(0x3A)
            self._send_data(0x1A)  # 100 Hz
            self._send_cmd(0x3B)
            self._send_data(0x08)
            self._send_cmd(0x32)
            self._send_bytes(_LUT_SOLDER_FAST)
            self._lut_mode = "fast"
        elif mode == "clear":
            self._send_cmd(0x3C)
            self._send_data(self._border_for(0x05))
            self._send_cmd(0x3A)
            self._send_data(0x1A)  # 100 Hz
            self._send_cmd(0x3B)
            self._send_data(0x08)
            self._send_cmd(0x32)
            self._send_bytes(_LUT_SOLDER_CLEAR)
            self._lut_mode = "clear"
        elif mode == "partial":
            self._send_cmd(0x3C)
            self._send_data(self._border_for(0x80))  # 局刷边框保持高阻，避免边框闪烁
            self._send_cmd(0x3A)
            self._send_data(0x1A)  # 100 Hz
            self._send_cmd(0x3B)
            self._send_data(0x08)
            self._send_cmd(0x32)
            self._send_bytes(_LUT_SOLDER_PARTIAL)
            self._lut_mode = "partial"
        elif mode == "otp":
            self._send_cmd(0x3C)
            self._send_data(self._border_for(0x05))
            if self.fast_otp:
                self._send_cmd(0x1A)
                self._send_data(0x64)
                self._send_data(0x00)
                self._send_cmd(0x22)
                self._send_data(0x91)
                self._send_cmd(0x20)
                self._wait_busy()
            self._lut_mode = "otp"

    def _load_zif_lut(self, mode):
        if self._lut_mode == mode:
            return
        if mode == "fast":
            self._send_cmd(0x3C); self._send_data(self._border_for(0x05))
            self._send_cmd(0x3A); self._send_data(0x1A)  # 93.9 Hz
            self._send_cmd(0x3B); self._send_data(0x08)
            self._send_cmd(0x32); self._send_bytes(_LUT_ZIF_FAST)
            self._lut_mode = "fast"
        elif mode == "clear":
            self._send_cmd(0x3C); self._send_data(self._border_for(0x05))
            self._send_cmd(0x3A); self._send_data(0x1A)
            self._send_cmd(0x3B); self._send_data(0x08)
            self._send_cmd(0x32); self._send_bytes(_LUT_ZIF_CLEAR)
            self._lut_mode = "clear"
        elif mode == "partial":
            self._send_cmd(0x3C); self._send_data(self._border_for(0x80))  # 局刷边框高阻不闪
            self._send_cmd(0x3A); self._send_data(0x1A)
            self._send_cmd(0x3B); self._send_data(0x08)
            self._send_cmd(0x32); self._send_bytes(_LUT_ZIF_PARTIAL)
            self._lut_mode = "partial"
        elif mode == "otp":
            self._send_cmd(0x3C); self._send_data(self._border_for(0x05))
            self._send_cmd(0x3A); self._send_data(_LUT_ZIF_FULL[74])
            self._send_cmd(0x3B); self._send_data(_LUT_ZIF_FULL[75])
            self._send_cmd(0x32); self._send_bytes(_LUT_ZIF_FULL[:70])
            self._lut_mode = "otp"

    def init_hw(self):
        h_max = self.phys_h - 1
        is_solder = (self.panel == "solder")

        self.rst.value(1)
        time.sleep_ms(20)
        self.rst.value(0)
        time.sleep_ms(10)
        self.rst.value(1)
        time.sleep_ms(20)

        self._wait_busy()
        self._send_cmd(0x12)  # SW_RESET
        self._wait_busy()

        # Driver output control: 212 - 1 = 211 (0x00D3)
        self._send_cmd(0x01)
        self._send_data(h_max & 0xFF)
        self._send_data((h_max >> 8) & 0xFF)
        self._send_data(0x00)

        # Data entry mode: X increment, Y increment
        self._send_cmd(0x11)
        self._send_data(0x03)

        # Set RAM X address: 0x00 ~ 0x0C (13 bytes = 104 px)
        self._send_cmd(0x44)
        self._send_data(0x00)
        self._send_data(self._ram_w_bytes - 1)

        # Set RAM Y address: 0x0000 ~ h_max
        self._send_cmd(0x45)
        self._send_data(0x00)
        self._send_data(0x00)
        self._send_data(h_max & 0xFF)
        self._send_data((h_max >> 8) & 0xFF)

        self._power_on = False
        self._lut_mode = None

        if is_solder:
            # HINK-E0213A41-FPC (SSD1675B)：先加载一次出厂 OTP 电压/VCOM 参数，再按需切入 100B 快刷/局刷 LUT
            self._send_cmd(0x3C)
            self._send_data(0x05)
            self._send_cmd(0x21)
            self._send_data(0x00)
            self._send_data(self.src_mode)
            self._send_cmd(0x18)
            self._send_data(0x80)
            self._send_cmd(0x22)
            self._send_data(0xB1)
            self._send_cmd(0x20)
            self._wait_busy()
            self._load_solder_lut("fast")
        else:
            # HINK-E0213A07-A1 (ZIF, SSD1675A)：配置基准驱动电压并默认载入 70B 快刷表
            self._send_cmd(0x03)
            self._send_data(_ZIF_VOLT_CFG[0])
            self._send_cmd(0x04)
            self._send_data(_ZIF_VOLT_CFG[1])
            self._send_data(_ZIF_VOLT_CFG[2])
            self._send_data(_ZIF_VOLT_CFG[3])
            self._load_zif_lut("fast")

        self._set_cursor(0, 0)
        self._wait_busy()

    def power_on(self):
        """保持升压与时钟开启，供连续局刷跳过 ~234ms 的重复上下电开销；结束时调用 power_off() 或 sleep()"""
        if not self._power_on:
            self._send_cmd(0x22)
            self._send_data(0xC0)
            self._send_cmd(0x20)
            self._wait_busy()
            self._power_on = True

    def power_off(self):
        if self._power_on:
            self._send_cmd(0x22)
            self._send_data(0x03)
            self._send_cmd(0x20)
            self._wait_busy()
            self._power_on = False

    @staticmethod
    def _normalize_mode(mode):
        key = str(mode).strip().lower()
        if key not in _MODE_ALIASES:
            raise ValueError(
                f"Unsupported refresh mode {mode!r}, expected full_1/full_2/partial_invert/partial/otp"
            )
        return _MODE_ALIASES[key]

    def _rect_to_ram_box(self, rect):
        """将逻辑矩形 (x, y, w, h) 映射到控制器物理 RAM 区域 (bx0, bx1, py0, py1, m_left, m_right)。"""
        x, y, w, h = rect
        if w <= 0 or h <= 0:
            return None
        x0 = max(0, min(self.width - 1, int(x)))
        y0 = max(0, min(self.height - 1, int(y)))
        x1 = max(0, min(self.width - 1, int(x + w - 1)))
        y1 = max(0, min(self.height - 1, int(y + h - 1)))
        pw, ph, rot = self.phys_w, self.phys_h, self.rotation
        pxs, pys = [], []
        for lx, ly in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            if rot == 0:
                px, py = lx, ly
            elif rot == 1:
                px, py = ly, ph - 1 - lx
            elif rot == 2:
                px, py = pw - 1 - lx, ph - 1 - ly
            else:
                px, py = pw - 1 - ly, lx
            pxs.append(px)
            pys.append(py)
        px_min, px_max = max(0, min(pxs)), min(pw - 1, max(pxs))
        py_min, py_max = max(0, min(pys)), min(ph - 1, max(pys))
        bx0, bx1 = px_min >> 3, px_max >> 3
        b_left = px_min & 7
        b_right = px_max & 7
        if bx0 == bx1:
            m_left = ((0xFF >> b_left) & (0xFF << (7 - b_right))) & 0xFF
            m_right = m_left
        else:
            m_left = (0xFF >> b_left) & 0xFF
            m_right = (0xFF << (7 - b_right)) & 0xFF
        return bx0, bx1, py_min, py_max, m_left, m_right

    def _diff_ram_box(self):
        """自动计算 _prev_buf 与 _tx_buf 之间的最小差异字节包围盒。"""
        ram_w = self._ram_w_bytes
        prev_buf, tx_buf = self._prev_buf, self._tx_buf
        bx0, bx1 = ram_w, -1
        py0, py1 = self.phys_h, -1
        for py in range(self.phys_h):
            off = py * ram_w
            for bx in range(ram_w):
                if prev_buf[off + bx] != tx_buf[off + bx]:
                    if py < py0: py0 = py
                    if py > py1: py1 = py
                    if bx < bx0: bx0 = bx
                    if bx > bx1: bx1 = bx
        if py1 < 0:
            return None
        return bx0, bx1, py0, py1, 0xFF, 0xFF

    def _trigger_mode2(self, keep_power):
        if keep_power:
            self.power_on()
            self._send_cmd(0x22)
            self._send_data(0x0C)
        else:
            self._send_cmd(0x22)
            self._send_data(0x0C if self._power_on else 0xCF)
        self._send_cmd(0x20)
        self._wait_busy()

    def display(self, mode=MODE_FULL_1, rect=None, keep_power=False):
        """统一刷新入口，支持 4 种标准模式及兼容别名：
        - "full_1" ("fast", "full", 1): 全刷 1 次（单周期 AC 快刷）
        - "full_2" ("clear", 2):        全刷 2 次（双周期 AC 强力抗残影）
        - "partial_invert" ("invert", 3): 局部反色刷新（区域外严格 0V）
        - "partial" (4):               无闪烁差分局刷
        - "otp":                       原厂波形保底
        """
        canon = self._normalize_mode(mode)
        if canon == MODE_PARTIAL:
            self.display_partial(keep_power=keep_power)
            return
        if canon == MODE_PARTIAL_INVERT:
            self.display_partial_invert(rect=rect, keep_power=keep_power)
            return

        self._pack_frame()
        is_solder = (self.panel == "solder")
        if canon == MODE_OTP:
            if is_solder:
                self._load_solder_lut("otp")
                cmd_val = 0xC7 if self.fast_otp else 0xF7
            else:
                self._load_zif_lut("otp")
                cmd_val = 0xC7
            self._write_ram(0x24, self._tx_buf)
            self._send_cmd(0x22)
            self._send_data(cmd_val)
            self._send_cmd(0x20)
            self._wait_busy()
            self._power_on = False
        else:
            lut_key = "clear" if canon == MODE_FULL_2 else "fast"
            if is_solder:
                self._load_solder_lut(lut_key)
            else:
                self._load_zif_lut(lut_key)
            self._write_ram(0x26, self._prev_buf)
            self._write_ram(0x24, self._tx_buf)
            self._send_cmd(0x22)
            self._send_data(0x04 if self._power_on else 0xC7)
            self._send_cmd(0x20)
            self._wait_busy()

        self._prev_buf[:] = self._tx_buf
        self._has_frame = True
        self.partial_count = 0

    def display_full(self, otp=False):
        self.display(mode=MODE_OTP if otp else MODE_FULL_1)

    def display_full_1(self):
        """模式 1：全刷 1 次（单周期 AC 快刷）。"""
        self.display(mode=MODE_FULL_1)

    def display_full_2(self):
        """模式 2：全刷 2 次（双周期 AC 抗残影全刷）。"""
        self.display(mode=MODE_FULL_2)

    def clear(self, color=0, otp=False):
        """抗残影全屏清屏（color=0 纯白, 1 纯黑），双屏均走全刷 2 次波形并重置局刷计数"""
        self.fill(color)
        self.display(mode=MODE_OTP if otp else MODE_FULL_2)

    def display_partial_invert(self, rect=None, keep_power=False):
        """模式 3：局部反色刷新。仅目标 rect（默认自动差异包围盒）先反色再落墨，
        区域外保持 0x26==0x24（BB=WW=0V），不闪全屏且零直流烧印。
        """
        if not self._has_frame:
            self.display(mode=MODE_FULL_1)
            return

        self._pack_frame()
        box = self._rect_to_ram_box(rect) if rect is not None else self._diff_ram_box()
        if box is None:
            return
        bx0, bx1, py0, py1, m_left, m_right = box

        ram_w = self._ram_w_bytes
        prev_buf, inv_buf, tx_buf = self._prev_buf, self._inv_buf, self._tx_buf
        inv_buf[:] = prev_buf
        for py in range(py0, py1 + 1):
            off = py * ram_w
            for bx in range(bx0, bx1 + 1):
                if bx == bx0:
                    mask = m_left
                elif bx == bx1:
                    mask = m_right
                else:
                    mask = 0xFF
                inv_buf[off + bx] = prev_buf[off + bx] ^ mask

        if self.panel == "solder":
            self._load_solder_lut("partial")
        else:
            self._load_zif_lut("partial")

        # Pass 1: 目标区域全像素反转（外围 0V），Pass 2: 目标区域落到最终图像
        was_on = self._power_on
        self.power_on()
        self._write_ram(0x26, prev_buf)
        self._write_ram(0x24, inv_buf)
        self._trigger_mode2(keep_power=True)

        self._write_ram(0x26, inv_buf)
        self._write_ram(0x24, tx_buf)
        self._trigger_mode2(keep_power=True)
        if not keep_power and not was_on:
            self.power_off()

        self._prev_buf[:] = tx_buf
        self._has_frame = True
        self.partial_count = 0

    def display_partial(self, keep_power=False, auto_clear=True):
        """模式 4：局部刷新（纯差分无闪）；达到 auto_clear_every 时自动走全刷 1 次清残影"""
        if not self._has_frame:
            # 首次无上一帧缓存时先走一次全刷 1 次同步 0x26，避免黑底残影
            self.display(mode=MODE_FULL_1)
            return

        if auto_clear and self.auto_clear_every > 0 and self.partial_count >= self.auto_clear_every:
            self.display(mode=MODE_FULL_1)
            return

        self._pack_frame()
        if self.panel == "solder":
            self._load_solder_lut("partial")
        else:
            self._load_zif_lut("partial")
        self._write_ram(0x26, self._prev_buf)
        self._write_ram(0x24, self._tx_buf)
        self._trigger_mode2(keep_power=keep_power)

        self._prev_buf[:] = self._tx_buf
        self._has_frame = True
        self.partial_count += 1

    def sync_prev_frame(self):
        """唤醒后若屏幕仍保留上一帧画面，将当前 buffer 同步为 _prev_buf，以便直接差分局刷"""
        self._pack_frame()
        self._prev_buf[:] = self._tx_buf
        self._has_frame = True

    def probe_full_black(self):
        """实测探针（主要针对 solder/OTP 屏）：按 250x128 最大窗口填满全黑，验证四周白边是否属于可寻址像素"""
        self._send_cmd(0x01)
        self._send_data(0xF9)
        self._send_data(0x00)
        self._send_data(0x00)
        self._send_cmd(0x44)
        self._send_data(0x00)
        self._send_data(0x0F)
        self._send_cmd(0x45)
        self._send_data(0x00)
        self._send_data(0x00)
        self._send_data(0xF9)
        self._send_data(0x00)
        self._set_cursor(0, 0)
        self._send_cmd(0x24)
        black_row = bytearray(16)
        self.cs.value(0)
        self.dc.value(1)
        for _ in range(250):
            self.spi.write(black_row)
        self.cs.value(1)
        self._send_cmd(0x22)
        self._send_data(0xF7)
        self._send_cmd(0x20)
        self._wait_busy()
        self._power_on = False

    def sleep(self):
        self.power_off()
        self._send_cmd(0x10)
        self._send_data(0x01)
        time.sleep_ms(100)
