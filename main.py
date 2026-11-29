import os
import struct
import zlib
import binascii

# 5x7 Bitmap Font Data for A-Z, 0-9, space, ., ,, ', -, :, %
# Each character is defined by 5 columns (each column an integer representing 7 vertical pixels, bit 0 = top, bit 6 = bottom).
FONT = {
    ' ': [0, 0, 0, 0, 0],
    '.': [0, 0, 0x40, 0, 0],
    ',': [0, 0, 0x60, 0x20, 0],
    '\'': [0, 0, 0x60, 0, 0],
    '-': [0, 0x08, 0x08, 0x08, 0x08],
    ':': [0, 0x24, 0x24, 0, 0],
    '%': [0x23, 0x13, 0x08, 0x64, 0xC4],
    '0': [0x3E, 0x51, 0x49, 0x45, 0x3E],
    '1': [0x00, 0x42, 0x7F, 0x40, 0x00],
    '2': [0x42, 0x61, 0x51, 0x49, 0x46],
    '3': [0x21, 0x41, 0x45, 0x4B, 0x31],
    '4': [0x18, 0x14, 0x12, 0x7F, 0x10],
    '5': [0x27, 0x45, 0x45, 0x45, 0x39],
    '6': [0x3C, 0x4A, 0x49, 0x49, 0x30],
    '7': [0x01, 0x71, 0x09, 0x05, 0x03],
    '8': [0x36, 0x49, 0x49, 0x49, 0x36],
    '9': [0x06, 0x49, 0x49, 0x29, 0x1E],
    'A': [0x7E, 0x11, 0x11, 0x11, 0x7E],
    'B': [0x7F, 0x49, 0x49, 0x49, 0x36],
    'C': [0x3E, 0x41, 0x41, 0x41, 0x22],
    'D': [0x7F, 0x41, 0x41, 0x22, 0x1C],
    'E': [0x7F, 0x49, 0x49, 0x49, 0x41],
    'F': [0x7F, 0x09, 0x09, 0x09, 0x01],
    'G': [0x3E, 0x41, 0x49, 0x49, 0x7A],
    'H': [0x7F, 0x08, 0x08, 0x08, 0x7F],
    'I': [0x00, 0x41, 0x7F, 0x41, 0x00],
    'J': [0x20, 0x40, 0x41, 0x3F, 0x01],
    'K': [0x7F, 0x08, 0x14, 0x22, 0x41],
    'L': [0x7F, 0x40, 0x40, 0x40, 0x40],
    'M': [0x7F, 0x02, 0x0C, 0x02, 0x7F],
    'N': [0x7F, 0x04, 0x08, 0x10, 0x7F],
    'O': [0x3E, 0x41, 0x41, 0x41, 0x3E],
    'P': [0x7F, 0x09, 0x09, 0x09, 0x06],
    'Q': [0x3E, 0x41, 0x51, 0x21, 0x5E],
    'R': [0x7F, 0x09, 0x09, 0x19, 0x66],
    'S': [0x26, 0x49, 0x49, 0x49, 0x32],
    'T': [0x01, 0x01, 0x7F, 0x01, 0x01],
    'U': [0x3F, 0x40, 0x40, 0x40, 0x3F],
    'V': [0x1F, 0x20, 0x40, 0x20, 0x1F],
    'W': [0x3F, 0x40, 0x38, 0x40, 0x3F],
    'X': [0x63, 0x14, 0x08, 0x14, 0x63],
    'Y': [0x03, 0x04, 0x78, 0x04, 0x03],
    'Z': [0x61, 0x51, 0x49, 0x45, 0x43]
}

WIDTH = 1024
HEIGHT = 1024

class Canvas:
    def __init__(self, w, h, bg_color=(15, 30, 58)):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg_color)

    def set_pixel(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            idx = (y * self.w + x) * 3
            self.buf[idx] = color[0]
            self.buf[idx+1] = color[1]
            self.buf[idx+2] = color[2]

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        r, g, b = color
        for cy in range(y0, y1):
            row_offset = (cy * self.w + x0) * 3
            length = (x1 - x0) * 3
            # Fast fill row slice
            self.buf[row_offset : row_offset + length] = bytes([r, g, b]) * (x1 - x0)

    def draw_line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set_pixel(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def draw_circle(self, cx, cy, r, color):
        x = r
        y = 0
        err = 0
        while x >= y:
            self.set_pixel(cx + x, cy + y, color)
            self.set_pixel(cx + y, cy + x, color)
            self.set_pixel(cx - y, cy + x, color)
            self.set_pixel(cx - x, cy + y, color)
            self.set_pixel(cx - x, cy - y, color)
            self.set_pixel(cx - y, cy - x, color)
            self.set_pixel(cx + y, cy - x, color)
            self.set_pixel(cx + x, cy - y, color)
            if err <= 0:
                y += 1
                err += 2 * y + 1
            if err > 0:
                x -= 1
                err -= 2 * x + 1

    def fill_circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, color)

    def draw_text(self, x, y, s, scale, color):
        cur_x = x
        for ch in s.upper():
            if ch not in FONT:
                ch = '?' if '?' in FONT else ' '
            glyph = FONT.get(ch, FONT[' '])
            for col_idx, col_val in enumerate(glyph):
                for row_idx in range(7):
                    if (col_val >> row_idx) & 1:
                        for px in range(scale):
                            for py in range(scale):
                                self.set_pixel(cur_x + col_idx * scale + px, y + row_idx * scale + py, color)
            cur_x += (5 + 1) * scale

def text_width(s, scale):
    return len(s) * (5 + 1) * scale - scale

def wrap(s, max_w, scale):
    words = s.upper().split()
    lines = []
    current_line = []
    for w in words:
        test_line = " ".join(current_line + [w])
        if text_width(test_line, scale) <= max_w or not current_line:
            current_line.append(w)
        else:
            lines.append(" ".join(current_line))
            current_line = [w]
    if current_line:
        lines.append(" ".join(current_line))
    return lines

def main():
    canvas = Canvas(WIDTH, HEIGHT, (15, 30, 58))

    # 1. Masthead: red band y 0-110
    canvas.fill_rect(0, 0, WIDTH, 110, (185, 28, 28))
    masthead_text = "WORLD NEWS - SATURDAY 28 NOVEMBER 2026"
    m_scale = 4
    m_w = text_width(masthead_text, m_scale)
    canvas.draw_text((WIDTH - m_w) // 2, 35, masthead_text, m_scale, (255, 255, 255))

    # 2. Lead block y 130-430
    canvas.fill_rect(40, 130, 944, 300, (22, 42, 78))
    # Border / accent
    canvas.fill_rect(40, 130, 944, 4, (232, 168, 56))

    lead_hl = "SCHOOL BLAST KILLS SEVEN"
    hl_scale = 5
    canvas.draw_text(60, 150, lead_hl, hl_scale, (255, 255, 255))

    lead_sum = "DEPOT BLAST BESIDE A KUNAR SCHOOL KILLS 7 STUDENTS, HURTS 99."
    sum_scale = 2
    sum_lines = wrap(lead_sum, 600, sum_scale)
    sy = 230
    for l in sum_lines:
        canvas.draw_text(60, sy, l, sum_scale, (200, 215, 240))
        sy += 24 * sum_scale // 2 + 8

    # Graphic at right of lead block: Burst star & schoolhouse outline
    gx, gy = 820, 280
    # Yellow/orange radiating rays
    star_color = (245, 158, 11)
    for angle_step in range(8):
        import math
        rad = angle_step * math.pi / 4
        ex = int(gx + 60 * math.cos(rad))
        ey = int(gy + 60 * math.sin(rad))
        canvas.draw_line(gx, gy, ex, ey, star_color)
    canvas.fill_circle(gx, gy, 18, (239, 68, 68))

    # Small schoolhouse outline below/near graphic
    hx, hy = 750, 330
    canvas.fill_rect(hx, hy, 140, 70, (50, 80, 120))
    # Roof triangle lines
    for i in range(71):
        canvas.draw_line(hx + i, hy - i * 35 // 70, hx + 140 - i, hy - i * 35 // 70, (232, 168, 56))
    # Door and windows
    canvas.fill_rect(hx + 55, hy + 35, 30, 35, (22, 42, 78))
    canvas.fill_rect(hx + 20, hy + 15, 25, 20, (255, 255, 255))
    canvas.fill_rect(hx + 95, hy + 15, 25, 20, (255, 255, 255))

    # 3. Story grid y 450-950
    # 5 blocks: 2 columns (x 40 and x 532, each 452 wide).
    # Rows: block 1-2 at y 450 (height 150), block 3-4 at y 620 (height 150), block 5 full width x 40-984 at y 790 (height 150).
    stories = [
        {
            "color": (232, 168, 56), # #e8a838
            "hl": "1,246 DRONES DOWNED, RUSSIA SAYS",
            "sum": "KYIV OFFERS BLACK SEA CEASEFIRE FOR FOOD EXPORTS."
        },
        {
            "color": (122, 156, 198), # #7a9cc6
            "hl": "MISSILE AT RIYADH STOPPED",
            "sum": "SAUDI DEFENCES INTERCEPT HOUTHI MISSILE."
        },
        {
            "color": (201, 111, 74), # #c96f4a
            "hl": "TWO MSF STAFF KILLED IN GAZA",
            "sum": "ISRAELI STRIKE OUTSIDE GAZA CLINIC."
        },
        {
            "color": (46, 139, 106), # #2e8b6a
            "hl": "TAIWAN VOTES AS CHINA WATCHES",
            "sum": "VOTERS DECIDE AS WARPLANES CIRCLE."
        },
        {
            "color": (142, 107, 191), # #8e6bbf
            "hl": "VICTORIA SWEEPS LABOR OUT",
            "sum": "CONSERVATIVES END 12 YEARS OF LABOR."
        }
    ]

    coords = [
        (40, 450, 452, 150),
        (532, 450, 452, 150),
        (40, 620, 452, 150),
        (532, 620, 452, 150),
        (40, 790, 944, 150)
    ]

    for idx, story in enumerate(stories):
        bx, by, bw, bh = coords[idx]
        canvas.fill_rect(bx, by, bw, bh, (22, 42, 78))
        # Marker square 24x24 at left
        canvas.fill_rect(bx + 16, by + 16, 24, 24, story["color"])

        tx = bx + 52
        hl_scale = 2
        hl_lines = wrap(story["hl"], bw - 68, hl_scale)
        st_y = by + 16
        for line in hl_lines[:1]: # single line headline for grid
            canvas.draw_text(tx, st_y, line, hl_scale, (255, 255, 255))
            st_y += 20

        sum_lines = wrap(story["sum"], bw - 68, 2)
        st_y += 4
        for line in sum_lines[:2]:
            canvas.draw_text(tx, st_y, line, 2, (180, 200, 225))
            st_y += 18

    # 4. Footer strip y 960-1000
    canvas.fill_rect(0, 955, WIDTH, 2, (255, 255, 255))
    footer_text = "SATURDAY 28 NOVEMBER 2026 - WORLD NEWS IN ONE IMAGE"
    f_scale = 2
    f_w = text_width(footer_text, f_scale)
    canvas.draw_text((WIDTH - f_w) // 2, 970, footer_text, f_scale, (200, 215, 240))

    # Encode PNG
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    out_path = os.path.join(outdir, "entry.png")

    # Build PNG byte stream
    raw_rows = bytearray()
    row_stride = WIDTH * 3
    for y in range(HEIGHT):
        raw_rows.append(0) # filter type 0 (None)
        start = y * row_stride
        raw_rows.extend(canvas.buf[start : start + row_stride])

    compressed = zlib.compress(raw_rows, level=9)

    def png_chunk(tag, data):
        chunk = tag + data
        crc = binascii.crc32(chunk) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk + struct.pack(">I", crc)

    ihdr_data = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    png_bytes = b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr_data) + png_chunk(b"IDAT", compressed) + png_chunk(b"IEND", b"")

    with open(out_path, "wb") as f:
        f.write(png_bytes)

    print(f"Successfully generated {out_path} ({len(png_bytes)} bytes)")

if __name__ == "__main__":
    main()
