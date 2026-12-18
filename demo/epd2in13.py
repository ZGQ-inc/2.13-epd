# 2.13英寸墨水屏通用驱动（支持 "zif": HINK-E0213A07-A1 / "solder": HINK-E0213A41-FPC）
# By ZGQ Inc.
# https://t.me/ZGQinc

import framebuf
import time

_PHYS_W = 104
_PHYS_H = 212
_VALID_PANELS = ("zif", "solder")

# HINK-E0213A07-A1 (ZIF) 外部全刷波形表：前 70 字节写入 0x32，后 6 字节写入 0x03/0x04/0x3A/0x3B
_LUT_FULL = bytearray([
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
        self.x_offset = x_offset
        self.y_offset = y_offset
        self.src_mode = src_mode

        # 竖屏 13*212=2756 bytes；横屏 framebuf stride=27*104=2808 bytes，保留 4096 字节兼容
        self.buffer = bytearray(4096)
        self._row_buf = bytearray(self._ram_w_bytes)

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
        self.cs.value(0)
        self.dc.value(0)
        self.spi.write(bytearray([cmd]))
        self.cs.value(1)

    def _send_data(self, data):
        self.cs.value(0)
        self.dc.value(1)
        self.spi.write(bytearray([data]))
        self.cs.value(1)

    def _wait_busy(self):
        time.sleep_ms(10)
        while self.busy.value() == 1:
            time.sleep_ms(10)

    def _set_cursor(self, x_byte=0, y=0):
        self._send_cmd(0x4E)
        self._send_data(x_byte & 0xFF)
        self._send_cmd(0x4F)
        self._send_data(y & 0xFF)
        self._send_data((y >> 8) & 0xFF)

    def init_hw(self):
        h_max = self.phys_h - 1
        is_solder = (self.panel == "solder")

        # 复位脉冲沿用各自实测时序
        self.rst.value(1)
        time.sleep_ms(100 if is_solder else 200)
        self.rst.value(0)
        time.sleep_ms(10 if is_solder else 2)
        self.rst.value(1)
        time.sleep_ms(100 if is_solder else 200)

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

        if is_solder:
            # HINK-E0213A41-FPC：内置 OTP 波形全刷
            self._send_cmd(0x3C)
            self._send_data(0x05)

            # Display update control 1: 默认 0x00=S0~S175；0x80=S8~S167
            self._send_cmd(0x21)
            self._send_data(0x00)
            self._send_data(self.src_mode)

            # 启用内部温度传感器，供内置 OTP LUT 选档
            self._send_cmd(0x18)
            self._send_data(0x80)

            if self.fast_otp:
                self._send_cmd(0x22)
                self._send_data(0xB1)
                self._send_cmd(0x20)
                self._wait_busy()

                self._send_cmd(0x1A)
                self._send_data(0x64)
                self._send_data(0x00)

                self._send_cmd(0x22)
                self._send_data(0x91)
                self._send_cmd(0x20)
                self._wait_busy()
        else:
            # HINK-E0213A07-A1 (ZIF)：外部波形寄存器与 LUT
            self._send_cmd(0x03)
            self._send_data(_LUT_FULL[70])
            self._send_cmd(0x04)
            self._send_data(_LUT_FULL[71])
            self._send_data(_LUT_FULL[72])
            self._send_data(_LUT_FULL[73])
            self._send_cmd(0x3A)
            self._send_data(_LUT_FULL[74])
            self._send_cmd(0x3B)
            self._send_data(_LUT_FULL[75])

            self._send_cmd(0x32)
            for i in range(70):
                self._send_data(_LUT_FULL[i])

        self._set_cursor(0, 0)
        self._wait_busy()

    def display(self):
        self._set_cursor(0, 0)
        self._send_cmd(0x24)

        rot = self.rotation
        pw = self.phys_w
        ph = self.phys_h
        pw_max = pw - 1
        ph_max = ph - 1
        ram_w_bytes = self._ram_w_bytes
        x_off = self.x_offset
        y_off = self.y_offset
        row_buf = self._row_buf
        fb_pixel = self.fb.pixel

        self.cs.value(0)
        self.dc.value(1)
        for hy in range(ph):
            py = hy - y_off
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

                row_buf[hx_byte] = out_byte ^ 0xFF
            self.spi.write(row_buf)
        self.cs.value(1)

        self._send_cmd(0x22)
        if self.panel == "solder":
            self._send_data(0xC7 if self.fast_otp else 0xF7)
        else:
            self._send_data(0xC7)
        self._send_cmd(0x20)
        self._wait_busy()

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

    def sleep(self):
        self._send_cmd(0x10)
        self._send_data(0x01)
        time.sleep_ms(100)
