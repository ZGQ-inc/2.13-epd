# 2.13-EPD V3 (pcb_combo_v3) 硬件健康度自检与墨水屏状态演示（MicroPython）
# 用法：将本文件与 epd2in13h.py 一起放在板子根目录，执行：
#   import health_check; health_check.run()
#   health_check.run(test_led1=True)       # 额外微亮闪烁背面 WS2812B (R->G->B)
#   health_check.run(skip_cht40=False)     # 修复/换新 U7 CHT40MEMS 焊盘后开启测温湿度

import binascii
import gc
import struct
import time

import esp
import esp32
import network
from machine import I2C, Pin, SoftI2C, SPI

import epd2in13

# 现阶段默认屏蔽 U7 (CHT40MEMS, 0x44)：旧版 PCB 缺少中心 EP 焊盘且走线从芯片底部穿过，
# 易与 EP 短路或导致 SCL/SDA 异常；修复打板并换新料后可设为 False。
SKIP_CHT40 = True
SKIP_ATECC = True  # U13 (ATECC608B, 0x60) 为可选贴片器件

I2C_SDA_PIN = 8
I2C_SCL_PIN = 14
AW_RSTN_PIN = 23
FLASH_CS_PIN = 15
EPD_DIN_PIN = 18
EPD_SCK_PIN = 19
SPI_MISO_PIN = 20
EPD_DC_PIN = 21
RGB_DIN_PIN = 22

EXPECTED_I2C = {
    0x29: "LTR-303ALS-01 (U8)",
    0x44: "CHT40MEMS (U7)",
    0x51: "BM8563EHA (U9)",
    0x55: "NT3H2111 (U10)",
    0x5B: "AW9523BTQR (U11)",
    0x60: "ATECC608B (U13)",
    0x64: "CW2217BAAD (U4)",
    0x6A: "SY6970QCC (U3)",
    0x6B: "QMI8658A (U6)",
}


def _crc8_sht(data):
    crc = 0xFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (((crc << 1) ^ 0x31) & 0xFF) if (crc & 0x80) else ((crc << 1) & 0xFF)
    return crc


def check_i2c_lines():
    """先用 200us 短脉冲检测 SDA/SCL 是否短路到 GND 或 3.3V，避免持续顶死总线。"""
    sda_in = Pin(I2C_SDA_PIN, Pin.IN).value()
    scl_in = Pin(I2C_SCL_PIN, Pin.IN).value()
    sda_pu = Pin(I2C_SDA_PIN, Pin.IN, Pin.PULL_UP).value()
    scl_pu = Pin(I2C_SCL_PIN, Pin.IN, Pin.PULL_UP).value()
    sda_pd = Pin(I2C_SDA_PIN, Pin.IN, Pin.PULL_DOWN).value()
    scl_pd = Pin(I2C_SCL_PIN, Pin.IN, Pin.PULL_DOWN).value()

    sda_drv_low = 1
    scl_drv_low = 1
    if sda_in == 1 and scl_in == 1:
        sda = Pin(I2C_SDA_PIN, Pin.OPEN_DRAIN, value=1)
        scl = Pin(I2C_SCL_PIN, Pin.OPEN_DRAIN, value=1)
        time.sleep_us(200)
        sda.value(0)
        time.sleep_us(200)
        sda_drv_low = sda.value()
        sda.value(1)
        time.sleep_us(200)
        scl.value(0)
        time.sleep_us(200)
        scl_drv_low = scl.value()
        scl.value(1)

    Pin(I2C_SDA_PIN, Pin.IN)
    Pin(I2C_SCL_PIN, Pin.IN)

    ok = (sda_in == 1 and scl_in == 1 and sda_drv_low == 0 and scl_drv_low == 0)
    return {
        "ok": ok,
        "sda": (sda_in, sda_pu, sda_pd, sda_drv_low),
        "scl": (scl_in, scl_pu, scl_pd, scl_drv_low),
    }


def _check_sy6970(i2c, devs):
    res = {"ok": False, "clash": False, "vbus": 0, "vsys": 0, "vbat": 0, "ts": -1.0, "ntc_f": -1}
    if 0x6A not in devs:
        return res
    try:
        # 校验是否与 QMI8658A (SDO/SA0 浮空漂到 0x6A) 发生 I2C 线与碰撞
        if 0x6B not in devs:
            si = SoftI2C(scl=Pin(I2C_SCL_PIN), sda=Pin(I2C_SDA_PIN), freq=100000, timeout=50000)
            b0 = si.readfrom_mem(0x6A, 0x00, 1)[0]
            b1 = si.readfrom_mem(0x6A, 0x01, 1)[0]
            si.writeto(0x6A, b"\x00")
            br = si.readfrom(0x6A, 8)
            if b0 == 0x00 and b1 == 0x04 and all((x & 0xFA) == 0 for x in br):
                res["clash"] = True
                return res

        # 触发一次单次 ADC 转换（不改动充电/OTG/限流位）
        r02 = i2c.readfrom_mem(0x6A, 0x02, 1)[0]
        i2c.writeto_mem(0x6A, 0x02, bytes([r02 | 0x80]))
        for _ in range(25):
            time.sleep_ms(50)
            if (i2c.readfrom_mem(0x6A, 0x02, 1)[0] & 0x80) == 0:
                break
        sy = i2c.readfrom_mem(0x6A, 0x00, 0x15)
        r0c = i2c.readfrom_mem(0x6A, 0x0C, 1)[0]
        res["vbus"] = 2600 + (sy[0x11] & 0x7F) * 100
        res["vsys"] = 2304 + (sy[0x0F] & 0x7F) * 20
        res["vbat"] = 2304 + (sy[0x0E] & 0x7F) * 20
        res["ts"] = 21.0 + (sy[0x10] & 0x7F) * 0.465
        res["ntc_f"] = r0c & 7
        res["reg0b"] = sy[0x0B]
        res["reg0c"] = r0c
        res["ok"] = (res["ntc_f"] == 0 and 44.0 <= res["ts"] <= 74.0)
    except Exception as exc:
        res["err"] = str(exc)
    return res


def _check_cw2217(i2c, devs):
    res = {"present": 0x64 in devs, "ok": False}
    if not res["present"]:
        return res
    try:
        cid = i2c.readfrom_mem(0x64, 0x00, 1)[0]
        vraw = i2c.readfrom_mem(0x64, 0x02, 2)
        sraw = i2c.readfrom_mem(0x64, 0x04, 2)
        traw = i2c.readfrom_mem(0x64, 0x06, 1)[0]
        mode = i2c.readfrom_mem(0x64, 0x08, 1)[0]
        res["id"] = cid
        res["mode"] = mode
        res["vcell"] = ((vraw[0] << 8) | vraw[1]) * 312.5 / 1000.0
        res["soc"] = sraw[0] + sraw[1] / 256.0
        res["temp"] = -40.0 + traw / 2.0
        res["ok"] = (cid == 0xA0)
    except Exception as exc:
        res["err"] = str(exc)
    return res


def _check_qmi8658(i2c, devs):
    res = {"ok": False, "acc_g": 0.0, "temp": 0.0}
    if 0x6B not in devs:
        return res
    try:
        who = i2c.readfrom_mem(0x6B, 0x00, 1)[0]
        rev = i2c.readfrom_mem(0x6B, 0x01, 1)[0]
        # 必须先将 CTRL1 (0x02) 设为 0x40 开启 ADDR_AI，才能连读 14 字节
        i2c.writeto_mem(0x6B, 0x02, b"\x40")
        i2c.writeto_mem(0x6B, 0x03, b"\x05")  # 2g, 250Hz
        i2c.writeto_mem(0x6B, 0x04, b"\x45")  # 256dps, 250Hz
        i2c.writeto_mem(0x6B, 0x08, b"\x03")  # enable accel + gyro
        st0 = 0
        for _ in range(15):
            time.sleep_ms(30)
            st0 = i2c.readfrom_mem(0x6B, 0x2E, 1)[0]
            if st0 & 0x03:
                break
        raw = i2c.readfrom_mem(0x6B, 0x33, 14)
        tr, ax, ay, az, gx, gy, gz = struct.unpack("<hhhhhhh", raw)
        i2c.writeto_mem(0x6B, 0x08, b"\x00")
        acc_g = ((ax * ax + ay * ay + az * az) ** 0.5) / 16384.0
        res.update({
            "who": who,
            "rev": rev,
            "st0": st0,
            "temp": tr / 256.0,
            "acc": (ax / 16384.0, ay / 16384.0, az / 16384.0),
            "gyro": (gx / 128.0, gy / 128.0, gz / 128.0),
            "acc_g": acc_g,
            "ok": (who == 0x05 and (st0 & 0x03) != 0 and 0.8 <= acc_g <= 1.2),
        })
    except Exception as exc:
        res["err"] = str(exc)
    return res


def _check_cht40(i2c, devs, skip=True):
    if skip:
        return {"skipped": True, "ok": False}
    if 0x44 not in devs:
        return {"skipped": False, "ok": False}
    try:
        i2c.writeto(0x44, b"\x89")
        time.sleep_ms(10)
        sn = i2c.readfrom(0x44, 6)
        ok_sn = (_crc8_sht(sn[0:2]) == sn[2]) and (_crc8_sht(sn[3:5]) == sn[5])
        i2c.writeto(0x44, b"\xFD")
        time.sleep_ms(15)
        m = i2c.readfrom(0x44, 6)
        ok_t = _crc8_sht(m[0:2]) == m[2]
        ok_rh = _crc8_sht(m[3:5]) == m[5]
        t_c = -45.0 + 175.0 * ((m[0] << 8) | m[1]) / 65535.0
        rh = -6.0 + 125.0 * ((m[3] << 8) | m[4]) / 65535.0
        return {
            "skipped": False,
            "sn": binascii.hexlify(sn).decode(),
            "ok_sn": ok_sn,
            "temp": t_c,
            "rh": rh,
            "ok": (ok_t and ok_rh and -10 < t_c < 85 and 0 <= rh <= 105),
        }
    except Exception as exc:
        return {"skipped": False, "ok": False, "err": str(exc)}


def _check_ltr303(i2c, devs):
    res = {"ok": False, "ch0": -1, "ch1": -1}
    if 0x29 not in devs:
        return res
    try:
        pid = i2c.readfrom_mem(0x29, 0x86, 1)[0]
        mid = i2c.readfrom_mem(0x29, 0x87, 1)[0]
        i2c.writeto_mem(0x29, 0x80, b"\x01")
        time.sleep_ms(140)
        ch1 = i2c.readfrom_mem(0x29, 0x88, 2)
        ch0 = i2c.readfrom_mem(0x29, 0x8A, 2)
        i2c.writeto_mem(0x29, 0x80, b"\x00")
        res.update({
            "pid": pid,
            "mid": mid,
            "ch0": ch0[0] | (ch0[1] << 8),
            "ch1": ch1[0] | (ch1[1] << 8),
            "ok": (pid == 0xA0 and mid == 0x05),
        })
    except Exception as exc:
        res["err"] = str(exc)
    return res


def _check_rtc(i2c, devs):
    if 0x51 not in devs:
        return {"ok": False, "tick": False}
    try:
        s0 = i2c.readfrom_mem(0x51, 0x02, 1)[0] & 0x7F
        time.sleep_ms(1100)
        s1 = i2c.readfrom_mem(0x51, 0x02, 1)[0] & 0x7F
        return {"ok": s0 != s1, "tick": s0 != s1, "s0": s0, "s1": s1}
    except Exception as exc:
        return {"ok": False, "tick": False, "err": str(exc)}


def _check_nfc(i2c, devs):
    if 0x55 not in devs:
        return {"ok": False}
    try:
        i2c.writeto(0x55, b"\x00")
        time.sleep_ms(2)
        blk0 = i2c.readfrom(0x55, 16)
        return {"ok": blk0[0] == 0x04, "uid": binascii.hexlify(blk0[:7]).decode()}
    except Exception as exc:
        return {"ok": False, "err": str(exc)}


def _check_w25q128():
    cs_fl = Pin(FLASH_CS_PIN, Pin.OUT, value=1)
    spi = SPI(1, baudrate=20000000, polarity=0, phase=0,
              sck=Pin(EPD_SCK_PIN), mosi=Pin(EPD_DIN_PIN), miso=Pin(SPI_MISO_PIN))
    ok_cnt = 0
    jedec = b"\x00\x00\x00"
    uid = b""
    try:
        for _ in range(10):
            cs_fl.value(0)
            spi.write(b"\x9F")
            jedec = spi.read(3)
            cs_fl.value(1)
            if jedec == b"\xEF\x40\x18":
                ok_cnt += 1
        cs_fl.value(0)
        spi.write(b"\x4B\x00\x00\x00\x00")
        uid = spi.read(8)
        cs_fl.value(1)
    finally:
        cs_fl.value(1)
        spi.deinit()
    return {
        "jedec": jedec.hex(),
        "uid": binascii.hexlify(uid).decode(),
        "ok_cnt": ok_cnt,
        "ok": ok_cnt == 10,
    }


def _check_wifi():
    try:
        wlan = network.WLAN(network.STA_IF)
        wlan.active(True)
        aps = wlan.scan()
        wlan.active(False)
        best = max((a[3] for a in aps), default=-99)
        return {"ok": len(aps) > 0, "count": len(aps), "best_rssi": best}
    except Exception as exc:
        return {"ok": False, "count": 0, "best_rssi": -99, "err": str(exc)}


class _AWOutPin:
    def __init__(self, i2c, state_box, bit):
        self.i2c = i2c
        self.state_box = state_box
        self.mask = 1 << bit

    def value(self, v=None):
        cur = self.state_box[0]
        if v is None:
            return 1 if (cur & self.mask) else 0
        nxt = (cur | self.mask) if v else (cur & ~self.mask)
        if nxt != cur:
            self.state_box[0] = nxt
            self.i2c.writeto_mem(0x5B, 0x03, bytes([nxt]))


class _AWBusyPin:
    def __init__(self, i2c, bit, limit=800):
        self.i2c = i2c
        self.mask = 1 << bit
        self.limit = limit
        self.cnt = 0

    def value(self):
        v = 1 if (self.i2c.readfrom_mem(0x5B, 0x00, 1)[0] & self.mask) else 0
        if v:
            self.cnt += 1
            if self.cnt > self.limit:
                return 0
        else:
            self.cnt = 0
        return v


def _pulse_led1(i2c, state_box):
    import neopixel
    state_box[0] = 0xD7  # P1_5=0 (RGB ON), P1_6=1 (EPD OFF), P1_3=0 (OTG OFF)
    i2c.writeto_mem(0x5B, 0x03, bytes([state_box[0]]))
    time.sleep_ms(5)
    try:
        np = neopixel.NeoPixel(Pin(RGB_DIN_PIN, Pin.OUT), 1)
        for col in ((16, 0, 0), (0, 16, 0), (0, 0, 16), (0, 0, 0)):
            np[0] = col
            np.write()
            time.sleep_ms(220)
    finally:
        state_box[0] = 0xF7
        i2c.writeto_mem(0x5B, 0x03, bytes([state_box[0]]))


def _render_epd(i2c, state_box, report):
    state_box[0] = 0xB7  # P1_6=0 (EPD ON), P1_5=1 (RGB OFF), P1_3=0 (OTG OFF)
    i2c.writeto_mem(0x5B, 0x03, bytes([state_box[0]]))
    time.sleep_ms(30)

    Pin(FLASH_CS_PIN, Pin.OUT, value=1)
    spi = SPI(1, baudrate=4000000, polarity=0, phase=0,
              sck=Pin(EPD_SCK_PIN), mosi=Pin(EPD_DIN_PIN), miso=Pin(SPI_MISO_PIN))
    try:
        epd = epd2in13.EPD_2in13(
            spi,
            _AWOutPin(i2c, state_box, 2),
            Pin(EPD_DC_PIN, Pin.OUT, value=0),
            _AWOutPin(i2c, state_box, 4),
            _AWBusyPin(i2c, 4),
            rotation=1,
        )
        devs = report["i2c"]
        epd.fill(0)
        epd.rect(0, 0, 212, 104, 1)
        epd.fill_rect(0, 0, 212, 14, 1)
        epd.text("2.13-EPD V3  STATUS", 4, 3, 0)
        epd.text("%d/9" % len(devs), 184, 3, 0)

        def rtag(y, txt):
            epd.text(txt, 212 - 4 - len(txt) * 8, y, 1)

        epd.text("MCU:%dC WF:%dAP %ddB" % (report["die_c"], report["wifi"]["count"], report["wifi"]["best_rssi"]), 4, 17, 1)
        rtag(17, "OK" if report["wifi"]["ok"] else "!")

        fl = report["flash"]
        epd.text("FLS:8+16M %s" % fl["jedec"], 4, 27, 1)
        rtag(27, "OK" if fl["ok"] else "ER")

        epd.text("RTC:%s NFC:%s AW:%02X" % (
            "OK" if report["rtc"]["ok"] else "ER",
            "OK" if report["nfc"]["ok"] else "ER",
            report["aw_id"],
        ), 4, 37, 1)

        qmi = report["qmi"]
        epd.text("QMI(6B): %.2fg" % qmi["acc_g"], 4, 47, 1)
        rtag(47, "OK" if qmi["ok"] else "ER")

        als = report["ltr"]
        epd.text("ALS(29): %d/%d" % (als["ch0"], als["ch1"]), 4, 57, 1)
        rtag(57, "OK" if als["ok"] else "ER")

        sy = report["sy"]
        if sy["clash"]:
            epd.text("0x6A:SY6970+QMI COL", 4, 67, 1)
            rtag(67, "ER")
        else:
            epd.text("SY:%d/%dmV TS:%.0f%%" % (sy["vbus"], sy["vsys"], sy["ts"]), 4, 67, 1)
            rtag(67, "OK" if sy["ok"] else "!")

        epd.fill_rect(3, 78, 206, 1, 1)
        th = report["cht40"]
        if th["skipped"]:
            epd.text("CHT40(44): SKIPPED", 4, 82, 1)
        elif th["ok"]:
            epd.text("T/H(44): %.1fC %.0f%%" % (th["temp"], th["rh"]), 4, 82, 1)
            rtag(82, "OK")
        else:
            epd.text("CHT40(44): MISSING", 4, 82, 1)
            rtag(82, "ER")

        epd.text("I2C:" + " ".join("%02X" % d for d in devs), 4, 93, 1)

        t0 = time.ticks_ms()
        epd.display()
        disp_ms = time.ticks_diff(time.ticks_ms(), t0)
        epd.sleep()
        return disp_ms
    finally:
        spi.deinit()
        state_box[0] = 0xF7  # 关闭 EPD 与 RGB 电源，保持 OTG_EN=0
        i2c.writeto_mem(0x5B, 0x03, bytes([state_box[0]]))


def run(skip_cht40=SKIP_CHT40, skip_atecc=SKIP_ATECC, test_led1=False, update_epd=True):
    lines = check_i2c_lines()
    print("[BUS] SDA(in/pu/pd/low)={} SCL(in/pu/pd/low)={}".format(lines["sda"], lines["scl"]))

    # 无论 I2C 是否正常，都先测片内与共享 SPI Flash，便于定位故障
    fl = _check_w25q128()
    wf = _check_wifi()
    gc.collect()
    die_c = esp32.mcu_temperature()
    free_kb = gc.mem_free() // 1024
    int_mb = esp.flash_size() // (1024 * 1024)
    print("[SYS] ESP32-C6 %dMHz %dC free=%dKB int_flash=%dMB" % (160, die_c, free_kb, int_mb))
    print("[FLS] W25Q128 jedec=%s uid=%s ok=%d/10" % (fl["jedec"], fl["uid"], fl["ok_cnt"]))
    print("[WF ] %d APs best=%ddBm" % (wf["count"], wf["best_rssi"]))

    if not lines["ok"]:
        print("[ABORT] I2C 总线电气异常（SDA 或 SCL 被拉低/短到 3.3V），已跳过 I2C 扫描与刷屏")
        return {"lines": lines, "flash": fl, "wifi": wf, "die_c": die_c}

    Pin(AW_RSTN_PIN, Pin.OUT, value=1)
    time.sleep_ms(30)
    i2c100 = I2C(0, scl=Pin(I2C_SCL_PIN), sda=Pin(I2C_SDA_PIN), freq=100000)
    devs100 = i2c100.scan()
    i2c = I2C(0, scl=Pin(I2C_SCL_PIN), sda=Pin(I2C_SDA_PIN), freq=400000)
    devs = i2c.scan()
    print("[I2C] 100k=%s 400k=%s match=%s" % (
        [hex(d) for d in devs100], [hex(d) for d in devs], devs100 == devs))

    for addr, name in sorted(EXPECTED_I2C.items()):
        if skip_cht40 and addr == 0x44:
            print("  0x44 %-20s: SKIPPED" % name)
        elif skip_atecc and addr == 0x60:
            print("  0x60 %-20s: SKIPPED (optional)" % name)
        else:
            print("  0x%02X %-20s: %s" % (addr, name, "FOUND" if addr in devs else "MISSING"))

    sy = _check_sy6970(i2c, devs)
    cw = _check_cw2217(i2c, devs)
    qmi = _check_qmi8658(i2c, devs)
    cht = _check_cht40(i2c, devs, skip=skip_cht40)
    ltr = _check_ltr303(i2c, devs)
    rtc = _check_rtc(i2c, devs)
    nfc = _check_nfc(i2c, devs)

    aw_id = 0
    state_box = [0xF7]
    if 0x5B in devs:
        i2c.writeto_mem(0x5B, 0x04, b"\x33")
        i2c.writeto_mem(0x5B, 0x05, b"\x00")
        i2c.writeto_mem(0x5B, 0x03, bytes([state_box[0]]))
        aw_id = i2c.readfrom_mem(0x5B, 0x10, 1)[0]
        if test_led1:
            _pulse_led1(i2c, state_box)
            print("[LED] WS2812B R->G->B->OFF pulse sent")

    print("[SY ]", sy)
    print("[CW ]", cw)
    print("[QMI]", qmi)
    print("[CHT]", cht)
    print("[LTR]", ltr)
    print("[RTC]", rtc)
    print("[NFC]", nfc)
    print("[AW ] id=0x%02X" % aw_id)

    report = {
        "lines": lines,
        "i2c": devs,
        "flash": fl,
        "wifi": wf,
        "die_c": die_c,
        "free_kb": free_kb,
        "sy": sy,
        "cw": cw,
        "qmi": qmi,
        "cht40": cht,
        "ltr": ltr,
        "rtc": rtc,
        "nfc": nfc,
        "aw_id": aw_id,
    }

    if update_epd and 0x5B in devs:
        disp_ms = _render_epd(i2c, state_box, report)
        report["epd_disp_ms"] = disp_ms
        print("[EPD] refreshed in %d ms" % disp_ms)

    return report


if __name__ == "__main__":
    run()

