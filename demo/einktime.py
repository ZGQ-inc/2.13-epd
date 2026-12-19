import time
from machine import Pin, SPI, RTC
from epd2in13 import EPD_2in13
import ufont

START_YEAR    = 2026
START_MONTH   = 4
START_DAY     = 3
START_WEEKDAY = 4
START_HOUR    = 00
START_MINUTE  = 00
START_SECOND  = 0
ROTATION      = 1
# 选择屏幕版本："zif" (HINK-E0213A07-A1) 或 "solder" (HINK-E0213A41-FPC)
PANEL         = "zif"
FONT_FILE     = "unifont-14-12888-16.v3.bmf"

def sync_dummy_time(year, month, day, weekday, hour, minute, second):
    rtc = RTC()
    rtc.datetime((year, month, day, weekday, hour, minute, second, 0))

def get_12h_time():
    t = time.localtime()
    year, month, day, hour, minute, second, weekday, _ = t
    
    am_pm = "AM"
    if hour >= 12:
        am_pm = "PM"
        if hour > 12:
            hour -= 12
    if hour == 0:
        hour = 12
        
    date_str = f"{year}年{month}月{day}日"
    time_str = f"{hour:02d}:{minute:02d}" # 补齐两位数，例如 01:05
    
    weekdays = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    week_str = weekdays[weekday]
    
    return date_str, week_str, time_str, am_pm, second

def main(panel=PANEL):
    print("初始化 SPI 硬件")
    spi = SPI(1, baudrate=10000000, polarity=0, phase=0, sck=Pin(4), mosi=Pin(6))
    
    cs = Pin(7, Pin.OUT, value=1)
    dc = Pin(3, Pin.OUT, value=0)
    rst = Pin(1, Pin.OUT, value=1)
    busy = Pin(0, Pin.IN)

    print(f"初始化驱动 (panel={panel})")
    # 从配置区读取旋转与屏幕版本参数
    epd = EPD_2in13(spi, cs, dc, rst, busy, rotation=ROTATION, panel=panel)

    print("加载字库")
    font = ufont.BMFont(FONT_FILE)

    print("设定 RTC 时间")
    sync_dummy_time(START_YEAR, START_MONTH, START_DAY, START_WEEKDAY, 
                    START_HOUR, START_MINUTE, START_SECOND)

    print("启动时钟循环")
    refresh_count = 0
    woken = True
    while True:
        date_str, week_str, time_str, am_pm, current_sec = get_12h_time()

        print(f"正在刷新时间: {date_str} {time_str} {am_pm}")

        if not woken:
            epd.init_hw()
            woken = True

        epd.fill(0)

        font.text(epd, date_str, 10, 5, color=1, bg_color=0, font_size=20)
        font.text(epd, week_str, 145, 5, color=1, bg_color=0, font_size=20)
        font.text(epd, time_str, 15, 40, color=1, bg_color=0, font_size=56)
        font.text(epd, am_pm, 180, 50, color=1, bg_color=0, font_size=28)

        # 每 15 分钟走一次抗残影清屏/快刷，其余分钟用差分局刷省电又快
        if refresh_count > 0 and (refresh_count % 15) != 0:
            epd.display_partial(keep_power=False)
        else:
            epd.display_full()
        refresh_count += 1

        epd.sleep()
        woken = False

        actual_sec = time.localtime()[5]
        sleep_sec = 60 - actual_sec

        print("等待下一次刷新")
        time.sleep(sleep_sec)

if __name__ == '__main__':
    main()