#!/usr/bin/env python3
"""Wordless picture: Santa's reindeer asleep standing up on Christmas Eve.

The gag: the reindeer nodded off on its feet, head drooped, a huge sleep
bubble swelling from its nose, while its antlers have been pressed into
service as a clothesline for Santa's sock and glove. The harness is only
half on -- one strap dangles loose, the traces sag -- and the loaded
sleigh waits behind, going nowhere.

Pure standard library. Draws with a small supersampling rasteriser and
writes a 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png (default /output).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor for anti-aliasing
CW, CH = W * SS, H * SS
px = bytearray(CW * CH * 3)


def put(x, y, c):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        px[i:i + 3] = bytes(c)


def blend(x, y, c, a):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        px[i] = int(px[i] * (1 - a) + c[0] * a)
        px[i + 1] = int(px[i + 1] * (1 - a) + c[1] * a)
        px[i + 2] = int(px[i + 2] * (1 - a) + c[2] * a)


def S(v):
    return v * SS


def rect(x0, y0, x1, y1, c):
    for y in range(int(S(y0)), int(S(y1))):
        base = y * CW * 3
        for x in range(int(S(x0)), int(S(x1))):
            i = base + x * 3
            px[i:i + 3] = bytes(c)


def ellipse(cx, cy, rx, ry, c, rot=0.0, alpha=1.0):
    cr, sr = math.cos(rot), math.sin(rot)
    R = max(rx, ry)
    for y in range(int(S(cy - R)), int(S(cy + R)) + 1):
        for x in range(int(S(cx - R)), int(S(cx + R)) + 1):
            dx, dy = x / SS - cx, y / SS - cy
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            if u * u + v * v <= 1.0:
                if alpha >= 1.0:
                    put(x, y, c)
                else:
                    blend(x, y, c, alpha)


def circle(cx, cy, r, c, alpha=1.0):
    ellipse(cx, cy, r, r, c, 0.0, alpha)


def ring(cx, cy, r, wdt, c, alpha=1.0):
    for y in range(int(S(cy - r - wdt)), int(S(cy + r + wdt)) + 1):
        for x in range(int(S(cx - r - wdt)), int(S(cx + r + wdt)) + 1):
            d = math.hypot(x / SS - cx, y / SS - cy)
            if abs(d - r) <= wdt / 2:
                if alpha >= 1.0:
                    put(x, y, c)
                else:
                    blend(x, y, c, alpha)


def poly(points, c, alpha=1.0):
    pts = [(S(x), S(y)) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                if alpha >= 1.0:
                    put(x, y, c)
                else:
                    blend(x, y, c, alpha)


def line(x0, y0, x1, y1, wdt, c, alpha=1.0):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, wdt / 2, c, alpha)


def bez(p0, p1, p2, wdt, c, alpha=1.0):
    prev = p0
    for i in range(1, 61):
        t = i / 60
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        line(prev[0], prev[1], x, y, wdt, c, alpha)
        prev = (x, y)


def bez3(p0, p1, p2, p3, wdt, c, alpha=1.0):
    prev = p0
    for i in range(1, 81):
        t = i / 80
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
        line(prev[0], prev[1], x, y, wdt, c, alpha)
        prev = (x, y)


# palette
NAVY_T = (16, 24, 62)
NAVY_B = (52, 70, 128)
SNOW = (232, 240, 252)
SNOW_SH = (188, 204, 235)
MOON = (250, 240, 200)
BROWN = (146, 92, 58)
BROWN_D = (110, 66, 40)
BROWN_L = (190, 138, 92)
CREAM = (244, 224, 196)
ANTLER = (122, 84, 52)
RED = (196, 38, 44)
RED_D = (150, 26, 34)
GREEN = (38, 128, 74)
GOLD = (244, 184, 64)
DARK = (38, 26, 22)
WHITE = (252, 252, 250)


def sky():
    for y in range(H):
        t = y / H
        c = tuple(int(NAVY_T[i] + (NAVY_B[i] - NAVY_T[i]) * t) for i in range(3))
        rect(0, y, W, y + 1, c)
    # stars (deterministic scatter)
    seed = 1234567
    for _ in range(170):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1024
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 560
        r = 1.6 if seed % 5 else 2.8
        circle(x, y, r, (235, 240, 255), 0.85)
    # crescent moon, top right
    circle(892, 118, 58, MOON)
    circle(920, 100, 52, (30, 42, 92))
    # distant snow hills
    ellipse(140, 760, 420, 150, (168, 188, 226))
    ellipse(880, 780, 460, 170, (156, 178, 220))
    # ground
    poly([(0, 742), (260, 716), (560, 736), (820, 714), (1024, 738),
          (1024, 1024), (0, 1024)], SNOW)
    ellipse(470, 900, 430, 90, SNOW_SH, alpha=0.55)
    ellipse(830, 880, 240, 60, SNOW_SH, alpha=0.5)


def sleigh():
    """Loaded sleigh waiting at right, traces sagging toward the reindeer."""
    bez3((676, 782), (790, 804), (940, 804), (1002, 756), 12, (120, 76, 44))
    line(692, 786, 692, 736, 11, (120, 76, 44))
    line(956, 786, 956, 730, 11, (120, 76, 44))
    poly([(676, 664), (734, 736), (812, 758), (934, 752), (990, 684),
          (976, 646), (914, 686), (788, 692), (706, 642)], RED)
    poly([(676, 664), (734, 736), (812, 758), (934, 752), (990, 684),
          (982, 666), (920, 716), (800, 724), (720, 676), (686, 642)], RED_D)
    bez3((682, 654), (792, 700), (918, 698), (982, 656), 10, GOLD)
    ring(978, 638, 32, 14, RED)
    circle(978, 638, 10, GOLD)
    ellipse(846, 612, 104, 88, (112, 44, 62))
    ellipse(812, 584, 58, 46, (140, 62, 80))
    poly([(796, 532), (846, 506), (890, 534), (858, 562), (822, 560)], (88, 34, 50))
    line(808, 554, 884, 554, 13, GOLD)
    poly([(694, 642), (744, 628), (758, 674), (708, 688)], GREEN)
    line(726, 632, 734, 682, 8, GOLD)
    poly([(910, 630), (956, 640), (948, 684), (904, 676)], (64, 96, 168))
    line(910, 658, 952, 666, 8, WHITE)


def reindeer():
    for x in (272, 484):
        line(x, 600, x - 6, 792, 34, BROWN_D)
        poly([(x - 24, 786), (x + 16, 786), (x + 20, 814), (x - 26, 814)], DARK)
    bez3((168, 500), (122, 544), (118, 606), (142, 642), 30, BROWN_D)
    circle(146, 650, 20, CREAM)
    ellipse(368, 524, 240, 142, BROWN, rot=-0.05)
    ellipse(378, 570, 198, 98, BROWN_L, rot=-0.05)
    ellipse(366, 612, 170, 62, CREAM, rot=-0.04)
    for x in (328, 528):
        line(x, 612, x + 4, 798, 38, BROWN)
        poly([(x - 22, 792), (x + 22, 792), (x + 26, 820), (x - 24, 820)], DARK)
    line(528, 664, 572, 794, 34, BROWN)
    poly([(550, 788), (594, 788), (598, 816), (548, 816)], DARK)
    poly([(500, 434), (624, 500), (604, 604), (484, 564)], BROWN)
    ellipse(556, 518, 88, 78, BROWN, rot=0.5)
    ellipse(630, 566, 104, 74, BROWN_D, rot=0.38)
    ellipse(630, 566, 98, 68, BROWN, rot=0.38)
    ellipse(686, 606, 58, 44, BROWN_L, rot=0.38)
    ellipse(560, 516, 54, 23, BROWN_D, rot=0.85)
    ellipse(564, 520, 35, 13, (216, 150, 140), rot=0.85)
    bez((612, 552), (632, 570), (656, 554), 9, DARK)
    circle(654, 594, 17, (226, 140, 120), 0.55)
    circle(722, 626, 31, RED)
    circle(710, 614, 10, (255, 170, 160))
    bez((672, 642), (692, 652), (710, 644), 6, DARK)


def antlers_and_laundry():
    bez3((592, 502), (520, 372), (424, 282), (318, 238), 20, ANTLER)
    bez((500, 358), (444, 326), (406, 262), 14, ANTLER)
    bez((424, 292), (372, 284), (330, 232), 13, ANTLER)
    bez((548, 428), (490, 406), (460, 348), 13, ANTLER)
    bez3((628, 496), (664, 360), (736, 272), (834, 236), 20, ANTLER)
    bez((682, 354), (734, 320), (762, 256), 14, ANTLER)
    bez((750, 284), (798, 272), (834, 220), 13, ANTLER)
    bez((652, 422), (704, 400), (726, 344), 13, ANTLER)
    bez((338, 244), (576, 326), (816, 242), 5, (240, 238, 230))
    for x, y in ((446, 282), (520, 300), (624, 300), (702, 282)):
        line(x, y - 12, x, y + 14, 9, (214, 170, 104))
    poly([(428, 286), (470, 294), (468, 372), (506, 402), (498, 442),
          (444, 442), (424, 404), (426, 346)], RED)
    rect(426, 286, 472, 312, WHITE)
    poly([(606, 302), (648, 300), (652, 380), (688, 406), (678, 444),
          (626, 442), (608, 404)], GREEN)
    rect(604, 300, 650, 324, WHITE)
    line(610, 352, 650, 350, 10, GOLD)
    line(614, 382, 654, 382, 10, GOLD)
    poly([(684, 284), (734, 278), (744, 344), (730, 402), (700, 402),
          (686, 348)], RED)
    rect(682, 276, 738, 304, WHITE)
    for fx in (696, 712, 728):
        line(fx, 398, fx, 434, 15, RED)
        circle(fx, 436, 8, RED)
    bez((688, 346), (664, 358), (662, 388), 17, RED)


def harness():
    bez3((512, 450), (584, 504), (596, 576), (548, 632), 30, RED)
    for x, y in ((552, 494), (578, 542), (570, 594)):
        circle(x, y, 15, GOLD)
        circle(x - 4, y - 4, 5, (255, 230, 160))
    bez3((524, 604), (504, 694), (524, 764), (574, 802), 20, RED_D)
    ring(586, 810, 18, 8, GOLD)
    bez3((398, 416), (420, 524), (416, 624), (378, 688), 22, RED)
    bez3((378, 688), (348, 744), (360, 790), (404, 812), 18, RED_D)
    ring(418, 816, 16, 8, GOLD)
    bez3((548, 612), (620, 660), (656, 668), (690, 680), 9, (96, 60, 36))
    bez3((438, 520), (560, 640), (648, 716), (692, 786), 9, (96, 60, 36))
    circle(696, 792, 12, GOLD)


def sleep_bubble():
    circle(778, 552, 46, (196, 224, 252), 0.30)
    ring(778, 552, 46, 6, (220, 240, 255), 0.85)
    circle(758, 528, 13, WHITE, 0.8)
    circle(748, 516, 6, WHITE, 0.85)
    circle(856, 478, 32, (196, 224, 252), 0.28)
    ring(856, 478, 32, 5, (220, 240, 255), 0.7)
    circle(844, 462, 9, WHITE, 0.7)
    circle(896, 392, 19, (196, 224, 252), 0.26)
    ring(896, 392, 19, 4, (220, 240, 255), 0.65)


def foreground():
    # hoof prints trailing in, then stopping
    for x, y in ((120, 872), (196, 858), (268, 876)):
        ellipse(x, y, 26, 12, SNOW_SH, alpha=0.8)
    # soft snow mounds
    ellipse(120, 986, 220, 70, WHITE)
    ellipse(920, 992, 240, 76, WHITE)
    # falling snowflakes
    seed = 987654
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1024
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 1024
        circle(x, y, 3.2, WHITE, 0.75)


def downsample():
    out = bytearray(W * H * 3)
    n = SS * SS
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += px[i]; g += px[i + 1]; b += px[i + 2]
            j = (y * W + x) * 3
            out[j] = r // n; out[j + 1] = g // n; out[j + 2] = b // n
    return out


def write_png(path, rgb):
    raw = b''.join(b'\x00' + bytes(rgb[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))
    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


def main():
    sky()
    sleigh()
    reindeer()
    antlers_and_laundry()
    harness()
    sleep_bubble()
    foreground()
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, 'entry.png')
    size = write_png(path, downsample())
    print(f'wrote {path} {W}x{H} {size} bytes')


if __name__ == '__main__':
    main()
