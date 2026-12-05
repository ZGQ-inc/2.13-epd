from machine import Pin, SPI
from epd2in13 import EPD_2in13
import time

def demo_drawing_api(epd):
    print("演示绘图方法")
    epd.fill(0) # 0: 白底, 1: 黑底
    
    # 文本 (字符串, x, y, 颜色1=黑)
    epd.text("Hello ESP32!", 10, 10, 1)
    epd.text("MicroPython EPD", 10, 25, 1)
    
    # 水平线 (x, y, 宽度, 颜色)
    epd.hline(10, 45, 150, 1)
    # 垂直线 (x, y, 高度, 颜色)
    epd.vline(170, 10, 35, 1)
    # 任意角度的线 (x1, y1, x2, y2, 颜色)
    epd.line(10, 55, 150, 65, 1)

    # 空心矩形 (x, y, 宽, 高, 颜色)
    epd.rect(10, 75, 40, 20, 1)
    # 实心矩形 (x, y, 宽, 高, 颜色)
    epd.fill_rect(60, 75, 40, 20, 1)
    
    # 绘制单个像素点 (x, y, 颜色)
    epd.pixel(25, 85, 1)
    epd.pixel(35, 85, 1)

    # 边框
    epd.rect(0, 0, epd.width, epd.height, 1)
    
    epd.display()
    time.sleep(4)

def demo_rotation(epd):
    print("演示屏幕方向")
    rotations_info = [
        (0, "Portrait", "BOTTOM"),
        (1, "Landscape", "RIGHT"),
        (2, "Inv Portrait", "TOP"),
        (3, "Inv Landscape", "LEFT")
    ]
    
    for rot, mode_name, cable_pos in rotations_info:
        print(f"方向 {rot}: {mode_name} ({cable_pos})")
        
        epd.set_rotation(rot)
        epd.fill(0)
        
        epd.text(f"ROTATION: {rot}", 10, 20, 1)
        epd.text(mode_name, 10, 40, 1)
        epd.text(cable_pos, 10, 60, 1)

        epd.rect(0, 0, epd.width, epd.height, 1)
        epd.line(0, 0, epd.width, epd.height, 1)
        
        epd.display()
        time.sleep(3)

def main():
    print("初始化 SPI 硬件")
    spi = SPI(1, baudrate=2000000, polarity=0, phase=0, sck=Pin(4), mosi=Pin(6))
    
    cs = Pin(7, Pin.OUT, value=1)
    dc = Pin(3, Pin.OUT, value=0)
    rst = Pin(1, Pin.OUT, value=1)
    busy = Pin(0, Pin.IN)

    print("初始化墨水屏驱动")
    epd = EPD_2in13(spi, cs, dc, rst, busy, rotation=1)
    
    demo_drawing_api(epd)
    demo_rotation(epd)
    
    print("演示结束")
    # 注意：刷新完后务必休眠，否则长时间加电会损坏屏幕膜片
    epd.sleep()

if __name__ == '__main__':
    main()