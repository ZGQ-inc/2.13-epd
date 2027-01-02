# Pure-Python offline QR Code encoder (Versions 1-4, Byte mode, ECC Level L)
# Compact & zero dependencies for MicroPython ESP32-C6.

_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]

# (data_codewords, ec_codewords, align_centers) for ECC Level L, Versions 1..5 (1 block each)
_VER = {
    1: (19, 7, ()),
    2: (34, 10, (6, 18)),
    3: (55, 15, (6, 22)),
    4: (80, 20, (6, 26)),
    5: (108, 26, (6, 30)),
}


def _gf_mul(a, b):
    return 0 if (a == 0 or b == 0) else _EXP[_LOG[a] + _LOG[b]]


def _rs_gen(nsym):
    g = [1]
    for i in range(nsym):
        ng = [0] * (len(g) + 1)
        r = _EXP[i]
        for j, c in enumerate(g):
            ng[j] ^= c
            ng[j + 1] ^= _gf_mul(c, r)
        g = ng
    return g


def _rs_encode(data, nsym):
    gen = _rs_gen(nsym)
    res = list(data) + [0] * nsym
    for i in range(len(data)):
        coef = res[i]
        if coef:
            for j in range(1, len(gen)):
                res[i + j] ^= _gf_mul(gen[j], coef)
    return res[len(data):]


def _bch_format(data):
    # ECC L = 01, mask 0..7 => 5-bit format payload
    d = data << 10
    g = 0x537
    for i in range(4, -1, -1):
        if d & (1 << (i + 10)):
            d ^= g << i
    return ((data << 10) | d) ^ 0x5412


def _put_bits(buf, bits):
    out = []
    cur = 0
    nb = 0
    for val, length in bits:
        for i in range(length - 1, -1, -1):
            cur = (cur << 1) | ((val >> i) & 1)
            nb += 1
            if nb == 8:
                out.append(cur)
                cur = 0
                nb = 0
    if nb:
        out.append(cur << (8 - nb))
    return out


def encode_qr(text):
    """返回 (size, matrix)，matrix[y][x] in (0, 1)，1=黑模块。支持 <= 106 字节 UTF-8。"""
    payload = text.encode("utf-8") if isinstance(text, str) else bytes(text)
    ver = None
    for v in (1, 2, 3, 4, 5):
        dc, _, _ = _VER[v]
        if 4 + 8 + len(payload) * 8 <= dc * 8:
            ver = v
            break
    if ver is None:
        raise ValueError("QR text too long")

    dc, ec, align = _VER[ver]
    bits = [(0b0100, 4), (len(payload), 8)]
    for b in payload:
        bits.append((b, 8))
    rem = dc * 8 - (12 + len(payload) * 8)
    bits.append((0, min(4, rem)))
    data_cw = _put_bits(None, bits)
    pad = (0xEC, 0x11)
    pi = 0
    while len(data_cw) < dc:
        data_cw.append(pad[pi & 1])
        pi += 1
    ec_cw = _rs_encode(data_cw, ec)
    stream = data_cw + ec_cw

    sz = 17 + 4 * ver
    m = [[-1] * sz for _ in range(sz)]
    reserved = [[False] * sz for _ in range(sz)]

    def set_f(x, y, val):
        if 0 <= x < sz and 0 <= y < sz:
            m[y][x] = val
            reserved[y][x] = True

    # Finder patterns + separators
    for fx, fy in ((0, 0), (sz - 7, 0), (0, sz - 7)):
        for dy in range(-1, 8):
            for dx in range(-1, 8):
                ax, ay = fx + dx, fy + dy
                if 0 <= ax < sz and 0 <= ay < sz:
                    if 0 <= dx <= 6 and 0 <= dy <= 6:
                        on = (dx in (0, 6) or dy in (0, 6) or (2 <= dx <= 4 and 2 <= dy <= 4))
                        set_f(ax, ay, 1 if on else 0)
                    else:
                        set_f(ax, ay, 0)

    # Alignment patterns
    if align:
        for ay in align:
            for ax in align:
                if (ax < 9 and ay < 9) or (ax > sz - 10 and ay < 9) or (ax < 9 and ay > sz - 10):
                    continue
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        on = (max(abs(dx), abs(dy)) in (0, 2))
                        set_f(ax + dx, ay + dy, 1 if on else 0)

    # Timing patterns
    for i in range(8, sz - 8):
        set_f(i, 6, 1 if (i & 1) == 0 else 0)
        set_f(6, i, 1 if (i & 1) == 0 else 0)

    # Dark module
    set_f(8, sz - 8, 1)

    # Reserve format info cells
    for i in range(9):
        if not reserved[8][i]:
            set_f(i, 8, 0)
        if not reserved[i][8]:
            set_f(8, i, 0)
    for i in range(8):
        set_f(sz - 1 - i, 8, 0)
        if i < 7:
            set_f(8, sz - 1 - i, 0)

    # Place data bits (zigzag)
    bit_idx = 0
    total_bits = len(stream) * 8
    col = sz - 1
    up = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(sz - 1, -1, -1) if up else range(sz)
        for y in rows:
            for dx in (0, -1):
                x = col + dx
                if not reserved[y][x]:
                    bit = 0
                    if bit_idx < total_bits:
                        bit = (stream[bit_idx >> 3] >> (7 - (bit_idx & 7))) & 1
                        bit_idx += 1
                    m[y][x] = bit
        up = not up
        col -= 2

    # Choose best mask (try masks 0, 2, 4, 6 — fast on C6, low penalty)
    def mask_fn(mid, x, y):
        if mid == 0:
            return ((x + y) & 1) == 0
        if mid == 2:
            return (x % 3) == 0
        if mid == 4:
            return (((y >> 1) + (x // 3)) & 1) == 0
        return ((((x * y) & 1) + ((x * y) % 3)) & 1) == 0

    best_id = 0
    best_mat = None
    best_pen = 10**9
    for mid in (0, 2, 4, 6):
        cand = [row[:] for row in m]
        for y in range(sz):
            for x in range(sz):
                if not reserved[y][x] and mask_fn(mid, x, y):
                    cand[y][x] ^= 1
        fmt = _bch_format((0b01 << 3) | mid)
        for i in range(6):
            cand[8][i] = (fmt >> (14 - i)) & 1
        cand[8][7] = (fmt >> 8) & 1
        cand[8][8] = (fmt >> 7) & 1
        cand[7][8] = (fmt >> 6) & 1
        for i in range(6):
            cand[5 - i][8] = (fmt >> (5 - i)) & 1
        for i in range(8):
            cand[8][sz - 1 - i] = (fmt >> i) & 1
        for i in range(7):
            cand[sz - 7 + i][8] = (fmt >> (14 - i)) & 1
        # Fast run-length + balance penalty
        pen = 0
        dark = 0
        for y in range(sz):
            run = 1
            row = cand[y]
            dark += row[0]
            for x in range(1, sz):
                dark += row[x]
                if row[x] == row[x - 1]:
                    run += 1
                    if run == 5:
                        pen += 3
                    elif run > 5:
                        pen += 1
                else:
                    run = 1
        pen += abs((dark * 100 // (sz * sz)) - 50) * 2
        if pen < best_pen:
            best_pen = pen
            best_id = mid
            best_mat = cand
    return sz, best_mat


def draw_qr(fb, text, x, y, scale=2, quiet=2):
    sz, mat = encode_qr(text)
    total = (sz + quiet * 2) * scale
    fb.fill_rect(x, y, total, total, 0)
    ox = x + quiet * scale
    oy = y + quiet * scale
    fr = fb.fill_rect
    for ry in range(sz):
        row = mat[ry]
        py = oy + ry * scale
        for rx in range(sz):
            if row[rx]:
                fr(ox + rx * scale, py, scale, scale, 1)
    return total
