# 2.13英寸墨水屏完整 219 秒 Bad Apple!! 离线播放器（支持 "zif" / "solder" 及 0.1 FPS 字符串精度现场计算）
# 配套数据文件：bad_apple_138x104.bin（138x104 4:3, 30.0 FPS, XOR + zlib 流式压缩，deflate.DeflateIO 低内存直读 Flash）
# By ZGQ Inc.

import deflate
import struct
import time
from machine import Pin, SPI
from epd2in13 import EPD_2in13

# ===== 可调配置 =====
PANEL = "zif"                        # "zif" (HINK-E0213A07-A1 / SSD1675A) 或 "solder" (HINK-E0213A41-FPC / SSD1675B)
FPS = "30"                         # 精确到 0.1 FPS 的字符串，如 "4.7" / "6.0" / "8.0" / "10.5" / "17.0" / "30.0" / "60.0"
SUSTAIN = True                       # True: 每帧补驱 BB=0x40/WW=0x80 防越播越淡（且跳过 0x26，可冲 30~60 FPS）
CLEAR_EVERY_SEC = 30                 # 每隔 N 秒执行一次双周期抗残影清屏，避免长视频直流累积（0 = 关闭）
DATA_FILE = "bad_apple_138x104.bin"
SPI_BAUD = 20000000

# 实测各 (0x3A, 0x3B) 档位下的单帧物理周期 (ms/frame)
_TIMING_TABLES = {
    "zif": (
        (0x1A, 0x08, 10.65),  # 93.9 Hz（门极充放电最稳）
        (0x08, 0x04, 5.25),   # 190.5 Hz
        (0x00, 0x00, 2.95),   # 339.0 Hz
    ),
    "solder": (
        (0x1A, 0x08, 10.15),  # 98.5 Hz
        (0x08, 0x04, 4.90),   # 204.1 Hz
        (0x00, 0x00, 2.85),   # 350.9 Hz
    ),
}


@micropython.viper
def _xor_into(dst: ptr8, delta: ptr8, n: int):
    for i in range(n):
        dst[i] ^= delta[i]


@micropython.viper
def _invert_into(src: ptr8, dst: ptr8, n: int):
    for i in range(n):
        dst[i] = src[i] ^ 0xFF


def calc_timing(fps_str, panel, sustain=True):
    """根据精确到 0.1 的 FPS 字符串现场计算 (reg_3a, reg_3b, tp, est_ms, est_fps)。"""
    fps_val = float(str(fps_str).strip())
    if fps_val <= 0:
        raise ValueError(f"FPS must be > 0, got {fps_str!r}")
    fps_val = round(fps_val, 1)
    # 始终写入 0x26+0x24（保证静态侧栏 0.00V 零直流偏置），预留约 3.5ms SPI+解压开销
    overhead_ms = 3.5
    budget_ms = max(2.9, 1000.0 / fps_val - overhead_ms)

    table = _TIMING_TABLES[panel]
    chosen = table[-1]
    # 优先选择满足 budget_ms 且单帧时间更长（门极开启更充分、对比度更好）的频率档位
    for r3a, r3b, ms_f in table:
        if budget_ms >= ms_f * 5:
            chosen = (r3a, r3b, ms_f)
            break

    r3a, r3b, ms_f = chosen
    tp = int(round(budget_ms / ms_f))
    if tp < 1:
        tp = 1
    elif tp > 255:
        tp = 255
    est_ms = tp * ms_f + overhead_ms
    est_fps = 1000.0 / est_ms
    return r3a, r3b, tp, est_ms, est_fps


def _build_lut(panel, tp):
    """始终使用差分表（BB=WW=0V）：静止侧栏 0x26==0x24 永远吃 0V，杜绝直流烧印。"""
    if panel == "solder":
        lut = bytearray(100)
        lut[10] = 0x80; lut[20] = 0x40
        lut[50] = tp
        return lut
    lut = bytearray(70)
    lut[7] = 0x80; lut[14] = 0x40
    lut[35] = tp
    return lut


def _set_video_window(epd, y0, y1):
    epd._send_cmd(0x44); epd._send_data(0x00); epd._send_data(0x0C)
    epd._send_cmd(0x45)
    epd._send_data(y0 & 0xFF); epd._send_data((y0 >> 8) & 0xFF)
    epd._send_data(y1 & 0xFF); epd._send_data((y1 >> 8) & 0xFF)


def _restore_full_window(epd):
    h_max = epd.phys_h - 1
    epd._send_cmd(0x44); epd._send_data(0x00); epd._send_data(epd._ram_w_bytes - 1)
    epd._send_cmd(0x45)
    epd._send_data(0x00); epd._send_data(0x00)
    epd._send_data(h_max & 0xFF); epd._send_data((h_max >> 8) & 0xFF)


def _draw_sidebars_and_clear(epd, vid_w, fps_label, est_ms):
    x_left = (epd.phys_h - vid_w) // 2
    x_right = x_left + vid_w
    epd.power_off()
    _restore_full_window(epd)
    epd._lut_mode = None
    epd.fill(0)
    epd.vline(x_left - 1, 0, epd.phys_w, 1)
    epd.vline(x_right, 0, epd.phys_w, 1)
    epd.text(epd.panel.upper()[:3], 6, 26, 1)
    epd.text(f"{int(round(est_ms))}", 6, 46, 1)
    epd.text("ms", 10, 62, 1)
    tx = x_right + max(2, (epd.phys_h - x_right - len(fps_label) * 8) // 2)
    epd.text(fps_label, tx, 32, 1)
    epd.text("FPS", x_right + 6, 52, 1)
    epd.display(mode="clear")
    # 关键：同步 0x26 与当前侧栏帧完全一致，保证后续局刷时两侧静止像素始终为 0V（防直流烧印）
    epd._write_ram(0x26, epd._tx_buf)


def _wr_win(epd, cmd, y0, buf):
    epd._send_cmd(0x4E); epd._send_data(0x00)
    epd._send_cmd(0x4F); epd._send_data(y0 & 0xFF); epd._send_data((y0 >> 8) & 0xFF)
    epd._send_cmd(cmd); epd._send_bytes(buf)


def _read_exact(stream, mv):
    got = 0
    n = len(mv)
    while got < n:
        r = stream.readinto(mv[got:])
        if not r:
            return False
        got += r
    return True


def main(panel=PANEL, fps=FPS, sustain=SUSTAIN, clear_every_sec=CLEAR_EVERY_SEC,
         data_file=DATA_FILE, max_seconds=0):
    fps_str = f"{round(float(str(fps).strip()), 1):.1f}"
    r3a, r3b, tp, est_ms, est_fps = calc_timing(fps_str, panel, sustain=sustain)
    print(f"Bad Apple: panel={panel}, req={fps_str} FPS, sustain={sustain} "
          f"-> 3A=0x{r3a:02X} 3B=0x{r3b:02X} TP={tp} (est {est_ms:.1f}ms / {est_fps:.1f} FPS)")

    spi = SPI(1, baudrate=SPI_BAUD, polarity=0, phase=0, sck=Pin(4), mosi=Pin(6))
    epd = EPD_2in13(
        spi, Pin(7, Pin.OUT, value=1), Pin(3, Pin.OUT, value=0),
        Pin(1, Pin.OUT, value=1), Pin(0, Pin.IN), rotation=1, panel=panel,
    )

    f = open(data_file, "rb")
    try:
        hdr = f.read(14)
        magic, vid_w, vid_h, enc_fps_x10, frame_count, frame_bytes = struct.unpack("<4sHHHHH", hdr)
        if magic != b"BA01":
            raise ValueError(f"Bad header magic: {magic!r}")
        if vid_h != epd.phys_w:
            raise ValueError(f"Height mismatch: video={vid_h}, panel={epd.phys_w}")

        y0 = (epd.phys_h - vid_w) // 2
        y1 = y0 + vid_w - 1
        lut = _build_lut(epd.panel, tp)
        trig_cmd = 0x0C  # 始终走 Mode 2 差分，配合侧栏 0x26==0x24 实现静态区 0V
        frame_period_ms = 1000.0 / float(fps_str)

        _draw_sidebars_and_clear(epd, vid_w, fps_str, est_ms)

        def _enter_video_mode():
            epd._send_cmd(0x3C); epd._send_data(0x80)
            epd._send_cmd(0x3A); epd._send_data(r3a)
            epd._send_cmd(0x3B); epd._send_data(r3b)
            epd._send_cmd(0x32); epd._send_bytes(lut)
            _set_video_window(epd, y0, y1)
            epd.power_on()

        _enter_video_mode()

        cur = bytearray(b"\xFF" * frame_bytes)
        aux = bytearray(b"\xFF" * frame_bytes)  # sustain=True 存 ~cur，sustain=False 存上一帧 prev
        delta = bytearray(frame_bytes)
        mv_delta = memoryview(delta)

        stream = deflate.DeflateIO(f, deflate.ZLIB)
        try:
            decoded_idx = -1
            shown = 0
            t_start = time.ticks_ms()
            next_tick = t_start
            next_clear = t_start + int(clear_every_sec * 1000) if clear_every_sec > 0 else 0
            busy = epd.busy

            while True:
                now = time.ticks_ms()
                elapsed_ms = time.ticks_diff(now, t_start)
                if max_seconds > 0 and elapsed_ms >= max_seconds * 1000:
                    break

                target_idx = (elapsed_ms * enc_fps_x10) // 10000
                if target_idx >= frame_count:
                    break

                # 若设置定时清残影，执行双周期 AC 清屏后恢复视频窗口
                if next_clear and time.ticks_diff(now, next_clear) >= 0:
                    while busy() == 1:
                        time.sleep_ms(1)
                    _draw_sidebars_and_clear(epd, vid_w, fps_str, est_ms)
                    _enter_video_mode()
                    if not sustain:
                        aux[:] = b"\xFF" * frame_bytes
                    next_tick = time.ticks_ms()
                    next_clear = next_tick + int(clear_every_sec * 1000)

                # 先追平解码到目标帧（XOR 累积必须逐帧应用）
                while decoded_idx < target_idx:
                    if not _read_exact(stream, mv_delta):
                        decoded_idx = frame_count
                        break
                    _xor_into(cur, delta, frame_bytes)
                    decoded_idx += 1
                if decoded_idx >= frame_count:
                    break

                # 等待上一帧墨水驱动结束
                while busy() == 1:
                    pass

                # 精确节拍控制：若目标 FPS 低于物理极限则等待至对应节拍
                wait_left = time.ticks_diff(int(next_tick), time.ticks_ms())
                if wait_left > 0:
                    time.sleep_ms(wait_left)

                if sustain:
                    # 仅在视频窗口内写 0x26=~cur，让窗口内每帧补驱不发灰、两侧静态文字仍为 0V
                    _invert_into(cur, aux, frame_bytes)
                    _wr_win(epd, 0x26, y0, aux)
                    _wr_win(epd, 0x24, y0, cur)
                else:
                    _wr_win(epd, 0x26, y0, aux)
                    _wr_win(epd, 0x24, y0, cur)
                    aux[:] = cur

                epd._send_cmd(0x22); epd._send_data(trig_cmd); epd._send_cmd(0x20)
                shown += 1
                next_tick += frame_period_ms
        finally:
            stream.close()
        total_s = max(time.ticks_diff(time.ticks_ms(), t_start) / 1000.0, 0.001)
        print(f"DONE: shown={shown} frames in {total_s:.2f}s => actual {shown / total_s:.2f} FPS")
    finally:
        f.close()
        while epd.busy.value() == 1:
            time.sleep_ms(1)
        epd.power_off()
        _restore_full_window(epd)
        epd.sleep()


if __name__ == "__main__":
    main()
