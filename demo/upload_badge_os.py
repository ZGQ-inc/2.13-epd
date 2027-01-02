# BadgeOS 一键上传脚本（PC 端运行：python demo/upload_badge_os.py COM6）
import base64
import hashlib
import os
import sys
import time

import serial

BASE = os.path.dirname(os.path.abspath(__file__))

FILES = [
    (os.path.join(BASE, "epd2in13.py"), "/epd2in13.py"),
    (os.path.join(BASE, "bad_apple.py"), "/bad_apple.py"),
    (os.path.join(BASE, "badge_os", "ui_fonts.py"), "/badge_os/ui_fonts.py"),
    (os.path.join(BASE, "badge_os", "qr_tiny.py"), "/badge_os/qr_tiny.py"),
    (os.path.join(BASE, "badge_os", "hw_hal.py"), "/badge_os/hw_hal.py"),
    (os.path.join(BASE, "badge_os", "games_pet.py"), "/badge_os/games_pet.py"),
    (os.path.join(BASE, "badge_os", "ebook_wifi.py"), "/badge_os/ebook_wifi.py"),
    (os.path.join(BASE, "badge_os", "main_os.py"), "/badge_os/main_os.py"),
    (os.path.join(BASE, "main.py"), "/main.py"),
    (os.path.join(BASE, "assets", "ark12.bin"), "/assets/ark12.bin"),
    (os.path.join(BASE, "assets", "neuromancer_idx.json"), "/assets/neuromancer_idx.json"),
    (os.path.join(BASE, "assets", "bad_apple_melody.bin"), "/assets/bad_apple_melody.bin"),
    (os.path.join(BASE, "assets", "neuromancer.txt"), "/assets/neuromancer.txt"),
]

# 如需连同 Bad Apple 1.18MB 视频一起上传，加 --with-video
if "--with-video" in sys.argv:
    FILES.append((os.path.join(BASE, "bad_apple_138x104.bin"), "/bad_apple_138x104.bin"))


def raw_exec(s, code, wait=8.0):
    s.write(b"\x01")
    time.sleep(0.05)
    s.read_all()
    s.write(code.encode("utf-8") + b"\x04")
    t0 = time.time()
    buf = b""
    while time.time() - t0 < wait:
        n = s.in_waiting
        if n:
            buf += s.read(n)
            if buf.count(b"\x04") >= 2:
                break
        time.sleep(0.01)
    s.write(b"\x02")
    return buf.decode("utf-8", errors="replace")


def upload_file(s, src, dst, chunk_b=2048):
    data = open(src, "rb").read()
    sha = hashlib.sha256(data).hexdigest()
    raw_exec(s, f"f=open('{dst}','wb'); f.close()", 5.0)
    total = len(data)
    t0 = time.time()
    for i in range(0, total, chunk_b):
        ch = base64.b64encode(data[i:i + chunk_b]).decode("ascii")
        res = raw_exec(
            s,
            f"import ubinascii; f=open('{dst}','ab'); f.write(ubinascii.a2b_base64('{ch}')); f.close()",
            6.0,
        )
        if "Traceback" in res:
            raise RuntimeError(f"Upload failed for {dst} at {i}: {res}")
    v = raw_exec(
        s,
        f"import uhashlib, ubinascii\nh=uhashlib.sha256()\nf=open('{dst}','rb')\nwhile True:\n c=f.read(4096)\n if not c: break\n h.update(c)\nf.close()\nimport os; print(os.stat('{dst}')[6], ubinascii.hexlify(h.digest()).decode())",
        15.0,
    )
    if sha not in v:
        raise RuntimeError(f"SHA mismatch for {dst}: local={sha} remote={v}")
    print(f"OK {dst:<32} {total:>9} B  ({time.time()-t0:.1f}s)")


def main():
    port = next((a for a in sys.argv[1:] if a.upper().startswith("COM")), "COM6")
    s = serial.Serial(port, 115200, timeout=1.0)
    s.write(b"\x03\x03")
    time.sleep(0.25)
    s.read_all()

    raw_exec(s, "import os\nfor d in ('/badge_os','/assets'):\n try: os.mkdir(d)\n except OSError: pass", 5.0)
    for src, dst in FILES:
        upload_file(s, src, dst)

    launcher = "import sys\nif '/badge_os' not in sys.path: sys.path.insert(0, '/badge_os')\nimport main_os\nmain_os.main()\n"
    raw_exec(s, f"f=open('/run_os.py','w'); f.write({launcher!r}); f.close()", 5.0)
    print("WROTE /run_os.py")
    print(raw_exec(s, "import os; st=os.statvfs('/'); print('VFS free KB:', (st[0]*st[3])//1024); print('ROOT:', os.listdir('/'))", 5.0).strip())
    s.close()


if __name__ == "__main__":
    main()
