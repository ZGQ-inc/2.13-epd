# Open 2.13" E-Badge V3 — Crowdfunding Showcase OS Demo (MicroPython)
# 按键逻辑（随自动旋转 180° 动态对调物理左右键）：
#   短按右: 下一项/加     短按左: 上一项/减
#   长按右: 确认/执行     长按左: 返回上级
#   左右同时按: 回到主页 (Hero Clock)
import gc
import os
import time

import qr_tiny
from ebook_wifi import EBookReader, WiFiPortal, play_bad_apple_melody, play_bad_apple_synced
from games_pet import CyberPet, Game2048, ShakeOracle, TiltMaze
from hw_hal import BadgeHAL
from ui_fonts import ArkFont, big_width, draw_big, draw_huge, draw_icon, draw_small

# 15 个功能模块（3×2 分页图标主菜单，共 3 页）
MENU_ITEMS = (
    ("home", "时钟桌面", "clock"),
    ("badge", "电子工牌", "badge"),
    ("nfc", "NFC 名片", "nfc"),
    ("env", "环境光照", "env"),
    ("power", "电源管家", "power"),
    ("imu", "姿态水平", "imu"),
    ("book", "神经漫游", "book"),
    ("wifi", "热点配网", "wifi"),
    ("pet", "赛博宠物", "pet"),
    ("games", "小游戏", "game"),
    ("lab", "声光外设", "lab"),
    ("debug", "系统调试", "debug"),
    ("sec", "安全徽章", "sec"),
    ("timer", "番茄便签", "timer"),
    ("apple", "BadApple", "apple"),
)

_WDAYS = ("日", "一", "二", "三", "四", "五", "六")
_BADGE_STYLES = ("极客", "商务", "展会")
_RGB_NAMES = ("关闭", "彩虹", "青粉", "暖白", "蓝呼")
_AUX_LVLS = (0, 48, 180)
_AUX_NAMES = ("关", "低", "高")
_CHG_LED_NAMES = ("自动", "绿灯", "关")
_LAB_ITEMS = ("幻彩灯", "白灯", "蓝灯", "充灯", "蜂鸣器", "BadApple音", "马达弱", "马达中", "马达强", "心跳双", "刷新模式", "4模式演示")
_RF_MODES = (("partial", "局刷"), ("partial_invert", "局反"), ("full_1", "全1"), ("full_2", "全2"))
_GAME_MENU = (("2048", "2048 磁贴"), ("maze", "重力迷宫"), ("oracle", "摇一摇"))


class BadgeOS:
    def __init__(self):
        self.hal = BadgeHAL()
        self.ark = ArkFont("/assets/ark12.bin")
        self.pet = CyberPet()
        self.g2048 = Game2048()
        self.maze = TiltMaze()
        self.oracle = ShakeOracle()
        self.book = EBookReader(self.ark)
        self.portal = WiFiPortal()

        self.screen = "menu"
        self.menu_idx = 0
        self.badge_style = 0
        self.nfc_status = "靠近手机背面"
        self.lab_idx = 0
        self.rf_mode_idx = 1  # 默认局部反色闪烁刷新（最稳、外围不闪），可切换 4 种模式
        self.white_idx = 0
        self.blue_idx = 0
        self.vibe_alt = 0
        self.game_menu_idx = 0
        self.sec_sig = "A9F3-7C2E-B140"
        self.sec_ok = True
        self.timer_mode = 0  # 0=番茄钟, 1=待办清单
        self.timer_sec = 25 * 60
        self.timer_run = False
        self.timer_last_ms = time.ticks_ms()
        self.todo_idx = 0
        self.todos = [
            ["打样 PCB V3.1", True],
            ["拍摄众筹演示片", False],
            ["整理 16MB 资源", True],
            ["焊接 CHT40MEMS", False],
        ]
        self.debug_page = 0
        self.wifi_aps = []
        self.auto_night = False
        self.last_refresh_s = -1
        self.last_clock_min = -1
        self.dirty = True
        self.refresh_mode = "full_1"
        self.last_pwr = self.hal.read_power()
        self.last_light = self.hal.read_light()
        self.last_imu = self.hal.read_imu()
        self.last_poll_s = 0

    def boot_splash(self):
        hal = self.hal
        fg = hal.clear_fb(0)  # 纯白底高对比开场，杜绝黑底残影叠在主时钟上
        fb = hal.epd
        fb.rect(4, 4, 204, 96, fg)
        fb.rect(7, 7, 198, 90, fg)
        fb.fill_rect(7, 7, 198, 18, fg)
        self.ark.text(fb, "开源 2.13 墨水屏徽章", 38, 10, 0)
        draw_big(fb, "2.13", 68, 36, fg)
        draw_small(fb, "ESP32-C6  16MB  V3.0", 46, 66, fg)
        draw_small(fb, "BY ZGQ INC.", 72, 82, fg)
        hal.refresh("otp")
        for col in ((32, 0, 20), (0, 28, 32), (0, 36, 12), (0, 0, 0)):
            hal.set_rgb(*col)
            time.sleep_ms(100)
        hal.sfx("boot")
        hal.vibrate(45, 2)
        time.sleep_ms(450)

    def _draw_topbar(self, fb, title, fg, bg, show_bat=True):
        fb.fill_rect(0, 0, 212, 13, fg)
        self.ark.text(fb, title, 4, 0, bg, max_w=128)
        rx = 208
        if show_bat:
            soc = self.last_pwr["cw_soc"]
            rx -= 16
            fb.rect(rx, 3, 14, 7, bg)
            fb.fill_rect(rx + 14, 5, 2, 3, bg)
            bw = max(1, min(10, int(soc * 10 // 100)))
            fb.fill_rect(rx + 2, 5, bw, 3, bg)
            rx -= 3
            s_txt = "%d%%" % soc
            sw = len(s_txt) * 6
            rx -= sw
            draw_small(fb, s_txt, rx, 3, bg)
            rx -= 4
            if self.last_pwr["charging"]:
                draw_small(fb, "+", rx - 4, 3, bg)
                rx -= 8
        if self.hal.muted:
            draw_small(fb, "M", rx - 6, 3, bg)
            rx -= 9
        if self.hal.auto_rotate:
            draw_small(fb, "A", rx - 6, 3, bg)

    def _go(self, screen, mode="full_1"):
        if self.screen == "wifi" and screen != "wifi":
            self.portal.stop()
        self.screen = screen
        self.refresh_mode = mode
        self.dirty = True
        if screen == "wifi":
            self.portal.start()
        elif screen == "debug":
            self.wifi_aps = self.hal.scan_wifi()

    def _handle_event(self, ev):
        hal = self.hal
        sc = self.screen
        if ev == "ROTATE":
            self.dirty = True
            self.refresh_mode = "full_1"
            return
        if ev == "HOME":
            self._go("home", "full_1")
            return
        if ev == "NFC" and sc not in ("pet",):
            hal.sfx("win")
            hal.flash_rgb(0, 12, 36, 180)
            hal.vibrate(55, 5)
            self.nfc_status = "已读 #%d! 谢谢碰触" % hal.nfc_taps
            if sc == "nfc":
                self.dirty = True
                self.refresh_mode = "partial"
            return

        if sc == "home":
            if ev in ("R", "L", "OK"):
                self._go("menu", "full_1")
            elif ev == "BACK":
                hal.invert = not hal.invert
                self.dirty = True
                self.refresh_mode = "otp"
            elif ev == "SHAKE":
                self.oracle.trigger()
                self._go("oracle", "full_1")
            return

        if sc == "menu":
            n = len(MENU_ITEMS)
            old_page = self.menu_idx // 6
            if ev == "R":
                self.menu_idx = (self.menu_idx + 1) % n
                new_page = self.menu_idx // 6
                self.dirty = True
                self.refresh_mode = "full_1" if (new_page != old_page) else _RF_MODES[self.rf_mode_idx][0]
            elif ev == "L":
                self.menu_idx = (self.menu_idx - 1) % n
                new_page = self.menu_idx // 6
                self.dirty = True
                self.refresh_mode = "full_1" if (new_page != old_page) else _RF_MODES[self.rf_mode_idx][0]
            elif ev == "OK":
                target = MENU_ITEMS[self.menu_idx][0]
                if target == "apple":
                    self._run_bad_apple()
                else:
                    self._go(target, "full_2" if target == "badge" else "full_1")
            elif ev == "BACK":
                self._go("home", "full_1")
            return

        if sc == "badge":
            if ev == "R":
                self.badge_style = (self.badge_style + 1) % 3
                self.dirty = True; self.refresh_mode = "full_2"
            elif ev == "L":
                self.badge_style = (self.badge_style - 1) % 3
                self.dirty = True; self.refresh_mode = "full_2"
            elif ev == "OK":
                hal.invert = not hal.invert
                self.dirty = True; self.refresh_mode = "full_2"
            elif ev == "BACK":
                self._go("menu", "full_2")
            return

        if sc == "nfc":
            if ev == "OK":
                ok = hal.write_nfc_url("github.com/ZGQ-inc/2.13-epd")
                self.nfc_status = "NDEF 写入成功!" if ok else "写入失败"
                hal.flash_rgb(0, 32, 8, 180)
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "BACK":
                self._go("menu", "full_1")
            return

        if sc == "env":
            if ev == "OK":
                self.auto_night = not self.auto_night
                self.dirty = True; self.refresh_mode = "partial"
            elif ev in ("R", "L"):
                self.last_light = hal.read_light()
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "BACK":
                self._go("menu", "full_1")
            return

        if sc == "power":
            if ev == "OK":
                hal.set_otg(not hal.otg_on)
                hal.flash_rgb(36, 18, 0, 150)
                self.last_pwr = hal.read_power()
                self.dirty = True; self.refresh_mode = "partial"
            elif ev in ("R", "L"):
                self.last_pwr = hal.read_power()
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "BACK":
                self._go("menu", "full_1")
            return

        if sc == "imu":
            if ev == "OK":
                hal.auto_rotate = not hal.auto_rotate
                self.dirty = True; self.refresh_mode = "partial"
            elif ev in ("R", "L"):
                self.last_imu = hal.read_imu()
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "BACK":
                self._go("menu", "full_1")
            return

        if sc == "book":
            if ev == "R":
                self.book.next_page()
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "L":
                self.book.prev_page()
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "OK":
                self.book.next_chapter()
                self.dirty = True; self.refresh_mode = "full_1"
            elif ev == "BACK":
                self._go("menu", "full_1")
            return

        if sc == "wifi":
            if ev == "BACK":
                self._go("menu", "full_1")
            elif ev in ("R", "OK"):
                self.dirty = True; self.refresh_mode = "partial"
            return

        if sc == "pet":
            if self.pet.react_event(ev):
                self.dirty = True; self.refresh_mode = "partial"
                return
            if ev == "R":
                self.pet.action_idx = (self.pet.action_idx + 1) % 4
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "L":
                self.pet.action_idx = (self.pet.action_idx - 1) % 4
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "OK":
                self.pet.act(hal)
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "BACK":
                self._go("menu", "full_1")
            return

        if sc == "games":
            if ev == "R":
                self.game_menu_idx = (self.game_menu_idx + 1) % len(_GAME_MENU)
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "L":
                self.game_menu_idx = (self.game_menu_idx - 1) % len(_GAME_MENU)
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "OK":
                self._go(_GAME_MENU[self.game_menu_idx][0], "full_1")
            elif ev == "BACK":
                self._go("menu", "full_1")
            return

        if sc == "2048":
            if ev == "R":
                self.g2048.dir_idx = (self.g2048.dir_idx + 1) % 4
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "L":
                self.g2048.dir_idx = (self.g2048.dir_idx - 1) % 4
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "OK":
                if self.g2048.over:
                    self.g2048.reset()
                else:
                    td = self.g2048.dir_from_imu(hal.read_imu())
                    d = td if td is not None else self.g2048.dir_idx
                    self.g2048.dir_idx = d
                    self.g2048.move(d)
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "SHAKE":
                self.g2048.reset()
                self.dirty = True; self.refresh_mode = "full_1"
            elif ev == "BACK":
                self._go("games", "full_1")
            return

        if sc == "maze":
            if ev == "R":
                self.maze.dir_idx = (self.maze.dir_idx + 1) % 4
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "L":
                self.maze.dir_idx = (self.maze.dir_idx - 1) % 4
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "OK":
                imu = hal.read_imu()
                td = self.g2048.dir_from_imu(imu)
                d = td if td is not None else self.maze.dir_idx
                self.maze.dir_idx = d
                self.maze.roll(d)
                if self.maze.won:
                    hal.sfx("win"); hal.flash_rgb(0, 36, 12, 220)
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "BACK":
                self._go("games", "full_1")
            return

        if sc == "oracle":
            if ev == "R":
                self.oracle.mode = (self.oracle.mode + 1) % 3
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "L":
                self.oracle.mode = (self.oracle.mode - 1) % 3
                self.dirty = True; self.refresh_mode = "partial"
            elif ev in ("OK", "SHAKE"):
                self.oracle.trigger()
                hal.flash_rgb(24, 10, 32, 140)
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "BACK":
                self._go("games", "full_1")
            return

        if sc == "lab":
            if ev == "R":
                self.lab_idx = (self.lab_idx + 1) % len(_LAB_ITEMS)
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "L":
                self.lab_idx = (self.lab_idx - 1) % len(_LAB_ITEMS)
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "OK":
                self._trigger_lab()
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "BACK":
                self._go("menu", "full_1")
            return

        if sc == "debug":
            if ev in ("R", "L"):
                self.debug_page = 1 - self.debug_page
                if self.debug_page == 1:
                    self.wifi_aps = hal.scan_wifi()
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "OK":
                hal.auto_rotate = not hal.auto_rotate
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "BACK":
                self._go("menu", "full_1")
            return

        if sc == "sec":
            if ev == "OK":
                import uhashlib, ubinascii
                h = uhashlib.sha256(str(time.ticks_ms()).encode()).digest()
                hx = ubinascii.hexlify(h).decode().upper()
                self.sec_sig = "%s-%s-%s" % (hx[:4], hx[4:8], hx[8:12])
                self.sec_ok = True
                hal.flash_rgb(0, 32, 12, 160)
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "BACK":
                self._go("menu", "full_1")
            return

        if sc == "timer":
            if ev == "L":
                self.timer_mode = 1 - self.timer_mode
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "R":
                if self.timer_mode == 0:
                    self.timer_sec = 25 * 60
                    self.timer_run = False
                else:
                    self.todo_idx = (self.todo_idx + 1) % len(self.todos)
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "OK":
                if self.timer_mode == 0:
                    self.timer_run = not self.timer_run
                    self.timer_last_ms = time.ticks_ms()
                else:
                    self.todos[self.todo_idx][1] = not self.todos[self.todo_idx][1]
                self.dirty = True; self.refresh_mode = "partial"
            elif ev == "BACK":
                self._go("menu", "full_1")
            return

    def _trigger_lab(self):
        hal = self.hal
        i = self.lab_idx
        if i == 0:
            hal.rgb_mode = (hal.rgb_mode + 1) % len(_RGB_NAMES)
            if hal.rgb_mode == 0:
                hal.set_rgb(0, 0, 0)
        elif i == 1:
            self.white_idx = (self.white_idx + 1) % len(_AUX_LVLS)
            hal.set_aux_leds(white_on=_AUX_LVLS[self.white_idx])
        elif i == 2:
            self.blue_idx = (self.blue_idx + 1) % len(_AUX_LVLS)
            hal.set_aux_leds(blue_on=_AUX_LVLS[self.blue_idx])
        elif i == 3:
            hal.set_chg_led_mode((hal.chg_led_mode + 1) % len(_CHG_LED_NAMES))
        elif i == 4:
            hal.sfx("win")
        elif i == 5:
            play_bad_apple_melody(hal, stop_on_btn=True, max_sec=26, skip_leading_silence=True)
        elif i == 6:
            hal.vibrate(140, 1)
        elif i == 7:
            hal.vibrate(140, 2)
        elif i == 8:
            hal.vibrate(140, 3)
        elif i == 9:
            hal.vibrate(0, 4 if self.vibe_alt == 0 else 5)
            self.vibe_alt = 1 - self.vibe_alt
        elif i == 10:
            self.rf_mode_idx = (self.rf_mode_idx + 1) % len(_RF_MODES)
            self.refresh_mode = _RF_MODES[self.rf_mode_idx][0]
        elif i == 11:
            self._demo_4_modes()

    def _demo_4_modes(self):
        hal = self.hal
        epd = hal.epd
        # 依次演示 epd2in13.py 的全部 4 种标准模式：full_1 / partial / partial_invert / full_2
        fg = hal.clear_fb(0)
        epd.rect(0, 0, 212, 104, fg)
        self.ark.text(epd, "1: 全刷1次 (full_1)", 10, 10, fg)
        hal.refresh("full_1")
        time.sleep_ms(700)

        for step in (1, 2, 3):
            epd.fill_rect(10, 34, 192, 54, 0)
            self.ark.text(epd, "4: 局部刷新 (partial)", 10, 36, fg)
            epd.rect(10, 58, 192, 18, fg)
            epd.fill_rect(12, 60, step * 62, 14, fg)
            hal.refresh("partial")
            time.sleep_ms(300)

        epd.fill_rect(10, 34, 192, 54, 0)
        self.ark.text(epd, "3: 局部反色 (invert)", 10, 36, fg)
        epd.rect(10, 58, 192, 18, fg)
        self.ark.text(epd, "外围不闪 / 框内清残影", 28, 61, fg)
        hal.refresh("partial_invert")
        time.sleep_ms(900)

        hal.clear_fb(0)
        epd.rect(0, 0, 212, 104, fg)
        self.ark.text(epd, "2: 全刷2次 (full_2 OK)", 26, 46, fg)
        hal.refresh("full_2")
        time.sleep_ms(900)
        self.dirty = True
        self.refresh_mode = "full_1"

    def _run_bad_apple(self):
        hal = self.hal
        fg = hal.clear_fb(0)
        self.ark.text(hal.epd, "Bad Apple!! 启动中", 42, 34, fg)
        self.ark.text(hal.epd, "任意键退出播放", 56, 54, fg)
        hal.refresh("full_1")
        hal.epd_power(True)
        try:
            hal.epd.init_hw()
            ok = play_bad_apple_synced(hal, fps=10.0, max_sec=219)
            if not ok:
                play_bad_apple_melody(hal, stop_on_btn=True, max_sec=30, skip_leading_silence=True)
            hal.epd.sleep()
        finally:
            hal.epd_power(False)
        hal._cached_prev = None
        self._go("menu", "otp")

    # ===== 渲染各页面 =====
    def render(self):
        hal = self.hal
        fb = hal.epd
        fg = hal.clear_fb()
        bg = 0 if fg == 1 else 1
        sc = self.screen
        rt = hal.read_rtc()
        env = hal.read_env()

        if sc == "home":
            self._draw_topbar(fb, "2.13 E-BADGE", fg, bg)
            hhmm = "%02d:%02d" % (rt["hour"], rt["minute"])
            draw_huge(fb, hhmm, 6, 20, fg)
            self.ark.text(fb, "%04d-%02d-%02d 星期%s" % (rt["year"], rt["month"], rt["day"], _WDAYS[rt["wday"] % 7]), 8, 60, fg)
            # 底部快捷条
            fb.fill_rect(6, 76, 200, 1, fg)
            self.ark.text(fb, "%.1fC %d%%" % (env["temp"], env["rh"]), 8, 82, fg)
            draw_small(fb, "LUX:%d" % self.last_light["lux"], 82, 85, fg)
            self.ark.text(fb, "短按菜单", 148, 82, fg)
            # 右侧垂直卡片
            fb.rect(134, 18, 72, 54, fg)
            draw_small(fb, "BAT", 140, 22, fg)
            draw_big(fb, "%d" % self.last_pwr["cw_soc"], 140, 32, fg)
            draw_small(fb, "%", 174, 44, fg)
            draw_small(fb, "%dMV" % (self.last_pwr["cw_v"] or self.last_pwr["vbat"]), 140, 59, fg)

        elif sc == "menu":
            page = self.menu_idx // 6
            pages = (len(MENU_ITEMS) + 5) // 6
            self._draw_topbar(fb, "主菜单 %d/%d" % (page + 1, pages), fg, bg)
            start = page * 6
            for k in range(6):
                idx = start + k
                if idx >= len(MENU_ITEMS):
                    break
                _, label, icon = MENU_ITEMS[idx]
                col = k % 3
                row = k // 3
                x = 4 + col * 69
                y = 16 + row * 43
                sel = (idx == self.menu_idx)
                if sel:
                    fb.fill_rect(x, y, 66, 40, fg)
                    draw_icon(fb, icon, x + 25, y + 4, bg)
                    tw = self.ark.text_width(label)
                    self.ark.text(fb, label, x + (66 - tw) // 2, y + 23, bg)
                else:
                    fb.rect(x, y, 66, 40, fg)
                    draw_icon(fb, icon, x + 25, y + 4, fg)
                    tw = self.ark.text_width(label)
                    self.ark.text(fb, label, x + (66 - tw) // 2, y + 23, fg)

        elif sc == "badge":
            st = self.badge_style
            if st == 0:  # 极客黑底
                fb.fill(fg)
                self.ark.text(fb, "ZGQ Inc.", 10, 12, bg)
                draw_small(fb, "OPEN HARDWARE", 10, 30, bg)
                fb.fill_rect(10, 42, 108, 2, bg)
                self.ark.text(fb, "开源墨水屏徽章", 10, 50, bg)
                draw_small(fb, "ESP32-C6 / 16MB", 10, 68, bg)
                draw_small(fb, "SCAN GITHUB >>", 10, 84, bg)
                qr_tiny.draw_qr(fb, "https://github.com/ZGQ-inc/2.13-epd", 132, 18, scale=2, quiet=2)
            elif st == 1:  # 商务白底
                fb.fill(bg)
                fb.fill_rect(0, 0, 128, 104, bg)
                fb.fill_rect(0, 0, 8, 104, fg)
                self.ark.text(fb, "ZGQ Inc.", 16, 14, fg)
                self.ark.text(fb, "独立硬件开发者", 16, 34, fg)
                fb.fill_rect(16, 52, 104, 1, fg)
                draw_small(fb, "2.13-EPD / C6", 16, 60, fg)
                draw_small(fb, "STYLE: %d/3" % (st + 1), 16, 82, fg)
                qr_tiny.draw_qr(fb, "https://github.com/ZGQ-inc/2.13-epd", 132, 18, scale=2, quiet=2)
            else:  # 展会挂牌
                fb.fill(bg)
                fb.rect(3, 3, 206, 98, fg)
                fb.fill_rect(3, 3, 206, 20, fg)
                self.ark.text(fb, "MAKER EXPO 2026", 12, 7, bg)
                self.ark.text(fb, "参展证 / PASS", 124, 7, bg)
                self.ark.text(fb, "你好，我是", 12, 32, fg)
                self.ark.text(fb, "ZGQ Inc.", 12, 50, fg)
                draw_small(fb, "2.13 E-BADGE V3", 12, 72, fg)
                qr_tiny.draw_qr(fb, "https://github.com/ZGQ-inc/2.13-epd", 134, 28, scale=2, quiet=2)

        elif sc == "nfc":
            self._draw_topbar(fb, "NFC 一碰名片", fg, bg)
            # 像素波纹
            cx, cy = 40, 56
            for r in (8, 16, 24, 32):
                fb.rect(cx - r, cy - r, r * 2, r * 2, fg)
            draw_icon(fb, "nfc", cx - 8, cy - 8, fg)
            self.ark.text(fb, self.nfc_status, 84, 24, fg, max_w=122)
            draw_small(fb, "UID:", 84, 46, fg)
            draw_small(fb, hal.read_nfc_uid()[:14], 84, 56, fg)
            draw_small(fb, "TAPS:%d" % hal.nfc_taps, 84, 70, fg)
            fb.fill_rect(84, 82, 118, 14, fg)
            self.ark.text(fb, "长右写入URL名片", 92, 83, bg)

        elif sc == "env":
            self._draw_topbar(fb, "环境与光照", fg, bg)
            draw_small(fb, "TEMP", 8, 18, fg)
            draw_big(fb, "%.1f" % env["temp"], 8, 28, fg)
            draw_small(fb, "C", 68, 40, fg)
            draw_small(fb, "HUM", 86, 18, fg)
            draw_big(fb, "%d%%" % env["rh"], 86, 28, fg)
            draw_small(fb, "LUX", 150, 18, fg)
            draw_big(fb, str(self.last_light["lux"]), 150, 28, fg)
            fb.fill_rect(6, 56, 200, 1, fg)
            # 光照条形图
            lux = self.last_light["lux"]
            fb.rect(8, 63, 142, 12, fg)
            bw = min(138, max(2, int(lux * 138 // 500)))
            fb.fill_rect(10, 65, bw, 8, fg)
            mood = "明亮" if lux > 150 else ("舒适" if lux > 20 else "偏暗")
            self.ark.text(fb, mood, 158, 63, fg)
            self.ark.text(fb, "自动暗夜:" + ("开" if self.auto_night else "关"), 8, 82, fg)
            draw_small(fb, "CH0:%d CH1:%d" % (self.last_light["ch0"], self.last_light["ch1"]), 108, 85, fg)

        elif sc == "power":
            p = self.last_pwr
            self._draw_topbar(fb, "电源与快充管家", fg, bg)
            # 大电池进度条
            fb.rect(8, 19, 102, 26, fg)
            fb.fill_rect(110, 26, 4, 12, fg)
            fw = max(2, min(96, int(p["cw_soc"] * 96 // 100)))
            fb.fill_rect(11, 22, fw, 20, fg)
            draw_big(fb, "%d%%" % p["cw_soc"], 122, 21, fg)
            draw_small(fb, "VBUS:%dMV  VSYS:%dMV" % (p["vbus"], p["vsys"]), 8, 52, fg)
            draw_small(fb, "VBAT:%dMV  ICHG:%dMA" % (p["cw_v"] or p["vbat"], p["ichg"]), 8, 63, fg)
            draw_small(fb, "TS:%.1f%%  T:%.1fC" % (p["ts"], p["cw_temp"]), 8, 74, fg)
            st = "充电中" if p["charging"] else ("外接供电" if p["pg"] else "电池放电")
            self.ark.text(fb, st, 8, 86, fg)
            fb.fill_rect(110, 84, 96, 15, fg if hal.otg_on else bg)
            fb.rect(110, 84, 96, 15, fg)
            self.ark.text(fb, "5V OTG:" + ("开" if hal.otg_on else "关"), 118, 85, bg if hal.otg_on else fg)

        elif sc == "imu":
            im = self.last_imu
            self._draw_topbar(fb, "6轴姿态水平仪", fg, bg)
            # 气泡水平仪圆框 (r=34)
            cx, cy = 54, 58
            fb.rect(cx - 36, cy - 36, 72, 72, fg)
            fb.hline(cx - 34, cy, 68, fg)
            fb.vline(cx, cy - 34, 68, fg)
            bx = cx + max(-28, min(28, int(im["ay"] * 30)))
            by = cy + max(-28, min(28, int(im["ax"] * 30)))
            fb.fill_rect(bx - 5, by - 5, 10, 10, fg)
            draw_small(fb, "ROLL :%+.1f" % im["roll"], 102, 20, fg)
            draw_small(fb, "PITCH:%+.1f" % im["pitch"], 102, 31, fg)
            draw_small(fb, "|A|  :%.2fG" % im["mag"], 102, 42, fg)
            draw_small(fb, "TEMP :%.1fC" % im["temp"], 102, 53, fg)
            draw_small(fb, "ROT  :%d" % hal.rotation, 102, 64, fg)
            fb.fill_rect(102, 77, 102, 16, fg if hal.auto_rotate else bg)
            fb.rect(102, 77, 102, 16, fg)
            self.ark.text(fb, "自动旋转:" + ("开" if hal.auto_rotate else "关"), 108, 79, bg if hal.auto_rotate else fg)

        elif sc == "book":
            fb.fill_rect(0, 0, 212, 13, fg)
            self.book.draw(fb, fg, bg)

        elif sc == "wifi":
            self._draw_topbar(fb, "热点扫码配网", fg, bg)
            self.portal.draw(fb, self.ark, fg, bg)

        elif sc == "pet":
            self._draw_topbar(fb, "赛博电子宠物", fg, bg)
            self.pet.draw(fb, self.ark, fg, bg, self.last_pwr, self.last_light["lux"])

        elif sc == "games":
            self._draw_topbar(fb, "小游戏中心", fg, bg)
            for i, (k, nm) in enumerate(_GAME_MENU):
                y = 20 + i * 26
                if i == self.game_menu_idx:
                    fb.fill_rect(14, y, 184, 21, fg)
                    self.ark.text(fb, "► " + nm, 26, y + 4, bg)
                else:
                    fb.rect(14, y, 184, 21, fg)
                    self.ark.text(fb, "  " + nm, 26, y + 4, fg)

        elif sc == "2048":
            self._draw_topbar(fb, "2048 磁贴", fg, bg)
            self.g2048.draw(fb, self.ark, fg, bg)

        elif sc == "maze":
            self._draw_topbar(fb, "重力滚球迷宫", fg, bg)
            self.maze.draw(fb, self.ark, fg, bg)

        elif sc == "oracle":
            self._draw_topbar(fb, "摇一摇决策", fg, bg)
            self.oracle.draw(fb, self.ark, fg, bg)

        elif sc == "lab":
            self._draw_topbar(fb, "声光触感测试", fg, bg)
            page = self.lab_idx // 6
            start = page * 6
            for k in range(6):
                idx = start + k
                if idx >= len(_LAB_ITEMS):
                    break
                nm = _LAB_ITEMS[idx]
                if idx == 0:
                    nm = "灯:" + _RGB_NAMES[hal.rgb_mode]
                elif idx == 1:
                    nm = "白灯:" + _AUX_NAMES[self.white_idx]
                elif idx == 2:
                    nm = "蓝灯:" + _AUX_NAMES[self.blue_idx]
                elif idx == 3:
                    nm = "充灯:" + _CHG_LED_NAMES[hal.chg_led_mode]
                elif idx == 9:
                    nm = "心跳震" if self.vibe_alt == 0 else "双震动"
                elif idx == 10:
                    nm = "刷:" + _RF_MODES[self.rf_mode_idx][1]
                col = k % 3
                row = k // 3
                x = 4 + col * 69
                y = 18 + row * 34
                if idx == self.lab_idx:
                    fb.fill_rect(x, y, 66, 30, fg)
                    tw = self.ark.text_width(nm)
                    self.ark.text(fb, nm, x + (66 - tw) // 2, y + 9, bg)
                else:
                    fb.rect(x, y, 66, 30, fg)
                    tw = self.ark.text_width(nm)
                    self.ark.text(fb, nm, x + (66 - tw) // 2, y + 9, fg)
            self.ark.text(fb, "长右触发当前项", 60, 88, fg)

        elif sc == "debug":
            self._draw_topbar(fb, "系统调试 %d/2" % (self.debug_page + 1), fg, bg)
            if self.debug_page == 0:
                gc.collect()
                mf = gc.mem_free() // 1024
                ma = gc.mem_alloc() // 1024
                st = os.statvfs("/")
                vtot = (st[0] * st[2]) // 1024
                vfree = (st[0] * st[3]) // 1024
                fl = hal.flash_info
                draw_small(fb, "RAM FREE:%dKB USED:%dKB" % (mf, ma), 6, 18, fg)
                draw_small(fb, "VFS:%d/%dKB FREE" % (vfree, vtot), 6, 28, fg)
                draw_small(fb, "EXT:W25Q128 %s 16MB" % fl["jedec"], 6, 38, fg)
                # 16MB 分区条（示意规划：字库/图库/视频/OTA/日志）
                fb.rect(6, 49, 200, 10, fg)
                for px in (46, 86, 126, 166):
                    fb.vline(px, 49, 10, fg)
                draw_small(fb, "FONT  IMG  VID  OTA  LOG", 10, 62, fg)
                draw_small(fb, "CPU:160M DIE:%dC UP:%dS" % (hal.die_temp(), hal.uptime_s()), 6, 74, fg)
                draw_small(fb, "I2C:" + " ".join("%02X" % d for d in hal.devs), 6, 85, fg)
            else:
                draw_small(fb, "WIFI SCAN (TOP 5)", 6, 18, fg)
                if not self.wifi_aps:
                    self.ark.text(fb, "未扫到热点", 6, 34, fg)
                for i, (ssid, rssi) in enumerate(self.wifi_aps):
                    y = 30 + i * 12
                    draw_small(fb, "%s" % ssid[:18], 6, y, fg)
                    draw_small(fb, "%dDB" % rssi, 168, y, fg)
                draw_small(fb, "AUTO-ROT:%s" % ("ON" if hal.auto_rotate else "OFF"), 6, 92, fg)

        elif sc == "sec":
            self._draw_topbar(fb, "安全身份徽章", fg, bg)
            draw_icon(fb, "sec", 14, 28, fg, scale=2)
            self.ark.text(fb, "ECC-P256 已就绪", 60, 22, fg)
            draw_small(fb, "ALG: ECDSA / SHA256", 60, 40, fg)
            draw_small(fb, "SIG: " + self.sec_sig, 60, 52, fg)
            fb.fill_rect(60, 68, 140, 18, fg)
            self.ark.text(fb, "长右执行验签挑战", 72, 71, bg)

        elif sc == "timer":
            self._draw_topbar(fb, "番茄专注" if self.timer_mode == 0 else "待办清单", fg, bg)
            if self.timer_mode == 0:
                mm = self.timer_sec // 60
                ss = self.timer_sec % 60
                draw_huge(fb, "%02d:%02d" % (mm, ss), 32, 22, fg)
                fb.rect(12, 62, 188, 10, fg)
                done = int((1500 - self.timer_sec) * 184 // 1500)
                if done > 0:
                    fb.fill_rect(14, 64, min(184, done), 6, fg)
                self.ark.text(fb, "运行中" if self.timer_run else "已暂停", 14, 80, fg)
                draw_small(fb, "L:TODO R:RST OK:RUN", 82, 83, fg)
            else:
                for i, (txt, done) in enumerate(self.todos):
                    y = 18 + i * 20
                    if i == self.todo_idx:
                        fb.fill_rect(6, y, 200, 17, fg)
                        fb.rect(10, y + 3, 11, 11, bg)
                        if done:
                            fb.fill_rect(12, y + 5, 7, 7, bg)
                        self.ark.text(fb, txt, 26, y + 2, bg)
                    else:
                        fb.rect(10, y + 3, 11, 11, fg)
                        if done:
                            fb.fill_rect(12, y + 5, 7, 7, fg)
                        self.ark.text(fb, txt, 26, y + 2, fg)

        hal.refresh(self.refresh_mode)
        self.dirty = False

    def run(self):
        # 开机直接进入主菜单，首帧走原厂 OTP 波形确保纯白无残影
        self.screen = "menu"
        self.dirty = True
        self.refresh_mode = "otp"
        self.hal.sfx("boot")
        self.hal.vibrate(35, 2)
        while True:
            ev = self.hal.poll_event()
            if ev:
                self._handle_event(ev)

            self.hal.tick_rgb()

            if self.screen == "wifi" and self.portal.poll_http(self.hal):
                self.dirty = True
                self.refresh_mode = "partial"

            # 番茄钟每秒推进
            if self.screen == "timer" and self.timer_mode == 0 and self.timer_run:
                now_ms = time.ticks_ms()
                if time.ticks_diff(now_ms, self.timer_last_ms) >= 1000:
                    self.timer_last_ms = now_ms
                    if self.timer_sec > 0:
                        self.timer_sec -= 1
                    else:
                        self.timer_run = False
                        self.hal.sfx("win")
                        self.hal.vibrate(0, 5)
                    self.dirty = True
                    self.refresh_mode = "partial"

            # 低频后台遥测（每 2 秒）
            up = self.hal.uptime_s()
            if up != self.last_poll_s and (up % 2 == 0):
                self.last_poll_s = up
                self.last_light = self.hal.read_light()
                self.last_imu = self.hal.read_imu()
                if up % 6 == 0:
                    self.last_pwr = self.hal.read_power()
                self.pet.decay(up)
                # 自动暗夜模式（在 env 页可开启）
                if self.auto_night:
                    want_inv = self.last_light["lux"] < 12
                    if want_inv != self.hal.invert:
                        self.hal.invert = want_inv
                        self.dirty = True
                        self.refresh_mode = "full_1"
                # 时钟分钟跳变自动刷新
                if self.screen == "home":
                    cm = self.hal.read_rtc()["minute"]
                    if cm != self.last_clock_min:
                        self.last_clock_min = cm
                        self.dirty = True
                        self.refresh_mode = "partial"
                elif self.screen in ("imu",):
                    self.dirty = True
                    self.refresh_mode = "partial"

            if self.dirty:
                self.render()
            time.sleep_ms(20)


def main():
    app = BadgeOS()
    app.run()


if __name__ == "__main__":
    main()
