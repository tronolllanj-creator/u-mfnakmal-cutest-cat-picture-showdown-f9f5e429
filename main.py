# cutest-cat-picture-showdown: a procedurally drawn cute cat, 1024x1024 PNG.
import struct
import zlib
import math

# Warm soft color palette (RGB tuples)
COLOR_BG_TOP = (247, 243, 238)
COLOR_BG_BOT = (232, 221, 208)
COLOR_ROSE = (217, 133, 122)
COLOR_TERRACOTTA = (189, 105, 87)
COLOR_OCHRE = (224, 169, 108)
COLOR_SAGE = (143, 166, 142)
COLOR_MAUVE = (168, 143, 171)
COLOR_DARK = (77, 66, 60)
COLOR_CREAM = (255, 252, 247)

def lerp(a, b, t):
    return a + (b - a) * t

def lerp_color(c0, c1, t):
    return (
        int(lerp(c0[0], c1[0], t)),
        int(lerp(c0[1], c1[1], t)),
        int(lerp(c0[2], c1[2], t))
    )

class FB:
    def __init__(self, w=1024, h=1024):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i] = c[0]
            self.buf[i+1] = c[1]
            self.buf[i+2] = c[2]

    def hline(self, x0, x1, y, c):
        if not (0 <= y < self.h):
            return
        if x0 > x1:
            x0, x1 = x1, x0
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x0 > x1:
            return
        i = (y * self.w + x0) * 3
        length = (x1 - x0 + 1) * 3
        block = bytes(c) * (x1 - x0 + 1)
        self.buf[i:i+length] = block

    def rect(self, x0, y0, x1, y1, c):
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        y0 = max(0, y0)
        y1 = min(self.h - 1, y1)
        for y in range(y0, y1 + 1):
            self.hline(x0, x1, y, c)

    def line(self, x0, y0, x1, y1, c, w=1):
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        hw = w // 2

        while True:
            for wy in range(-hw, hw + 1):
                for wx in range(-hw, hw + 1):
                    self.set(x0 + wx, y0 + wy, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(cx, cy, r, c):
        pass # placeholder to match flow, implemented below via proper scanline method

    def circle(self, cx, cy, r, c):
        r2 = r * r
        y0 = max(0, cy - r)
        y1 = min(self.h - 1, cy + r)
        for y in range(y0, y1 + 1):
            dy = y - cy
            dx2 = r2 - dy * dy
            if dx2 >= 0:
                dx = int(math.isqrt(dx2))
                self.hline(cx - dx, cx + dx, y, c)

    def ellipse(self, cx, cy, rx, ry, c):
        rx2 = rx * rx
        ry2 = ry * ry
        y0 = max(0, cy - ry)
        y1 = min(self.h - 1, cy + ry)
        for y in range(y0, y1 + 1):
            dy = y - cy
            val = 1.0 - (dy * dy) / ry2
            if val >= 0:
                dx = int(rx * math.sqrt(val))
                self.hline(cx - dx, cx + dx, y, c)

    def poly(self, points, c):
        if not points:
            return
        min_y = max(0, min(p[1] for p in points))
        max_y = min(self.h - 1, max(p[1] for p in points))

        for y in range(min_y, max_y + 1):
            nodes = []
            j = len(points) - 1
            for i in range(len(points)):
                pi = points[i]
                pj = points[j]
                if (pi[1] < y and pj[1] >= y) or (pj[1] < y and pi[1] >= y):
                    if pi[1] != pj[1]:
                        nx = int(pi[0] + (y - pi[1]) / (pj[1] - pi[1]) * (pj[0] - pi[0]))
                        nodes.append(nx)
                j = i
            nodes.sort()
            for i in range(0, len(nodes), 2):
                if i + 1 < len(nodes):
                    self.hline(nodes[i], nodes[i+1], y, c)

    def arc(self, cx, cy, r, a0, a1, c, w=1):
        steps = max(10, int(r * abs(a1 - a0) * 2))
        prev_x = None
        prev_y = None
        for i in range(steps + 1):
            t = i / steps
            angle = lerp(a0, a1, t)
            x = int(cx + r * math.cos(angle))
            y = int(cy + r * math.sin(angle))
            if prev_x is not None:
                self.line(prev_x, prev_y, x, y, c, w=w)
            prev_x, prev_y = x, y

    def vgrad(self, y0, y1, c0, c1):
        for y in range(max(0, y0), min(self.h, y1)):
            t = (y - y0) / max(1, (y1 - y0))
            c = lerp_color(c0, c1, t)
            self.hline(0, self.w - 1, y, c)

    def soft_disc(self, cx, cy, r, c0, c1):
        steps = max(1, r)
        for i in range(steps, 0, -1):
            t = i / steps
            curr_c = lerp_color(c1, c0, t)
            curr_r = int(r * t)
            self.circle(cx, cy, curr_r, curr_c)

def vgrad(fb, x0, y0, x1, y1, c0, c1):
    fb.vgrad(y0, y1, c0, c1)

def circle(fb, cx, cy, r, c):
    fb.circle(cx, cy, r, c)

def ellipse(fb, cx, cy, rx, ry, c):
    fb.ellipse(cx, cy, rx, ry, c)

def poly(fb, points, c):
    fb.poly(points, c)

def line(fb, x0, y0, x1, y1, c, w=1):
    fb.line(x0, y0, x1, y1, c, w)

def arc(fb, cx, cy, r, a0, a1, c, w=1):
    fb.arc(cx, cy, r, a0, a1, c, w)

def rect(fb, x, y, w, h, c):
    fb.rect(x, y, x + w, y + h, c)

def soft_disc(fb, cx, cy, r, c, a=0.7):
    edge = tuple(min(255, int(v + (255 - v) * (1 - a))) for v in c)
    fb.soft_disc(cx, cy, r, edge, c)

def hline(fb, x0, x1, y, c):
    fb.hline(x0, x1, y, c)

def set(fb, x, y, c):
    fb.set(x, y, c)


def save_png(fb, path):
    raw_data = bytearray()
    stride = fb.w * 3
    for y in range(fb.h):
        raw_data.append(0)
        start = y * stride
        raw_data.extend(fb.buf[start:start + stride])

    compressed = zlib.compress(raw_data, level=6)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", fb.w, fb.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")

    with open(path, "wb") as f:
        f.write(png)

def draw_background(fb):
    # Warm cream-to-peach vertical gradient background
    vgrad(fb, 0, 0, 1024, 1024, (255, 243, 230), (255, 215, 195))
    
    # Soft golden sun glow in upper right corner
    soft_disc(fb, 850, 180, 220, (255, 240, 200), 0.7)
    soft_disc(fb, 850, 180, 120, (255, 250, 220), 0.9)
    
    # Soft blurred background dots (bokeh)
    soft_disc(fb, 180, 250, 45, (255, 235, 210), 0.5)
    soft_disc(fb, 120, 380, 30, (255, 240, 220), 0.4)
    soft_disc(fb, 820, 650, 60, (255, 225, 205), 0.4)
    soft_disc(fb, 900, 800, 35, (255, 235, 215), 0.5)
    soft_disc(fb, 220, 750, 50, (255, 225, 205), 0.4)

    # Gentle floor shadow / surface beneath the box
    ellipse(fb, 512, 850, 380, 70, (230, 190, 170))
    soft_disc(fb, 512, 850, 300, (220, 180, 160), 0.3)


def draw_prop(fb):
    # Miniature cardboard box that is comically too small for the chubby kitten
    # Back flaps open outward
    poly(fb, [(262, 580), (330, 480), (420, 520), (370, 600)], (200, 150, 100))
    poly(fb, [(762, 580), (694, 480), (604, 520), (654, 600)], (180, 130, 80))

    # Box body (back/inside wall visible behind chubby body, though body fills it)
    rect(fb, 320, 580, 384, 270, (190, 140, 90))
    
    # Box sides with shading
    rect(fb, 300, 600, 30, 240, (160, 110, 70))
    rect(fb, 694, 600, 30, 240, (210, 160, 110))

    # Front panel of the tiny box (bulging slightly outward with cute tension lines)
    rect(fb, 320, 760, 384, 90, (215, 165, 115))
    # Box texture / flaps detail
    line(fb, 320, 760, 704, 760, (170, 120, 70), 4)
    line(fb, 512, 760, 512, 850, (170, 120, 70), 3)
    
    # Box label / stamp
    rect(fb, 472, 800, 80, 35, (245, 240, 230))
    circle(fb, 512, 817, 12, (220, 80, 80))


def draw_cat(fb):
    # Chubby ginger kitten spilling out of the box ("if it fits, I sits")
    
    # Cute squished ears (slightly flattened at tips against imaginary top boundary)
    # Left Ear
    poly(fb, [(320, 340), (280, 210), (410, 280)], (235, 130, 60))
    poly(fb, [(330, 320), (300, 230), (380, 280)], (255, 180, 170))
    # Right Ear
    poly(fb, [(704, 340), (744, 210), (614, 280)], (235, 130, 60))
    poly(fb, [(694, 320), (724, 230), (644, 280)], (255, 180, 170))

    # Big round head filling the upper portion
    circle(fb, 512, 380, 190, (235, 130, 60))
    
    # White muzzle / face patch for classic tabby/ginger look
    ellipse(fb, 512, 430, 120, 90, (255, 245, 235))

    # Tabby stripes on forehead
    line(fb, 512, 240, 512, 280, (190, 90, 30), 8)
    line(fb, 472, 250, 485, 290, (190, 90, 30), 6)
    line(fb, 552, 250, 539, 290, (190, 90, 30), 6)

    # Big, wide, adorable round eyes
    # Left Eye
    circle(fb, 422, 370, 42, (40, 30, 20))
    circle(fb, 414, 358, 16, (255, 255, 255))
    circle(fb, 432, 382, 7, (255, 255, 255))
    # Right Eye
    circle(fb, 602, 370, 42, (40, 30, 20))
    circle(fb, 594, 358, 16, (255, 255, 255))
    circle(fb, 612, 382, 7, (255, 255, 255))

    # Pink blush cheeks
    soft_disc(fb, 380, 430, 30, (255, 150, 140), 0.6)
    soft_disc(fb, 644, 430, 30, (255, 150, 140), 0.6)

    # Tiny pink triangle nose and sweet little mouth
    poly(fb, [(502, 420), (522, 420), (512, 435)], (240, 110, 110))
    arc(fb, 512, 442, 20, 0, 180, (80, 40, 30), 3)
    arc(fb, 492, 442, 20, 0, 180, (80, 40, 30), 3)

    # Thin delicate whiskers
    line(fb, 350, 420, 430, 430, (200, 180, 170), 2)
    line(fb, 340, 440, 430, 440, (200, 180, 170), 2)
    line(fb, 674, 420, 594, 430, (200, 180, 170), 2)
    line(fb, 684, 440, 594, 440, (200, 180, 170), 2)

    # Chubby front paws poking out over the tight rim of the box
    ellipse(fb, 420, 620, 65, 55, (235, 130, 60))
    ellipse(fb, 604, 620, 65, 55, (235, 130, 60))

    # Cute toe beans / paw details
    circle(fb, 400, 635, 12, (255, 210, 200))
    circle(fb, 420, 642, 12, (255, 210, 200))
    circle(fb, 440, 635, 12, (255, 210, 200))

    circle(fb, 584, 635, 12, (255, 210, 200))
    circle(fb, 604, 642, 12, (255, 210, 200))
    circle(fb, 624, 635, 12, (255, 210, 200))


def draw_scene(fb):
    draw_background(fb)
    draw_prop(fb)
    draw_cat(fb)

import os

def main():
    fb = FB(1024, 1024)
    draw_scene(fb)
    output_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, 'entry.png')
    save_png(fb, path)

if __name__ == '__main__':
    main()