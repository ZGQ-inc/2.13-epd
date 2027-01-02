# MicroPython 开机自启入口（按住任意侧键 SW2/SW3 上电可跳过并直进 REPL）
import time
from machine import Pin

sw2 = Pin(2, Pin.IN, Pin.PULL_UP)
sw3 = Pin(3, Pin.IN, Pin.PULL_UP)
time.sleep_ms(300)

if sw2.value() == 0 or sw3.value() == 0:
    print("[AUTO] Button held at boot -> stay in REPL")
else:
    print("[AUTO] Starting 2.13-EPD BadgeOS (hold SW2/SW3 on reset to abort)...")
    try:
        import run_os  # noqa: F401
    except Exception as exc:
        import sys
        sys.print_exception(exc)
        print("[AUTO] BadgeOS stopped; dropped to REPL")
