# 盒马2.13英寸墨水屏驱动（HINK-E0213A07-A1）
# By ZGQ Inc.
# https://t.me/ZGQinc

import framebuf
import time

_LUT_FULL = bytearray([
    0x80,0x60,0x40,0x00,0x00,0x00,0x00, 
    0x10,0x60,0x20,0x00,0x00,0x00,0x00, 
    0x80,0x60,0x40,0x00,0x00,0x00,0x00, 
    0x10,0x60,0x20,0x00,0x00,0x00,0x00, 
    0x00,0x00,0x00,0x00,0x00,0x00,0x00, 
    0x03,0x03,0x00,0x00,0x02,           
    0x09,0x09,0x00,0x00,0x02,           
    0x03,0x03,0x00,0x00,0x02,           
    0x00,0x00,0x00,0x00,0x00,           
    0x00,0x00,0x00,0x00,0x00,           
    0x00,0x00,0x00,0x00,0x00,           
    0x00,0x00,0x00,0x00,0x00,           
    0x15,0x41,0xA8,0x32,0x30,0x0A       
])

class EPD_2in13:
    def __init__(self, spi, cs, dc, rst, busy, rotation=1):
        self.spi = spi
        self.cs = cs
        self.dc = dc
        self.rst = rst
        self.busy = busy
        
        # 212 * 104 / 8 = 2756 bytes
        self.buffer = bytearray(4096)
        
        self.init_hw()
        self.set_rotation(rotation)

    def set_rotation(self, rotation):
        self.rotation = rotation % 4
        if self.rotation % 2 == 0:
            self.width, self.height = 104, 212
        else:
            self.width, self.height = 212, 104
            
        self.fb = framebuf.FrameBuffer(self.buffer, self.width, self.height, framebuf.MONO_HLSB)

    def fill(self, c): self.fb.fill(c)
    def pixel(self, x, y, c=None): 
        if c is None: return self.fb.pixel(x, y)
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
    def init_hw(self):
        self.rst.value(1)
        time.sleep_ms(200)
        self.rst.value(0)
        time.sleep_ms(2)
        self.rst.value(1)
        time.sleep_ms(200)

        self._wait_busy()
        self._send_cmd(0x12)
        self._wait_busy()
        
        self._send_cmd(0x01)
        self._send_data(0xD3)
        self._send_data(0x00)
        self._send_data(0x00)

        self._send_cmd(0x11)
        self._send_data(0x03) 

        self._send_cmd(0x44)
        self._send_data(0x00)
        self._send_data(0x0C)

        self._send_cmd(0x45)
        self._send_data(0x00)
        self._send_data(0x00)
        self._send_data(0xD3)
        self._send_data(0x00)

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

        self._send_cmd(0x4E) 
        self._send_data(0x00)
        self._send_cmd(0x4F) 
        self._send_data(0x00)
        self._send_data(0x00)
        self._wait_busy()

    def display(self):
        self._send_cmd(0x24)
        rot = self.rotation 
        
        for hy in range(212):
            for hx_byte in range(13):
                out_byte = 0
                for bit in range(8):
                    hx = hx_byte * 8 + bit
                    
                    if rot == 0:    # 排线在下
                        lx, ly = hx, hy
                    elif rot == 1:  # 排线在右
                        lx, ly = 211 - hy, hx
                    elif rot == 2:  # 排线在上
                        lx, ly = 103 - hx, 211 - hy
                    else:           # 排线在左
                        lx, ly = hy, 103 - hx
                        
                    if self.fb.pixel(lx, ly):
                        out_byte |= (0x80 >> bit)
                        
                self._send_data(out_byte ^ 0xFF)

        self._send_cmd(0x22)
        self._send_data(0xC7) 
        self._send_cmd(0x20)
        self._wait_busy()

    def sleep(self):
        self._send_cmd(0x10) 
        self._send_data(0x01)
        time.sleep_ms(100)