from machine import Pin, SPI
from epd2in13 import EPD_2in13
import time

# 选择屏幕版本："zif" (HINK-E0213A07-A1) 或 "solder" (HINK-E0213A41-FPC)
PANEL = "zif"


def demo_bounds(epd):
    print(f"演示边界标定（panel={epd.panel}, rotation=1, 212x104）")
    epd.set_rotation(1)
    epd.fill(0)
    w, h = epd.width, epd.height

    # 最外圈：212x104 边界；内缩 8px：校验四边留白是否对称
    epd.rect(0, 0, w, h, 1)
    epd.rect(8, 8, w - 16, h - 16, 1)

    # 四边中点刻度（6px 长）
    epd.vline(w // 2, 0, 6, 1)
    epd.vline(w // 2, h - 6, 6, 1)
    epd.hline(0, h // 2, 6, 1)
    epd.hline(w - 6, h // 2, 6, 1)

    # 坐标与方向标记（全部避开线条）
    epd.text("0,0", 11, 11, 1)
    epd.text("T", w // 2 - 4, 11, 1)
    epd.text("L", 11, h // 2 - 4, 1)
    epd.text("R", w - 19, h // 2 - 4, 1)
    epd.text("B", w // 2 - 4, h - 19, 1)
    epd.text(f"{w}x{h}", (w - 56) // 2, h // 2 - 4, 1)
    epd.text(epd.panel.upper(), (w - len(epd.panel) * 8) // 2, h // 2 + 8, 1)
    epd.text(f"{w - 1},{h - 1}", w - 67, h - 19, 1)

    epd.display()
    time.sleep(5)


def demo_drawing_api(epd):
    print("演示绘图方法")
    epd.fill(0)  # 0: 白底, 1: 黑底

    # 顶部文本 + 右侧信息栏
    epd.text("Hello ESP32!", 10, 8, 1)
    epd.text("MicroPython EPD", 10, 22, 1)
    epd.vline(138, 8, 28, 1)
    epd.text("212x104", 146, 15, 1)

    # 横线与斜线（左右边距均 10px）
    epd.hline(10, 40, 192, 1)
    epd.line(10, 48, 201, 58, 1)

    # 底部三栏图形（底部 y=93，距底边 10px，四边均衡）
    epd.rect(10, 66, 50, 28, 1)
    epd.pixel(25, 80, 1)
    epd.pixel(45, 80, 1)

    epd.fill_rect(70, 66, 50, 28, 1)

    epd.rect(130, 66, 72, 28, 1)
    epd.text("BOX OK", 142, 76, 1)

    # 外边框
    epd.rect(0, 0, epd.width, epd.height, 1)

    epd.display()
    time.sleep(4)


def demo_rotation(epd):
    print("演示屏幕方向")
    rotations_info = [
        (0, "Portrait", "BOTTOM"),
        (1, "Landscape", "LEFT"),
        (2, "Inv Portrait", "TOP"),
        (3, "Inv Landscape", "RIGHT"),
    ]

    for rot, mode_name, cable_pos in rotations_info:
        print(f"方向 {rot}: {mode_name} ({cable_pos})")

        epd.set_rotation(rot)
        epd.fill(0)
        w, h = epd.width, epd.height

        lines = (
            f"ROTATION: {rot}",
            mode_name,
            cable_pos,
            f"{w}x{h}",
        )
        y = 20
        for s in lines:
            x = (w - len(s) * 8) // 2
            epd.text(s, x, y, 1)
            y += 18

        epd.rect(0, 0, w, h, 1)
        epd.line(0, 0, w - 1, h - 1, 1)

        epd.display()
        time.sleep(2)


def demo_modes(epd):
    """演示 4 种标准刷新模式：全刷1次 / 全刷2次 / 局部反色刷新 / 局部刷新。"""
    print(f"演示 4 种刷新模式（panel={epd.panel}）")
    epd.set_rotation(1)

    # 1. 全刷 1 次（单周期 AC 快刷）
    epd.fill(0)
    epd.rect(0, 0, epd.width, epd.height, 1)
    epd.text("1: FULL_1 (FAST)", 10, 10, 1)
    t0 = time.ticks_ms()
    epd.display_full_1()
    print(f"  1 full_1: {time.ticks_diff(time.ticks_ms(), t0)} ms")
    time.sleep(1)

    # 2. 局部刷新（无闪烁差分）
    epd.fill_rect(10, 30, 192, 62, 0)
    epd.text("4: PARTIAL (NO FLASH)", 10, 34, 1)
    for i in range(1, 5):
        epd.fill_rect(10, 56, 192, 18, 0)
        epd.rect(10, 56, 192, 18, 1)
        epd.fill_rect(12, 58, i * 47, 14, 1)
        t0 = time.ticks_ms()
        epd.display_partial(keep_power=True)
        print(f"  4 partial #{i}: {time.ticks_diff(time.ticks_ms(), t0)} ms")
    epd.power_off()

    # 3. 局部反色刷新（仅目标框内反色落墨，外围 0V 不闪）
    epd.fill_rect(10, 30, 192, 62, 0)
    epd.text("3: PARTIAL_INVERT", 10, 34, 1)
    epd.rect(10, 56, 192, 18, 1)
    epd.text("BOX CLEANED!", 52, 61, 1)
    t0 = time.ticks_ms()
    epd.display_partial_invert(rect=(10, 30, 192, 62))
    print(f"  3 partial_invert: {time.ticks_diff(time.ticks_ms(), t0)} ms")
    time.sleep(1)

    # 4. 全刷 2 次（双周期 AC 强力抗残影清屏）
    t0 = time.ticks_ms()
    epd.fill(0)
    epd.rect(0, 0, epd.width, epd.height, 1)
    epd.text("2: FULL_2 (CLEAR OK)", 10, 46, 1)
    epd.display_full_2()
    print(f"  2 full_2: {time.ticks_diff(time.ticks_ms(), t0)} ms")
    time.sleep(2)


def demo_partial(epd):
    demo_modes(epd)


def main(panel=PANEL):
    print("初始化 SPI 硬件")
    spi = SPI(1, baudrate=10000000, polarity=0, phase=0, sck=Pin(4), mosi=Pin(6))

    cs = Pin(7, Pin.OUT, value=1)
    dc = Pin(3, Pin.OUT, value=0)
    rst = Pin(1, Pin.OUT, value=1)
    busy = Pin(0, Pin.IN)

    print(f"初始化墨水屏驱动 (panel={panel})")
    epd = EPD_2in13(spi, cs, dc, rst, busy, rotation=1, panel=panel)

    # 取消下面两行注释可实测四周白边是否属于可寻址像素（主要针对 solder/OTP 屏）：
    # epd.probe_full_black(); time.sleep(4)
    # epd.init_hw()

    demo_bounds(epd)
    demo_drawing_api(epd)
    demo_rotation(epd)
    demo_partial(epd)

    print("演示结束")
    # 注意：刷新完后务必休眠，否则长时间加电会损坏屏幕膜片
    epd.sleep()


if __name__ == '__main__':
    main()
