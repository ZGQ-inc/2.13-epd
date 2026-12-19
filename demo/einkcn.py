from machine import Pin, SPI
from epd2in13 import EPD_2in13
import ufont
import time

# 选择屏幕版本："zif" (HINK-E0213A07-A1) 或 "solder" (HINK-E0213A41-FPC)
PANEL = "zif"

def main(panel=PANEL):
    print("初始化 SPI 硬件")
    spi = SPI(1, baudrate=10000000, polarity=0, phase=0, sck=Pin(4), mosi=Pin(6))
    
    cs = Pin(7, Pin.OUT, value=1)
    dc = Pin(3, Pin.OUT, value=0)
    rst = Pin(1, Pin.OUT, value=1)
    busy = Pin(0, Pin.IN)

    print(f"初始化驱动 (panel={panel})")
    epd = EPD_2in13(spi, cs, dc, rst, busy, rotation=1, panel=panel)
    epd.fill(0)

    print("加载字库")
    font = ufont.BMFont("unifont-14-12888-16.v3.bmf")

    print("正在绘制中文")
    font.text(epd, "你好 ESP32", 10, 10, color=1, bg_color=0)
    font.text(epd, f"2.13英寸 墨水屏 ({epd.panel})", 10, 35, color=1, bg_color=0)
    font.text(epd, "分辨率: 212 x 104", 10, 60, color=1, bg_color=0)
    
    epd.rect(5, 5, 202, 80, 1)

    epd.display()
    
    epd.sleep()

if __name__ == '__main__':
    main()