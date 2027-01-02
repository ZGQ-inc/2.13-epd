# Virtual Pet (Cyber-Cat) & 3 Turn-based Mini-Games for 6-axis IMU + 2 Buttons
import json
import random
import time

from ui_fonts import draw_big, draw_pet, draw_small

PET_FILE = "/pet.json"
GAME_FILE = "/games.json"

_STAGES = ("量子蛋", "幼年猫", "赛博猫", "超频猫")
_MEALS = ("赛博拉面", "重庆火锅", "三文鱼寿司", "脆皮炸鸡", "生椰拿铁", "芝士汉堡", "鲜肉饺子", "烤冷面")

# 3 套 12×6 手工迷宫（# 墙, . 空地, S 起点, G 终点）
_MAZES = (
    (
        "############",
        "#S..#.....G#",
        "#.#.#.###.##",
        "#.#...#...##",
        "#.#####.#..#",
        "############",
    ),
    (
        "############",
        "#S#....#..G#",
        "#.#.##.#.#.#",
        "#...#..#.#.#",
        "#.#.#.##...#",
        "############",
    ),
    (
        "############",
        "#S...#.....#",
        "####.#.###.#",
        "#....#.#G#.#",
        "#.####.....#",
        "############",
    ),
)


class CyberPet:
    def __init__(self):
        self.data = {
            "hunger": 78, "mood": 82, "energy": 85, "clean": 90,
            "xp": 15, "lv": 1, "stage": 1, "days": 1,
            "actions": 0, "sleep": False, "last_tick": 0,
        }
        try:
            with open(PET_FILE) as f:
                self.data.update(json.load(f))
        except Exception:
            pass
        self.action_idx = 0
        self.msg = "状态良好!"
        self.temp_sprite = None
        self.temp_until = 0

    def save(self):
        try:
            with open(PET_FILE, "w") as f:
                json.dump(self.data, f)
        except Exception:
            pass

    def _gain_xp(self, amt):
        self.data["xp"] += amt
        self.data["actions"] += 1
        while self.data["xp"] >= 50:
            self.data["xp"] -= 50
            self.data["lv"] += 1
            if self.data["lv"] >= 6:
                self.data["stage"] = 3
            elif self.data["lv"] >= 3:
                self.data["stage"] = 2
            else:
                self.data["stage"] = 1

    def decay(self, now_s):
        last = self.data.get("last_tick", 0)
        if last == 0:
            self.data["last_tick"] = now_s
            return
        dt = now_s - last
        if dt >= 180:  # 每 3 分钟轻微衰减
            steps = min(5, dt // 180)
            self.data["last_tick"] = now_s
            if self.data["sleep"]:
                self.data["energy"] = min(100, self.data["energy"] + 4 * steps)
                self.data["hunger"] = max(10, self.data["hunger"] - steps)
            else:
                self.data["hunger"] = max(10, self.data["hunger"] - 2 * steps)
                self.data["mood"] = max(10, self.data["mood"] - steps)
                self.data["energy"] = max(10, self.data["energy"] - steps)
                self.data["clean"] = max(10, self.data["clean"] - steps)
            self.save()

    def react_event(self, ev):
        if ev == "SHAKE":
            self.data["mood"] = max(10, self.data["mood"] - 4)
            self.msg = "好晕 (@_@)!"
            self.temp_sprite = "dizzy"
            self.temp_until = time.ticks_add(time.ticks_ms(), 3000)
            self.save()
            return True
        if ev == "NFC":
            self.data["mood"] = min(100, self.data["mood"] + 12)
            self.data["hunger"] = min(100, self.data["hunger"] + 8)
            self._gain_xp(12)
            self.msg = "收到NFC礼物!"
            self.temp_sprite = "happy"
            self.temp_until = time.ticks_add(time.ticks_ms(), 3000)
            self.save()
            return True
        return False

    def act(self, hal):
        i = self.action_idx
        if i == 0:  # 喂食
            self.data["sleep"] = False
            self.data["hunger"] = min(100, self.data["hunger"] + 22)
            self.data["clean"] = max(10, self.data["clean"] - 5)
            self._gain_xp(10)
            self.msg = "真好吃! +饱食"
            self.temp_sprite = "eat"
            hal.sfx("ok"); hal.flash_rgb(0, 32, 8, 160)
        elif i == 1:  # 抚摸/玩耍
            self.data["sleep"] = False
            self.data["mood"] = min(100, self.data["mood"] + 20)
            self.data["energy"] = max(10, self.data["energy"] - 8)
            self._gain_xp(12)
            self.msg = "呼噜呼噜~ ♥"
            self.temp_sprite = "happy"
            hal.sfx("win"); hal.flash_rgb(32, 8, 24, 180)
        elif i == 2:  # 哄睡/起床
            self.data["sleep"] = not self.data["sleep"]
            if self.data["sleep"]:
                self.data["energy"] = min(100, self.data["energy"] + 15)
                self.msg = "晚安 Zzz..."
                self.temp_sprite = "sleep"
            else:
                self.msg = "早上好!"
                self.temp_sprite = "idle"
            self._gain_xp(5)
            hal.sfx("click")
        else:  # 清洗
            self.data["clean"] = 100
            self.data["mood"] = min(100, self.data["mood"] + 8)
            self._gain_xp(8)
            self.msg = "洗白白啦!"
            self.temp_sprite = "happy"
            hal.sfx("ok"); hal.flash_rgb(0, 18, 36, 160)
        self.temp_until = time.ticks_add(time.ticks_ms(), 3000)
        self.save()

    def draw(self, fb, ark, fg, bg, pwr, lux):
        if self.temp_sprite and time.ticks_diff(self.temp_until, time.ticks_ms()) > 0:
            sp = self.temp_sprite
        elif pwr["charging"]:
            sp = "charge"
            self.msg = "充电中 元气!"
        elif self.data["sleep"] or (lux < 8 and lux >= 0):
            sp = "sleep"
        elif pwr["cw_soc"] < 15 and pwr["cw_soc"] > 0:
            sp = "low"
        elif self.data["stage"] == 0:
            sp = "egg"
        elif self.data["mood"] >= 80:
            sp = "happy"
        else:
            sp = "idle"

        # 左侧角色舞台
        fb.rect(4, 17, 68, 66, fg)
        draw_pet(fb, sp, 10, 21, fg, scale=2)
        stage_name = _STAGES[min(3, self.data["stage"])]
        ark.text(fb, stage_name, 8, 86, fg)
        draw_small(fb, "LV.%d" % self.data["lv"], 48, 89, fg)

        # 右侧数值条
        bars = (
            ("饱", self.data["hunger"], 20),
            ("心", self.data["mood"], 34),
            ("力", self.data["energy"], 48),
            ("洁", self.data["clean"], 62),
        )
        for lbl, val, y in bars:
            ark.text(fb, lbl, 78, y - 2, fg)
            fb.rect(94, y + 1, 86, 8, fg)
            fw = max(0, min(82, int(val * 82 // 100)))
            if fw:
                fb.fill_rect(96, y + 3, fw, 4, fg)
            draw_small(fb, "%d" % val, 184, y + 1, fg)

        # 动作按钮栏
        acts = ("喂食", "玩耍", "哄睡" if not self.data["sleep"] else "起床", "清洗")
        for idx, nm in enumerate(acts):
            ax = 77 + idx * 33
            if idx == self.action_idx:
                fb.fill_rect(ax, 74, 32, 14, fg)
                ark.text(fb, nm, ax + 4, 75, bg)
            else:
                fb.rect(ax, 74, 32, 14, fg)
                ark.text(fb, nm, ax + 4, 75, fg)
        ark.text(fb, self.msg, 78, 90, fg, max_w=130)


class Game2048:
    def __init__(self):
        self.best = 0
        try:
            with open(GAME_FILE) as f:
                self.best = json.load(f).get("best_2048", 0)
        except Exception:
            pass
        self.reset()

    def reset(self):
        self.board = [[0] * 4 for _ in range(4)]
        self.score = 0
        self.dir_idx = 0  # 0=上,1=右,2=下,3=左
        self.over = False
        self._spawn()
        self._spawn()

    def _spawn(self):
        empties = [(r, c) for r in range(4) for c in range(4) if self.board[r][c] == 0]
        if empties:
            r, c = empties[random.getrandbits(8) % len(empties)]
            self.board[r][c] = 4 if (random.getrandbits(4) == 0) else 2

    def _slide_row(self, row):
        nz = [x for x in row if x]
        out = []
        i = 0
        gained = 0
        while i < len(nz):
            if i + 1 < len(nz) and nz[i] == nz[i + 1]:
                v = nz[i] * 2
                out.append(v)
                gained += v
                i += 2
            else:
                out.append(nz[i])
                i += 1
        while len(out) < 4:
            out.append(0)
        return out, gained

    def move(self, d):
        changed = False
        gained = 0
        b = [row[:] for row in self.board]
        if d == 3:  # 左
            for r in range(4):
                nr, g = self._slide_row(b[r])
                if nr != b[r]:
                    changed = True
                b[r] = nr; gained += g
        elif d == 1:  # 右
            for r in range(4):
                nr, g = self._slide_row(b[r][::-1])
                nr = nr[::-1]
                if nr != b[r]:
                    changed = True
                b[r] = nr; gained += g
        elif d == 0:  # 上
            for c in range(4):
                col = [b[r][c] for r in range(4)]
                nc, g = self._slide_row(col)
                if nc != col:
                    changed = True
                for r in range(4):
                    b[r][c] = nc[r]
                gained += g
        else:  # 下
            for c in range(4):
                col = [b[r][c] for r in range(4)][::-1]
                nc, g = self._slide_row(col)
                nc = nc[::-1]
                if nc != [b[r][c] for r in range(4)]:
                    changed = True
                for r in range(4):
                    b[r][c] = nc[r]
                gained += g
        if changed:
            self.board = b
            self.score += gained
            if self.score > self.best:
                self.best = self.score
                try:
                    with open(GAME_FILE, "w") as f:
                        json.dump({"best_2048": self.best}, f)
                except Exception:
                    pass
            self._spawn()
        # 判负
        if not any(0 in row for row in self.board):
            can = False
            for r in range(4):
                for c in range(4):
                    if (c < 3 and self.board[r][c] == self.board[r][c + 1]) or (r < 3 and self.board[r][c] == self.board[r + 1][c]):
                        can = True
            self.over = not can
        return changed

    def dir_from_imu(self, imu):
        ax, ay = imu["ax"], imu["ay"]
        if abs(ax) < 0.25 and abs(ay) < 0.25:
            return None
        if abs(ax) > abs(ay):
            return 1 if ax > 0 else 3
        return 2 if ay > 0 else 0

    def draw(self, fb, ark, fg, bg):
        # 左侧 4x4 棋盘 (112 x 86)
        bx, by, cw, ch = 4, 15, 29, 21
        for r in range(4):
            for c in range(4):
                x = bx + c * cw
                y = by + r * ch
                v = self.board[r][c]
                if v == 0:
                    fb.rect(x, y, cw - 1, ch - 1, fg)
                elif v >= 32:
                    fb.fill_rect(x, y, cw - 1, ch - 1, fg)
                    s = str(v)
                    draw_small(fb, s, x + (cw - 1 - len(s) * 6) // 2, y + 7, bg)
                else:
                    fb.rect(x, y, cw - 1, ch - 1, fg)
                    fb.rect(x + 1, y + 1, cw - 3, ch - 3, fg)
                    s = str(v)
                    draw_small(fb, s, x + (cw - 1 - len(s) * 6) // 2, y + 7, fg)

        # 右侧信息与方向箭头
        ark.text(fb, "2048", 126, 15, fg)
        draw_small(fb, "SCR", 126, 30, fg)
        draw_big(fb, str(self.score), 126, 39, fg)
        draw_small(fb, "HI:%d" % self.best, 126, 63, fg)
        dnames = ("↑上", "→右", "↓下", "←左")
        fb.fill_rect(126, 74, 46, 14, fg)
        ark.text(fb, dnames[self.dir_idx], 132, 75, bg)
        if self.over:
            ark.text(fb, "结束! 长右重开", 126, 90, fg)
        else:
            draw_small(fb, "L/R:DIR OK:GO", 126, 91, fg)


class TiltMaze:
    def __init__(self):
        self.lvl = 0
        self.load(0)

    def load(self, idx):
        self.lvl = idx % len(_MAZES)
        m = _MAZES[self.lvl]
        self.steps = 0
        self.won = False
        self.dir_idx = 1
        for y, row in enumerate(m):
            for x, ch in enumerate(row):
                if ch == "S":
                    self.bx, self.by = x, y
                elif ch == "G":
                    self.gx, self.gy = x, y

    def roll(self, d):
        if self.won:
            self.load(self.lvl + 1)
            return True
        dx, dy = ((0, -1), (1, 0), (0, 1), (-1, 0))[d]
        m = _MAZES[self.lvl]
        moved = False
        while True:
            nx, ny = self.bx + dx, self.by + dy
            if m[ny][nx] == "#":
                break
            self.bx, self.by = nx, ny
            moved = True
            if self.bx == self.gx and self.by == self.gy:
                self.won = True
                break
        if moved:
            self.steps += 1
        return moved

    def draw(self, fb, ark, fg, bg):
        m = _MAZES[self.lvl]
        ox, oy, cs = 10, 17, 12
        for y, row in enumerate(m):
            for x, ch in enumerate(row):
                px, py = ox + x * cs, oy + y * cs
                if ch == "#":
                    fb.fill_rect(px, py, cs, cs, fg)
                elif x == self.bx and y == self.by:
                    fb.fill_rect(px + 2, py + 2, cs - 4, cs - 4, fg)
                    fb.pixel(px + 4, py + 4, bg)
                elif ch == "G":
                    fb.rect(px + 2, py + 2, cs - 4, cs - 4, fg)
                    fb.fill_rect(px + 4, py + 4, 4, 4, fg)
        dnames = ("↑", "→", "↓", "←")
        draw_small(fb, "LV%d" % (self.lvl + 1), 160, 20, fg)
        draw_small(fb, "STP:%d" % self.steps, 160, 32, fg)
        ark.text(fb, "方向:" + dnames[self.dir_idx], 158, 44, fg)
        if self.won:
            fb.fill_rect(36, 40, 134, 22, bg)
            fb.rect(36, 40, 134, 22, fg)
            ark.text(fb, "通关! 长右下一关", 48, 45, fg)
        draw_small(fb, "TILT/LR:AIM  OK:ROLL", 10, 93, fg)


class ShakeOracle:
    def __init__(self):
        self.mode = 0  # 0=骰子, 1=硬币, 2=今天吃什么
        self.dice = 6
        self.coin = "正"
        self.meal = _MEALS[0]
        self.shakes = 0

    def trigger(self):
        self.shakes += 1
        if self.mode == 0:
            self.dice = (random.getrandbits(8) % 6) + 1
        elif self.mode == 1:
            self.coin = "正面" if (random.getrandbits(1) == 0) else "反面"
        else:
            self.meal = _MEALS[random.getrandbits(8) % len(_MEALS)]

    def draw(self, fb, ark, fg, bg):
        modes = ("骰子", "硬币", "吃什么")
        for i, nm in enumerate(modes):
            mx = 8 + i * 50
            if i == self.mode:
                fb.fill_rect(mx, 16, 46, 14, fg)
                ark.text(fb, nm, mx + 5, 17, bg)
            else:
                fb.rect(mx, 16, 46, 14, fg)
                ark.text(fb, nm, mx + 5, 17, fg)

        if self.mode == 0:
            # 48x48 大号像素骰子
            dx, dy = 26, 38
            fb.rect(dx, dy, 48, 48, fg)
            fb.rect(dx + 1, dy + 1, 46, 46, fg)
            pips = {
                1: ((24, 24),),
                2: ((13, 13), (35, 35)),
                3: ((13, 13), (24, 24), (35, 35)),
                4: ((13, 13), (35, 13), (13, 35), (35, 35)),
                5: ((13, 13), (35, 13), (24, 24), (13, 35), (35, 35)),
                6: ((13, 12), (35, 12), (13, 24), (35, 24), (13, 36), (35, 36)),
            }[self.dice]
            for px, py in pips:
                fb.fill_rect(dx + px - 4, dy + py - 4, 8, 8, fg)
            draw_big(fb, str(self.dice), 104, 48, fg)
            ark.text(fb, "摇一摇 / 长右掷", 92, 78, fg)
        elif self.mode == 1:
            fb.rect(18, 40, 62, 46, fg)
            ark.text(fb, self.coin, 37, 57, fg)
            ark.text(fb, "摇一摇抛硬币", 96, 52, fg)
            draw_small(fb, "CNT:%d" % self.shakes, 96, 70, fg)
        else:
            fb.rect(12, 42, 188, 30, fg)
            w = ark.text_width(self.meal)
            ark.text(fb, self.meal, (212 - w) // 2, 51, fg)
            ark.text(fb, "摇一摇或长右抽签!", 54, 80, fg)
