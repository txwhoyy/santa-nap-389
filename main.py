#!/usr/bin/env python3
"""Caught Napping: Harness Half-On, Sleigh Waiting, One Reindeer Asleep
on Christmas Eve.

Procedural 1024x1024 PNG drawn with the Python standard library only
(zlib + struct). No text or letters anywhere in the image. Deterministic.
"""

import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def fill_row(y, c):
    row = bytes(c) * W
    buf[y * W * 3:(y + 1) * W * 3] = row


def fill_rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, x0), min(W - 1, x1)
    seg = bytes(c) * (x1 - x0 + 1)
    for y in range(max(0, y0), min(H - 1, y1) + 1):
        i = (y * W + x0) * 3
        buf[i:i + len(seg)] = seg


def circle(cx, cy, r, c):
    r = int(r)
    for y in range(cy - r, cy + r + 1):
        dy = y - cy
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        x0, x1 = max(0, cx - dx), min(W - 1, cx + dx)
        if 0 <= y < H and x1 >= x0:
            i = (y * W + x0) * 3
            seg = bytes(c) * (x1 - x0 + 1)
            buf[i:i + len(seg)] = seg


def ring(cx, cy, r, width, c):
    outer = r + width / 2.0
    inner = r - width / 2.0
    R = int(outer) + 1
    for y in range(cy - R, cy + R + 1):
        for x in range(cx - R, cx + R + 1):
            d = math.hypot(x - cx, y - cy)
            if inner <= d <= outer:
                px(x, y, c)


def ellipse(cx, cy, rx, ry, c, angle_deg=0.0):
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    R = int(max(rx, ry)) + 1
    for y in range(cy - R, cy + R + 1):
        for x in range(cx - R, cx + R + 1):
            dx, dy = x - cx, y - cy
            u = dx * ca + dy * sa
            v = -dx * sa + dy * ca
            if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                px(x, y, c)


def polygon(points, c):
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H - 1, max(ys)) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            x0, x1 = max(0, int(xs[i])), min(W - 1, int(xs[i + 1]))
            if x1 >= x0:
                j = (y * W + x0) * 3
                seg = bytes(c) * (x1 - x0 + 1)
                buf[j:j + len(seg)] = seg


def thick_line(p1, p2, width, c):
    dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(1, int(dist))
    r = max(1, int(width / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(int(p1[0] + (p2[0] - p1[0]) * t),
               int(p1[1] + (p2[1] - p1[1]) * t), r, c)


def polyline(points, width, c):
    for i in range(len(points) - 1):
        thick_line(points[i], points[i + 1], width, c)


def arc_points(cx, cy, r, a0_deg, a1_deg, n=40):
    pts = []
    for i in range(n + 1):
        a = math.radians(a0_deg + (a1_deg - a0_deg) * i / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def curve(points, width, c):
    """Smooth polyline through points via Catmull-Rom sampling."""
    pts = [points[0]] + list(points) + [points[-1]]
    sampled = []
    for i in range(len(pts) - 3):
        p0, p1, p2, p3 = pts[i:i + 4]
        for j in range(24):
            t = j / 24.0
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            sampled.append((x, y))
    sampled.append(points[-1])
    polyline(sampled, width, c)


class Rng:
    def __init__(self, seed):
        self.s = seed

    def next(self, lo, hi):
        self.s = (self.s * 1103515245 + 12345) & 0x7FFFFFFF
        return lo + self.s % (hi - lo + 1)


# ---------------------------------------------------------------- palette
SKY_TOP = (9, 14, 42)
SKY_LOW = (38, 62, 110)
SNOW_HI = (244, 248, 255)
SNOW_LO = (196, 216, 242)
SHADOW = (168, 192, 226)
PINE = (24, 82, 54)
PINE_DARK = (15, 58, 40)
TRUNK = (92, 58, 36)
RED = (196, 30, 42)
RED_DARK = (146, 20, 34)
RED_LIGHT = (222, 64, 72)
GOLD = (238, 184, 64)
GOLD_DARK = (196, 142, 38)
BROWN = (138, 90, 51)
BROWN_DARK = (104, 64, 36)
BROWN_LIGHT = (172, 122, 76)
TAN = (214, 176, 130)
CREAM = (240, 222, 192)
INK = (42, 28, 20)

# ---------------------------------------------------------------- sky
for y in range(0, 668):
    fill_row(y, lerp(SKY_TOP, SKY_LOW, y / 667.0))

rng = Rng(3892026)
for _ in range(260):
    x, y = rng.next(4, 1019), rng.next(4, 560)
    r = rng.next(1, 3)
    shade = rng.next(150, 255)
    circle(x, y, r, (shade, shade, min(255, shade + 12)))
# a few four-point sparkle stars
for sx, sy in [(150, 120), (420, 80), (600, 210), (250, 300), (700, 90)]:
    polyline([(sx - 14, sy), (sx + 14, sy)], 3, (235, 242, 255))
    polyline([(sx, sy - 14), (sx, sy + 14)], 3, (235, 242, 255))
    circle(sx, sy, 4, (255, 255, 255))

# moon with glow and craters
for r, c in [(118, (52, 72, 118)), (96, (76, 98, 142)), (80, (110, 130, 168))]:
    circle(858, 148, r, c)
circle(858, 148, 66, (246, 240, 214))
for cx, cy, r in [(832, 122, 13), (884, 168, 17), (850, 186, 9), (892, 118, 8)]:
    circle(cx, cy, r, (224, 214, 182))

# distant snowy hills
ellipse(140, 700, 420, 120, (150, 178, 220))
ellipse(880, 706, 460, 130, (138, 168, 214))
ellipse(520, 716, 520, 110, (170, 196, 232))

# ---------------------------------------------------------------- snowfield
for y in range(668, H):
    fill_row(y, lerp(SNOW_HI, SNOW_LO, (y - 668) / 355.0))
ellipse(180, 700, 360, 62, SNOW_HI)
ellipse(860, 712, 380, 66, SNOW_HI)
ellipse(520, 742, 560, 70, (238, 246, 255))


def pine(x, base_y, s, ornaments=True):
    fill_rect(x - int(9 * s), base_y - int(46 * s),
              x + int(9 * s), base_y, TRUNK)
    tiers = [(150, 0), (118, 78), (84, 150), (48, 216)]
    for w, lift in tiers:
        top_y = base_y - int((120 + lift) * s)
        bot_y = base_y - int((34 + lift) * s)
        polygon([(x, top_y),
                 (x - int(w * s), bot_y),
                 (x + int(w * s), bot_y)], PINE_DARK)
        polygon([(x, top_y + int(16 * s)),
                 (x - int(w * 0.82 * s), bot_y),
                 (x + int(w * 0.82 * s), bot_y)], PINE)
        # snow resting on the branch tips
        ellipse(x - int(w * 0.62 * s), bot_y - int(4 * s),
                int(30 * s), int(8 * s), SNOW_HI)
        ellipse(x + int(w * 0.62 * s), bot_y - int(4 * s),
                int(30 * s), int(8 * s), SNOW_HI)
    circle(x, base_y - int(344 * s), max(3, int(9 * s)), GOLD)
    if ornaments:
        cols = [(226, 48, 60), (246, 196, 70), (70, 170, 230),
                (240, 120, 180), (120, 220, 140)]
        spots = [(-0.45, 70), (0.4, 96), (-0.25, 150), (0.3, 178),
                 (-0.35, 222), (0.18, 252), (0.0, 120), (-0.12, 292)]
        for i, (fx, lift) in enumerate(spots):
            circle(x + int(fx * 150 * s), base_y - int(lift * s),
                   max(3, int(9 * s)), cols[i % len(cols)])


# background pines
pine(96, 742, 0.92)
pine(268, 706, 0.58)
pine(492, 696, 0.46, ornaments=False)
pine(968, 726, 0.72)
pine(640, 690, 0.4, ornaments=False)

# soft shadows under sleigh and reindeer
ellipse(772, 726, 205, 30, SHADOW)
ellipse(430, 902, 330, 42, SHADOW)

# ---------------------------------------------------------------- sleigh
# runners (gold, curled up at the front)
curve([(596, 724), (820, 724), (918, 716), (952, 678), (946, 632)],
      11, GOLD_DARK)
curve([(610, 700), (830, 700), (916, 690), (940, 656)], 10, GOLD)
for sx in (660, 760, 858):
    thick_line((sx, 700), (sx - 6, 656), 10, GOLD_DARK)

# gift sack and presents peeking out, behind the sleigh body
ellipse(742, 548, 104, 84, (122, 74, 44))
ellipse(742, 500, 66, 34, (140, 88, 54))
fill_rect(668, 452, 736, 516, (34, 150, 160))
fill_rect(696, 452, 708, 516, GOLD)
fill_rect(668, 478, 736, 490, GOLD)
fill_rect(748, 430, 828, 508, (128, 84, 190))
fill_rect(780, 430, 794, 508, (240, 220, 120))
fill_rect(748, 462, 828, 476, (240, 220, 120))
circle(716, 446, 22, (240, 120, 180))
circle(716, 446, 10, (250, 200, 225))
# sack tie
polyline([(690, 516), (742, 536), (796, 516)], 12, RED_DARK)

# sleigh seat back (left, empty and waiting)
polygon([(618, 640), (612, 520), (648, 492), (700, 506), (706, 640)],
        RED_DARK)
ellipse(658, 512, 48, 26, RED)
circle(618, 516, 15, GOLD)

# sleigh body
polygon([(622, 606), (884, 578), (928, 618), (896, 676),
         (700, 692), (632, 664)], RED)
ellipse(772, 640, 132, 44, RED_LIGHT)
polygon([(622, 606), (884, 578), (896, 604), (640, 634)], RED_DARK)
# gold trim along the top edge and a curled prow
curve([(626, 604), (760, 588), (884, 578)], 9, GOLD)
ring(916, 598, 34, 15, RED)
ring(916, 598, 34, 6, GOLD)
circle(916, 598, 10, GOLD)
# side medallion
circle(772, 642, 26, GOLD)
circle(772, 642, 17, GOLD_DARK)
circle(772, 642, 8, GOLD)
# lantern hanging at the prow, still lit
thick_line((936, 640), (936, 664), 5, GOLD_DARK)
circle(936, 684, 30, (250, 224, 150))
circle(936, 684, 19, (252, 196, 84))
circle(936, 684, 9, (255, 244, 200))

# ---------------------------------------------------------------- reindeer
# antlers first so their bases tuck behind the head
for base_x, lean in [(618, -64), (664, -28)]:
    curve([(base_x, 762), (base_x + lean // 2, 668),
           (base_x + lean, 576), (base_x + lean - 8, 512)], 15, BROWN_DARK)
    thick_line((base_x + lean // 2, 668),
               (base_x + lean // 2 - 58, 612), 11, BROWN_DARK)
    thick_line((base_x + lean, 580),
               (base_x + lean + 52, 528), 10, BROWN_DARK)
    thick_line((base_x + lean - 6, 528),
               (base_x + lean - 52, 482), 9, BROWN_DARK)

# folded legs tucked under the body (drawn before the body)
curve([(268, 856), (196, 892), (150, 896)], 40, BROWN_DARK)
curve([(520, 862), (596, 896), (652, 898)], 40, BROWN_DARK)
ellipse(138, 896, 34, 17, INK, -6)
ellipse(664, 898, 34, 17, INK, 6)

# tail
ellipse(142, 724, 44, 26, BROWN_LIGHT, -38)
ellipse(128, 712, 28, 15, CREAM, -38)

# big sleeping body, lying on its side in the snow
ellipse(402, 772, 272, 118, BROWN, -5)
ellipse(408, 736, 238, 84, BROWN_LIGHT, -5)
ellipse(416, 820, 198, 66, TAN, -4)
# pale flank spots
for sx, sy, r in [(300, 736, 17), (356, 712, 13), (258, 778, 12),
                  (452, 724, 11)]:
    ellipse(sx, sy, r, int(r * 0.62), CREAM, -8)

# neck flowing into the resting head
polygon([(528, 690), (648, 742), (652, 852), (500, 852)], BROWN)
polygon([(548, 706), (640, 754), (640, 830), (530, 836)], BROWN_LIGHT)

# ear, flopped flat
ellipse(586, 748, 52, 21, BROWN_DARK, -34)
ellipse(590, 748, 34, 12, (226, 158, 150), -34)

# head resting on the snow
ellipse(682, 820, 118, 74, BROWN, 14)
ellipse(700, 800, 92, 54, BROWN_LIGHT, 14)
# muzzle and the famous red nose
ellipse(776, 848, 64, 43, TAN, 10)
circle(832, 834, 25, (226, 34, 44))
circle(823, 824, 8, (255, 170, 170))
# closed, contented eye: one bold downward curve, plus lashes, so the
# sleeping expression reads clearly even at thumbnail size
curve([(640, 798), (676, 826), (714, 800)], 14, INK)
curve([(648, 786), (676, 806), (706, 788)], 6, BROWN_DARK)
thick_line((654, 814), (642, 830), 8, INK)
thick_line((676, 824), (672, 840), 8, INK)
thick_line((698, 816), (706, 832), 8, INK)
# rosy cheek
ellipse(716, 848, 24, 14, (232, 150, 140), 10)
# small peaceful mouth curve under the muzzle
curve([(772, 876), (798, 886), (824, 876)], 6, BROWN_DARK)

# ---------------------------------------------------------------- harness,
# half-on: one strap fastened, one undone and flopping loose
# collar around the neck with bells
curve([(566, 716), (612, 790), (600, 862)], 30, RED)
for bx, by in [(584, 756), (600, 800), (602, 844)]:
    circle(bx, by, 14, GOLD)
    thick_line((bx - 9, by + 5), (bx + 9, by + 5), 4, GOLD_DARK)
    circle(bx, by - 4, 4, (255, 240, 190))

# fastened belly strap with a row of bells
curve([(486, 668), (462, 772), (438, 876)], 34, RED)
curve([(486, 668), (462, 772), (438, 876)], 10, RED_LIGHT)
for bx, by in [(478, 706), (468, 756), (458, 806), (446, 852)]:
    circle(bx, by, 15, GOLD)
    thick_line((bx - 10, by + 6), (bx + 10, by + 6), 4, GOLD_DARK)
    circle(bx, by - 5, 4, (255, 240, 190))

# undone strap: only the top half is on, the rest flops into the snow
curve([(368, 676), (344, 742), (352, 792)], 30, RED)
curve([(352, 792), (396, 838), (462, 852), (522, 838)], 22, RED_DARK)
# its dangling buckle, unfastened
fill_rect(330, 786, 376, 824, GOLD)
fill_rect(341, 796, 365, 814, RED_DARK)
circle(353, 760, 14, GOLD)
thick_line((344, 766), (362, 766), 4, GOLD_DARK)

# slack rein trailing through the snow to the waiting sleigh
curve([(612, 824), (700, 892), (812, 884), (892, 792), (902, 692)],
      10, RED_DARK)
circle(902, 688, 12, GOLD)

# snow nestled against the sleeping body, hooves poking out
ellipse(402, 900, 300, 46, SNOW_HI)
ellipse(210, 884, 150, 34, SNOW_HI)
ellipse(640, 888, 170, 36, SNOW_HI)
ellipse(146, 902, 36, 17, INK, -6)
ellipse(668, 904, 36, 17, INK, 6)
# snow dusting on the back
ellipse(360, 672, 120, 20, SNOW_HI, -5)
ellipse(520, 686, 70, 14, SNOW_HI, -5)

# nap bubbles drifting up from the nose (circles only, no letters):
# four of them, growing as they rise, with bold rims so the nap reads
# instantly
for bx, by, r in [(848, 774, 17), (884, 706, 25), (926, 618, 35),
                  (962, 518, 45)]:
    circle(bx, by, r, (222, 238, 253))
    ring(bx, by, r, 8, (138, 178, 230))
    circle(bx - r // 3, by - r // 3, max(4, r // 4), (255, 255, 255))

# falling snow over everything
rng2 = Rng(1225)
for _ in range(240):
    x, y = rng2.next(2, 1021), rng2.next(2, 1021)
    circle(x, y, rng2.next(2, 4), (252, 253, 255))
# sparkles on the snowfield
for _ in range(90):
    x, y = rng2.next(6, 1017), rng2.next(700, 1014)
    circle(x, y, 2, (255, 255, 255))


# ---------------------------------------------------------------- PNG out
def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


raw = bytearray()
for y in range(H):
    raw.append(0)
    raw += buf[y * W * 3:(y + 1) * W * 3]

png = (b"\x89PNG\r\n\x1a\n" +
       chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
       chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
       chunk(b"IEND", b""))

os.makedirs("/output", exist_ok=True)
with open("/output/entry.png", "wb") as f:
    f.write(png)
print("wrote /output/entry.png", len(png), "bytes")
