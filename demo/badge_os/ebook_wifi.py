# E-Book Reader (Neuromancer), Wi-Fi AP + QR Provisioning Web Portal, and Bad Apple!! Synced Player
import deflate
import json
import network
import socket
import struct
import time

import qr_tiny
from ui_fonts import draw_small

BOOK_PATH = "/assets/neuromancer.txt"
IDX_PATH = "/assets/neuromancer_idx.json"
BOOK_SAVE = "/book.json"
MELODY_PATH = "/assets/bad_apple_melody.bin"
VIDEO_PATH = "/bad_apple_138x104.bin"

AP_SSID = "EPD-213-BADGE"
AP_PASS = "21345678"


class EBookReader:
    def __init__(self, ark):
        self.ark = ark
        self.chapters = []
        try:
            with open(IDX_PATH) as f:
                self.chapters = json.load(f)
        except Exception:
            self.chapters = []
        self.ch = 0
        self.off = 0  # byte offset within current chapter
        self.hist = []
        self.last_len = 0
        self.load_mark()

    def load_mark(self):
        try:
            with open(BOOK_SAVE) as f:
                d = json.load(f)
                self.ch = min(max(0, d.get("ch", 0)), max(0, len(self.chapters) - 1))
                self.off = max(0, d.get("off", 0))
        except Exception:
            pass

    def save_mark(self):
        try:
            with open(BOOK_SAVE, "w") as f:
                json.dump({"ch": self.ch, "off": self.off}, f)
        except Exception:
            pass

    def _read_page_lines(self):
        if not self.chapters:
            return ["未找到神经漫游者数据"], 0
        title, base, clen = self.chapters[self.ch]
        if self.off >= clen:
            self.off = 0
        chunk_max = 600
        with open(BOOK_PATH, "rb") as f:
            f.seek(base + self.off)
            raw = f.read(min(chunk_max, clen - self.off))
        # 安全截断 UTF-8 尾字节
        text = raw.decode("utf-8", "ignore")
        max_w = 200
        lines = []
        cur = ""
        cw = 0
        used_chars = 0
        for ch in text:
            if len(lines) >= 6:
                break
            if ch == "\n":
                lines.append(cur)
                cur = ""
                cw = 0
                used_chars += 1
                continue
            aw = self.ark.glyph(ord(ch))[0]
            if cw + aw > max_w and cur:
                lines.append(cur)
                cur = ""
                cw = 0
                if len(lines) >= 6:
                    break
            cur += ch
            cw += aw
            used_chars += 1
        if cur and len(lines) < 6:
            lines.append(cur)
        self.last_len = len(text[:used_chars].encode("utf-8"))
        return lines, max(1, clen)

    def next_page(self):
        if not self.chapters:
            return
        self.hist.append((self.ch, self.off))
        if len(self.hist) > 40:
            self.hist.pop(0)
        _, _, clen = self.chapters[self.ch]
        nxt = self.off + max(1, self.last_len)
        if nxt >= clen:
            self.ch = (self.ch + 1) % len(self.chapters)
            self.off = 0
        else:
            self.off = nxt
        self.save_mark()

    def prev_page(self):
        if self.hist:
            self.ch, self.off = self.hist.pop()
        elif self.off > 0:
            self.off = max(0, self.off - 240)
        elif self.chapters:
            self.ch = (self.ch - 1) % len(self.chapters)
            self.off = 0
        self.save_mark()

    def next_chapter(self):
        if not self.chapters:
            return
        self.hist.append((self.ch, self.off))
        self.ch = (self.ch + 1) % len(self.chapters)
        self.off = 0
        self.save_mark()

    def draw(self, fb, fg, bg):
        if not self.chapters:
            self.ark.text(fb, "电子书未上传", 60, 48, fg)
            return
        title, _, clen = self.chapters[self.ch]
        lines, _ = self._read_page_lines()
        # 顶栏显示章节标题
        self.ark.text(fb, title, 4, 1, bg, max_w=160)
        draw_small(fb, "%d/%d" % (self.ch + 1, len(self.chapters)), 176, 3, bg)
        # 6 行 Ark-12px 正文
        for i, ln in enumerate(lines):
            self.ark.text(fb, ln, 5, 16 + i * 13, fg, max_w=202)
        # 底部细进度条
        pct = min(100, int((self.off + self.last_len) * 100 // max(1, clen)))
        fb.rect(4, 96, 174, 5, fg)
        fw = int(pct * 170 // 100)
        if fw:
            fb.fill_rect(6, 98, fw, 1, fg)
        draw_small(fb, "%d%%" % pct, 182, 95, fg)


class WiFiPortal:
    def __init__(self):
        self.ap = None
        self.sock = None
        self.active = False
        self.last_msg = ""
        self.clients = 0

    def start(self):
        if self.active:
            return
        self.ap = network.WLAN(network.AP_IF)
        self.ap.active(True)
        try:
            self.ap.config(essid=AP_SSID, password=AP_PASS, authmode=3)
        except Exception:
            self.ap.config(essid=AP_SSID, password=AP_PASS)
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("0.0.0.0", 80))
        s.listen(2)
        s.setblocking(False)
        self.sock = s
        self.active = True

    def stop(self):
        if self.sock:
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None
        if self.ap:
            try:
                self.ap.active(False)
            except Exception:
                pass
        self.active = False

    def poll_http(self, hal):
        if not self.active or not self.sock:
            return False
        try:
            conn, _ = self.sock.accept()
        except OSError:
            return False
        updated = False
        try:
            conn.settimeout(1.0)
            req = conn.recv(1024).decode("utf-8", "ignore")
            if "GET /msg?t=" in req:
                part = req.split("GET /msg?t=", 1)[1].split(" ", 1)[0]
                self.last_msg = _urldecode(part)[:40]
                hal.sfx("ok"); hal.vibrate(40, 2)
                updated = True
            pwr = hal.read_power()
            lt = hal.read_light()
            html = (
                "HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nConnection: close\r\n\r\n"
                "<!doctype html><html><meta name='viewport' content='width=device-width,initial-scale=1'>"
                "<body style='font-family:monospace;background:#111;color:#eee;padding:16px'>"
                "<h2>Open 2.13 E-Badge V3</h2>"
                "<p>BAT: %d%% (%dmV) | ICHG: %dmA | LUX: %d</p>"
                "<form action='/msg'><input name='t' placeholder='Push text to screen' "
                "style='width:70%%;padding:8px'><button style='padding:8px'>SEND</button></form>"
                "<p>Last: %s</p></body></html>"
            ) % (pwr["cw_soc"], pwr["cw_v"] or pwr["vbat"], pwr["ichg"], lt["lux"], self.last_msg)
            conn.send(html.encode("utf-8"))
        except Exception:
            pass
        finally:
            try:
                conn.close()
            except Exception:
                pass
        return updated

    def draw(self, fb, ark, fg, bg):
        wifi_qr = "WIFI:T:WPA;S:%s;P:%s;;" % (AP_SSID, AP_PASS)
        # V3 29x29 -> scale=2 + quiet=2 => 66x66 px，极清晰易扫！
        qr_tiny.draw_qr(fb, wifi_qr, 6, 22, scale=2, quiet=2)
        ark.text(fb, "扫码连热点配网", 82, 18, fg)
        draw_small(fb, "SSID:" + AP_SSID, 82, 34, fg)
        draw_small(fb, "PASS:" + AP_PASS, 82, 44, fg)
        draw_small(fb, "IP:192.168.4.1", 82, 54, fg)
        try:
            self.clients = len(self.ap.status("stations")) if self.active else 0
        except Exception:
            self.clients = 0
        draw_small(fb, "STA:%d" % self.clients, 82, 64, fg)
        if self.last_msg:
            fb.rect(82, 76, 124, 18, fg)
            ark.text(fb, self.last_msg, 86, 79, fg, max_w=116)
        else:
            ark.text(fb, "浏览器推文字到屏", 82, 80, fg)


def _urldecode(s):
    res = bytearray()
    i = 0
    while i < len(s):
        c = s[i]
        if c == "+":
            res.append(32); i += 1
        elif c == "%" and i + 2 < len(s):
            try:
                res.append(int(s[i + 1:i + 3], 16)); i += 3
            except ValueError:
                res.append(ord(c)); i += 1
        else:
            res.append(ord(c)); i += 1
    return res.decode("utf-8", "ignore")


def _sleep_check_stop(hal, ms, stop_on_btn, armed):
    """分片休眠以保证随时响应按键停止；仅在触发长按松开 (armed=True) 后才允许打断。"""
    rem = int(ms)
    while rem > 0:
        if stop_on_btn:
            pressed = (hal.sw2.value() == 0 or hal.sw3.value() == 0)
            if not armed:
                if not pressed:
                    armed = True
            elif pressed:
                return True, armed
        step = 25 if rem > 25 else rem
        time.sleep_ms(step)
        rem -= step
    return False, armed


def play_bad_apple_melody(hal, stop_on_btn=True, max_sec=219, skip_leading_silence=False, octave_mul=2):
    """用无源蜂鸣器播放从 MP4 音轨提取的 Bad Apple!! 方波主旋律。"""
    try:
        with open(MELODY_PATH, "rb") as f:
            hdr = f.read(6)
            if len(hdr) < 6:
                print("[BA] melody header short")
                return
            magic, count = struct.unpack("<4sH", hdr)
            if magic != b"BAM1":
                print("[BA] bad melody magic:", magic)
                return
            data = f.read()
    except OSError as exc:
        print("[BA] melody open failed:", exc)
        return
    if len(data) < count * 4:
        count = len(data) // 4
    start_idx = 0
    if skip_leading_silence:
        while start_idx < count:
            fq0, _ = struct.unpack_from("<HH", data, start_idx * 4)
            if fq0 > 0:
                break
            start_idx += 1
    # 必须等触发本功能的长按松开后才武装按键退出，避免第 0 个音符直接 break
    armed = (hal.sw2.value() == 1 and hal.sw3.value() == 1)
    t0 = time.ticks_ms()
    try:
        for i in range(start_idx, count):
            if time.ticks_diff(time.ticks_ms(), t0) > max_sec * 1000:
                break
            if stop_on_btn:
                pressed = (hal.sw2.value() == 0 or hal.sw3.value() == 0)
                if not armed:
                    if not pressed:
                        armed = True
                elif pressed:
                    break
            fq, dm = struct.unpack_from("<HH", data, i * 4)
            play_fq = int(fq * octave_mul) if fq > 0 else 0
            # MLT-5020 谐振在 4kHz，原始 247..1319Hz 偏低：升八度并用 50% 方波 (512) 显著提升响度
            if (not hal.muted) and play_fq > 0:
                hal.bz_pwm.freq(play_fq)
                hal.bz_pwm.duty(512)
                if dm >= 24:
                    stopped, armed = _sleep_check_stop(hal, dm - 6, stop_on_btn, armed)
                    hal.bz_pwm.duty(0)
                    if stopped:
                        break
                    stopped, armed = _sleep_check_stop(hal, 6, stop_on_btn, armed)
                else:
                    stopped, armed = _sleep_check_stop(hal, dm, stop_on_btn, armed)
                if stopped:
                    break
            else:
                hal.bz_pwm.duty(0)
                stopped, armed = _sleep_check_stop(hal, dm, stop_on_btn, armed)
                if stopped:
                    break
    finally:
        hal.bz_pwm.duty(0)


def play_bad_apple_synced(hal, fps=10.0, max_sec=219, octave_mul=2):
    """复用 BA01 原生预打包帧直写屏幕 RAM，同步播放 BZ1 方波主旋律（松开触发键后任意键退出）。"""
    import bad_apple
    stream = None
    try:
        vf = open(VIDEO_PATH, "rb")
        mf = open(MELODY_PATH, "rb")
    except OSError:
        return False
    epd = hal.epd
    try:
        hdr = vf.read(14)
        magic, vid_w, vid_h, enc_fps_x10, frame_count, frame_bytes = struct.unpack("<4sHHHHH", hdr)
        if magic != b"BA01":
            return False
        m_hdr = mf.read(6)
        _, n_notes = struct.unpack("<4sH", m_hdr)
        m_data = mf.read()
        mf.close()

        r3a, r3b, tp, _, _ = bad_apple.calc_timing(f"{fps:.1f}", "zif", sustain=True)
        lut = bad_apple._build_lut("zif", tp)
        y0 = (epd.phys_h - vid_w) // 2
        y1 = y0 + vid_w - 1

        # 清屏并进入差分快刷窗口
        epd.fill(0)
        epd.display_full_2()
        epd._send_cmd(0x3C); epd._send_data(0x80)
        epd._send_cmd(0x3A); epd._send_data(r3a)
        epd._send_cmd(0x3B); epd._send_data(r3b)
        epd._send_cmd(0x32); epd._send_bytes(lut)
        bad_apple._set_video_window(epd, y0, y1)
        epd.power_on()

        cur = bytearray(b"\xFF" * frame_bytes)
        inv = bytearray(b"\xFF" * frame_bytes)
        delta = bytearray(frame_bytes)
        mv_delta = memoryview(delta)
        stream = deflate.DeflateIO(vf, deflate.ZLIB)

        note_idx = 0
        t_start = time.ticks_ms()
        note_end_ms = t_start
        decoded_idx = -1
        period_ms = int(1000.0 / fps)
        next_frame_ms = t_start
        armed = (hal.sw2.value() == 1 and hal.sw3.value() == 1)

        while True:
            pressed = (hal.sw2.value() == 0 or hal.sw3.value() == 0)
            if not armed:
                if not pressed:
                    armed = True
            elif pressed:
                break
            now = time.ticks_ms()
            elapsed = time.ticks_diff(now, t_start)
            if elapsed >= max_sec * 1000:
                break
            # 实时推进方波音符（升八度 + 50% 占空比适配 MLT-5020）
            while note_idx < n_notes and time.ticks_diff(now, note_end_ms) >= 0:
                fq, dm = struct.unpack_from("<HH", m_data, note_idx * 4)
                note_idx += 1
                if (not hal.muted) and fq > 0:
                    hal.bz_pwm.freq(int(fq * octave_mul))
                    hal.bz_pwm.duty(512)
                else:
                    hal.bz_pwm.duty(0)
                note_end_ms = time.ticks_add(note_end_ms, dm)

            if time.ticks_diff(now, next_frame_ms) < 0:
                time.sleep_ms(4)
                continue
            target_idx = (elapsed * enc_fps_x10) // 10000
            if target_idx >= frame_count:
                break
            ok = True
            while decoded_idx < target_idx:
                if not bad_apple._read_exact(stream, mv_delta):
                    ok = False
                    break
                for k in range(frame_bytes):
                    cur[k] ^= delta[k]
                decoded_idx += 1
            if not ok:
                break
            for k in range(frame_bytes):
                inv[k] = cur[k] ^ 0xFF
            bad_apple._wr_win(epd, 0x26, y0, inv)
            bad_apple._wr_win(epd, 0x24, y0, cur)
            epd._send_cmd(0x22); epd._send_data(0x0C); epd._send_cmd(0x20)
            epd._wait_busy(poll_ms=2)
            next_frame_ms = time.ticks_add(now, period_ms)
        return True
    finally:
        hal.bz_pwm.duty(0)
        if stream is not None:
            try:
                stream.close()
            except Exception:
                pass
        try:
            vf.close()
        except Exception:
            pass
        try:
            epd.init_hw()
        except Exception:
            pass
