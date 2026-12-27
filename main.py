#!/usr/bin/env python3
"""Draw a tiny flour-dusted kitchen robot proudly presenting a lopsided loaf.

Pure standard library. Shapes are signed-distance fields rasterised at
1024x1024 with a one-pixel smooth edge, so the result is anti-aliased
without any image library or bundled picture.
"""
import math
import os
import struct
import sys
import zlib
from array import array

W = H = 1024
px = array("f", [0.0]) * (W * H * 3)


def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def blend(x, y, color, alpha):
    if alpha <= 0.0 or x < 0 or y < 0 or x >= W or y >= H:
        return
    i = (y * W + x) * 3
    a = clamp(alpha)
    px[i] += (color[0] - px[i]) * a
    px[i + 1] += (color[1] - px[i + 1]) * a
    px[i + 2] += (color[2] - px[i + 2]) * a


def cover(dist):
    """Coverage from a signed distance (negative = inside)."""
    return clamp(0.5 - dist / 2.2)


def shape(bbox, sdf, color, alpha=1.0):
    x0, y0, x1, y1 = [int(v) for v in bbox]
    x0 = max(0, x0); y0 = max(0, y0); x1 = min(W - 1, x1); y1 = min(H - 1, y1)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = cover(sdf(x + 0.5, y + 0.5))
            if c:
                blend(x, y, color, c * alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    r = max(rx, ry) + 3
    def sdf(x, y):
        dx, dy = x - cx, y - cy
        u = dx * cr + dy * sr
        v = -dx * sr + dy * cr
        # Approximate ellipse distance, plenty for a soft edge.
        k = math.sqrt((u / rx) ** 2 + (v / ry) ** 2)
        return (k - 1.0) * min(rx, ry)
    shape((cx - r, cy - r, cx + r, cy + r), sdf, color, alpha)


def rrect(cx, cy, w, h, rad, color, alpha=1.0, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    r = math.hypot(w, h) / 2 + 3
    hw, hh = w / 2 - rad, h / 2 - rad
    def sdf(x, y):
        dx, dy = x - cx, y - cy
        u = abs(dx * cr + dy * sr) - hw
        v = abs(-dx * sr + dy * cr) - hh
        return math.hypot(max(u, 0.0), max(v, 0.0)) + min(max(u, v), 0.0) - rad
    shape((cx - r, cy - r, cx + r, cy + r), sdf, color, alpha)


def capsule(x1, y1, x2, y2, width, color, alpha=1.0):
    r = width / 2 + 3
    vx, vy = x2 - x1, y2 - y1
    ll = vx * vx + vy * vy
    def sdf(x, y):
        t = clamp(((x - x1) * vx + (y - y1) * vy) / ll)
        return math.hypot(x - (x1 + t * vx), y - (y1 + t * vy)) - width / 2
    shape((min(x1, x2) - r, min(y1, y2) - r,
           max(x1, x2) + r, max(y1, y2) + r), sdf, color, alpha)


def poly(points, color, alpha=1.0):
    """Scanline polygon fill with fractional coverage at span ends."""
    ys = [p[1] for p in points]
    n = len(points)
    for y in range(max(0, int(min(ys))), min(H - 1, int(max(ys)) + 1) + 1):
        cy = y + 0.5
        nodes = []
        for i in range(n):
            ax, ay = points[i]
            bx, by = points[(i + 1) % n]
            if (ay > cy) != (by > cy):
                nodes.append(ax + (cy - ay) * (bx - ax) / (by - ay))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            for x in range(max(0, int(a)), min(W - 1, int(b)) + 1):
                cov = clamp(min(x + 1, b) - max(x, a))
                if cov:
                    blend(x, y, color, cov * alpha)


def blob(cx, cy, pts, color, alpha=1.0, scale=1.0, dx=0.0, dy=0.0):
    # Catmull-Rom subdivision so hand-placed points become a smooth silhouette.
    smooth = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for s in range(5):
            t = s / 5; t2 = t * t; t3 = t2 * t
            smooth.append(tuple(
                0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t
                       + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                       + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                for k in (0, 1)))
    poly([(cx + dx + x * scale, cy + dy + y * scale) for x, y in smooth], color, alpha)


def star(cx, cy, r, color, alpha=1.0):
    pts = []
    for i in range(8):
        ang = -math.pi / 2 + i * math.pi / 4
        rad = r if i % 2 == 0 else r * 0.22
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    poly(pts, color, alpha)


# Palette
CREAM = (255, 243, 214); PEACH = (255, 214, 165); WALL = (253, 231, 193)
ARCH = (255, 201, 130); GLOW = (255, 225, 165); FLOOR = (222, 158, 105)
TEAL = (64, 170, 168); TEAL_D = (38, 122, 126); TEAL_L = (143, 216, 205)
MINT = (205, 240, 226); INK = (43, 52, 64); WHITE = (255, 253, 247)
APRON = (255, 248, 231); PINK = (255, 150, 143); RED = (224, 92, 82)
CRUST = (196, 116, 48); CRUST_D = (150, 76, 34); CRUST_L = (232, 163, 82)
DOUGH = (250, 222, 169); WOOD = (166, 104, 58); WOOD_D = (124, 72, 40)
YELLOW = (255, 196, 64); ORANGE = (245, 124, 47)


def background():
    for y in range(H):
        t = y / (H - 1)
        # warm wall into a slightly deeper floor glow
        r = 255 - 18 * t; g = 238 - 42 * t; b = 205 - 58 * t
        base = y * W * 3
        for x in range(W):
            i = base + x * 3
            px[i] = r; px[i + 1] = g; px[i + 2] = b
    # faint kitchen tiles
    for y in range(96, 820, 92):
        capsule(0, y, W, y, 3, (244, 205, 158), 0.55)
    for x in range(64, W, 128):
        capsule(x, 0, x, 820, 3, (244, 205, 158), 0.35)
    # big warm arch framing the hero, like oven light
    ellipse(512, 430, 405, 405, ARCH, 0.85)
    rrect(512, 640, 810, 470, 20, ARCH, 0.85)
    ellipse(512, 430, 355, 355, GLOW, 0.95)
    rrect(512, 640, 710, 470, 20, GLOW, 0.95)
    # floor
    rrect(512, 945, 1100, 190, 8, FLOOR)
    capsule(0, 852, W, 852, 6, (196, 128, 78), 0.8)
    for x in range(-80, 1120, 180):
        capsule(x, 1024, x + 90, 856, 4, (196, 128, 78), 0.45)
    # little arched oven glowing at the right, storytelling without clutter
    ellipse(862, 612, 104, 104, (112, 74, 62))
    rrect(862, 716, 208, 248, 26, (112, 74, 62))
    ellipse(862, 626, 80, 80, (62, 38, 42))
    rrect(862, 716, 160, 212, 20, (62, 38, 42))
    capsule(788, 560, 936, 560, 15, WOOD_D)          # handle bar
    ellipse(862, 560, 14, 14, YELLOW)
    capsule(806, 796, 918, 772, 22, WOOD_D)          # logs
    capsule(812, 770, 912, 798, 20, WOOD)
    for fx, fh, fc in ((822, 96, ORANGE), (862, 132, ORANGE), (902, 92, ORANGE),
                       (844, 82, YELLOW), (884, 76, YELLOW)):
        blob(fx, 788 - fh / 2, [(-20, fh / 2), (-16, 0), (0, -fh / 2),
                                (17, -fh / 6), (20, fh / 2)], fc, 0.95)
    ellipse(862, 812, 58, 12, YELLOW, 0.8)           # ember bed
    # shelf with jars, upper left
    capsule(52, 250, 238, 250, 14, WOOD)
    rrect(96, 202, 54, 82, 12, (244, 170, 105))
    rrect(96, 158, 58, 16, 7, WOOD_D)
    ellipse(96, 205, 17, 24, WHITE, 0.75)
    rrect(168, 212, 62, 62, 12, TEAL_L)
    rrect(168, 176, 66, 15, 7, TEAL_D)
    ellipse(168, 214, 19, 17, WHITE, 0.8)


def flour_puff(cx, cy, s, alpha=0.95):
    for dx, dy, r in ((-0.55, 0.08, 0.42), (0, -0.18, 0.55), (0.55, 0.1, 0.4), (0.15, 0.22, 0.45)):
        ellipse(cx + dx * s, cy + dy * s, r * s, r * s * 0.78, WHITE, alpha)


def loaf():
    # The joke: a sourdough that grew a whole extra hill on one side.
    # Silhouette points, deliberately lopsided, leaning right; the left
    # shoulder slumps while the right side towers like it is showing off.
    pts = [(-228, 92), (-248, 36), (-230, -22), (-178, -56), (-118, -62),
           (-72, -84), (-30, -132), (34, -176), (112, -196), (186, -182),
           (232, -128), (248, -48), (238, 34), (202, 90), (118, 114),
           (6, 122), (-112, 116), (-196, 106)]
    cy = 262
    blob(524, cy, pts, CRUST_D, 0.35, 1.0, 8, 12)   # shadow on the tray
    blob(512, cy, pts, CRUST)
    # lighter baked top, offset toward the big hill
    blob(512, cy, pts, CRUST_L, 0.92, 0.87, 14, -16)
    blob(512, cy, pts, DOUGH, 0.5, 0.64, 36, -34)
    # toasted base curve
    ellipse(512, cy + 104, 212, 30, CRUST_D, 0.8, rot=-0.02)
    ellipse(512, cy + 90, 208, 30, CRUST, 0.85, rot=-0.02)
    # three separate fat scoring slashes, pale crumb bursting through,
    # each stepped up the hill but never merging into one long line
    for x, y, ln, rise in ((392, 244, 74, 40), (502, 188, 86, 46), (612, 152, 76, 40)):
        capsule(x - ln / 2, y + rise / 2 + 9, x + ln / 2, y - rise / 2 + 9, 27, CRUST_D, 0.45)
        for s in range(6):
            t0, t1 = s / 6, (s + 1) / 6
            capsule(x - ln / 2 + ln * t0, y + rise / 2 - rise * t0 - 12 * math.sin(t0 * math.pi),
                    x - ln / 2 + ln * t1, y + rise / 2 - rise * t1 - 12 * math.sin(t1 * math.pi),
                    25, DOUGH)
    # baked speckles + a light flour dusting (small, not fried eggs)
    for i in range(46):
        a = i * 2.39996  # golden angle scatter, deterministic
        r = 18 + (i * 37) % 150
        sx = 512 + math.cos(a) * r * 1.22
        sy = cy - 26 + math.sin(a) * r * 0.62
        ellipse(sx, sy, 5, 3.5, CRUST_D if i % 3 else WHITE, 0.35, rot=a)
    for cx, cyy in ((420, 186), (606, 104), (692, 188)):
        flour_puff(cx, cyy, 34, 0.38)
    # one brave bubble ear bursting from the tall side
    ellipse(726, 142, 28, 42, CRUST_L, 1.0, rot=0.5)
    ellipse(730, 136, 14, 24, DOUGH, 0.95, rot=0.5)
    # smooth steam curls rising off the crust
    for x0, ph in ((396, 0.0), (548, 1.4), (672, 2.6)):
        prev = None
        for s in range(13):
            t = s / 12
            p = (x0 + 26 * math.sin(ph + t * 4.2), 92 - 62 * t)
            if prev:
                capsule(prev[0], prev[1], p[0], p[1], 12 - 5 * t, WHITE, 0.7 - 0.35 * t)
            prev = p
    star(196, 128, 32, YELLOW); star(838, 112, 40, YELLOW); star(890, 268, 24, YELLOW)
    star(138, 300, 22, YELLOW, 0.9)


def robot():
    # ground shadow + flour footprints trailing in
    ellipse(512, 946, 300, 42, (160, 92, 58), 0.45)
    for cx, cy, rot in ((205, 958, 0.5), (292, 928, 0.35), (742, 934, -0.4), (824, 962, -0.55)):
        ellipse(cx, cy, 34, 17, WHITE, 0.8, rot=rot)
        for k in range(3):
            ellipse(cx + (k - 1) * 17, cy - 20, 7, 9, WHITE, 0.8)

    # legs and big earnest shoes
    capsule(448, 842, 438, 918, 42, TEAL_D)
    capsule(576, 842, 590, 918, 42, TEAL_D)
    ellipse(424, 932, 72, 30, RED); ellipse(604, 932, 72, 30, RED)
    ellipse(400, 920, 34, 13, WHITE, 0.85); ellipse(580, 920, 34, 13, WHITE, 0.85)

    # arms stretched heroically up to the tray (drawn before body/head)
    capsule(386, 716, 248, 452, 46, TEAL_D)
    capsule(638, 716, 780, 430, 46, TEAL_D)
    capsule(386, 716, 248, 452, 30, TEAL)
    capsule(638, 716, 780, 430, 30, TEAL)
    ellipse(322, 574, 30, 30, TEAL_L); ellipse(706, 564, 30, 30, TEAL_L)  # elbows
    flour_puff(292, 532, 46, 0.8); flour_puff(736, 524, 42, 0.8)

    # body: rounded barrel
    rrect(512, 758, 330, 300, 96, TEAL)
    rrect(512, 758, 330, 300, 96, TEAL_D, 0.0)  # no-op keeps palette honest
    ellipse(430, 668, 92, 52, TEAL_L, 0.65, rot=-0.35)
    # belly panel + heart light
    ellipse(512, 806, 104, 88, MINT)
    blob(512, 792, [(-26, -8), (-26, -28), (-8, -38), (0, -24), (8, -38),
                    (26, -28), (26, -8), (0, 30)], RED)
    ellipse(512, 792, 52, 52, PINK, 0.25)

    # apron over the belly, tied in a bow at the side
    poly([(420, 672), (604, 672), (648, 884), (376, 884)], APRON)
    capsule(420, 672, 604, 672, 18, WHITE)
    capsule(404, 730, 620, 730, 10, (238, 214, 178))
    # apron pocket with a wooden spoon
    rrect(512, 828, 132, 92, 18, (250, 236, 205))
    capsule(512, 828, 512, 872, 6, (226, 196, 154))
    capsule(566, 800, 596, 724, 15, WOOD)
    ellipse(602, 712, 20, 27, WOOD, 1.0, rot=0.35)
    ellipse(602, 712, 11, 17, WOOD_D, 0.7, rot=0.35)
    # flour handprint on the apron
    ellipse(452, 778, 27, 32, WHITE, 0.95)
    for k, dx in enumerate((-30, -11, 9, 28)):
        capsule(452 + dx * 0.7, 756, 452 + dx, 724 - (k % 2) * 8, 13, WHITE, 0.95)
    flour_puff(596, 862, 52, 0.9)
    # bow
    ellipse(652, 716, 34, 20, RED, 1.0, rot=0.55)
    ellipse(690, 742, 34, 20, RED, 1.0, rot=-0.55)
    ellipse(668, 730, 15, 15, (190, 64, 58))

    # neck + head
    rrect(512, 630, 92, 58, 18, TEAL_D)
    # ear knobs (one floury)
    ellipse(322, 540, 34, 48, TEAL_D); ellipse(702, 540, 34, 48, TEAL_D)
    ellipse(322, 540, 17, 28, YELLOW); ellipse(702, 540, 17, 28, YELLOW)
    flour_puff(706, 498, 44, 0.95)
    # head shell
    rrect(512, 532, 372, 292, 104, TEAL)
    ellipse(414, 438, 104, 46, TEAL_L, 0.7, rot=-0.3)
    # face screen
    rrect(512, 548, 304, 216, 84, (36, 58, 72))
    rrect(512, 548, 304, 216, 84, (58, 92, 104), 0.35)
    ellipse(432, 472, 76, 30, WHITE, 0.14, rot=-0.25)
    # huge proud eyes, pupils up at the loaf
    for cx in (446, 578):
        ellipse(cx, 530, 47, 58, WHITE)
        ellipse(cx, 506, 27, 34, INK)
        ellipse(cx - 9, 492, 10, 13, WHITE)
        ellipse(cx + 11, 518, 5, 6, WHITE, 0.9)
    # raised earnest brows
    capsule(402, 452, 486, 436, 13, MINT)
    capsule(542, 436, 626, 452, 13, MINT)
    # rosy cheeks, one dusted white
    ellipse(402, 606, 36, 22, PINK, 0.9)
    ellipse(622, 606, 36, 22, PINK, 0.9)
    flour_puff(626, 596, 48, 0.9)
    # open delighted mouth
    blob(512, 612, [(-42, -16), (42, -16), (34, 26), (0, 42), (-34, 26)], (96, 38, 44))
    ellipse(512, 640, 24, 13, PINK)
    capsule(472, 598, 552, 598, 9, WHITE)
    # flour splodge on one side of the forehead + nose
    flour_puff(396, 442, 48, 0.9)
    ellipse(512, 574, 15, 11, WHITE, 0.95)

    # a floury handprint smacked onto the side of the head, plus a
    # drooping antenna ball peeking out below the tray on the right
    capsule(700, 500, 764, 486, 13, TEAL_D)
    ellipse(774, 484, 21, 21, YELLOW)
    flour_puff(782, 466, 34, 0.85)
    flour_puff(336, 478, 44, 0.85)

    # tray held high, tilted with the loaf's lean; hands gripping its rim.
    # Drawn in robot() but loaf() runs after, so the loaf settles onto it;
    # hands are redrawn over the loaf base in main order via tray_hands().
    capsule(196, 438, 828, 394, 30, WOOD_D)
    capsule(196, 430, 828, 386, 20, WOOD)


def tray_hands():
    ellipse(240, 424, 40, 34, TEAL)   # left hand over rim
    ellipse(788, 392, 40, 34, TEAL)   # right hand
    for dx in (-22, 0, 22):
        capsule(240 + dx, 400, 240 + dx, 436, 15, TEAL_L)
        capsule(788 + dx, 368, 788 + dx, 404, 15, TEAL_L)
    flour_puff(238, 392, 46, 0.9); flour_puff(792, 360, 42, 0.9)


def foreground():
    # tipped flour sack, bottom left, spilling its evidence
    poly([(96, 946), (118, 838), (212, 812), (252, 862), (238, 946)], (244, 222, 184))
    poly([(118, 838), (212, 812), (228, 846), (132, 872)], (226, 196, 150))
    ellipse(176, 894, 42, 34, WHITE, 0.9)
    blob(176, 890, [(-18, -22), (18, -22), (10, 8), (22, 26), (-22, 26), (-10, 8)], CRUST_L, 0.9)
    flour_puff(268, 940, 84, 0.95)
    flour_puff(150, 962, 96, 0.9)
    # rolling pin abandoned bottom right
    capsule(736, 944, 928, 908, 44, WOOD)
    capsule(706, 950, 742, 942, 20, WOOD_D)
    capsule(922, 910, 958, 902, 20, WOOD_D)
    flour_puff(832, 918, 60, 0.85)
    # drifting flour motes in the warm light
    for cx, cy, r in ((176, 520, 9), (252, 640, 7), (852, 470, 8), (796, 620, 6),
                      (316, 250, 7), (716, 250, 8), (128, 700, 6), (906, 760, 7)):
        ellipse(cx, cy, r, r, WHITE, 0.75)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        base = y * W * 3
        for x in range(W):
            i = base + x * 3
            raw += bytes((int(clamp(px[i], 0, 255)), int(clamp(px[i + 1], 0, 255)),
                          int(clamp(px[i + 2], 0, 255))))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    background()
    robot()       # arms, body, head, tray
    loaf()        # loaf settles onto the tray
    tray_hands()  # fingers grip over the loaf's base
    foreground()
    write_png(out)


if __name__ == "__main__":
    main()
