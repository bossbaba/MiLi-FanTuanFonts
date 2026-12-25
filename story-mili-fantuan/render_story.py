#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""《今日份陪伴已到账》22 页程序手绘故事渲染器。

画风遵循 handdrawn-story-studio/references/visual-style.md：
冷白清透、清晰黑墨线、彩铅斜向/交叉排线、上方 30%-38% 留白放文案、
原文连续短语原位标红、插画延伸至画布底部。
"""
import json
import math
import random
import zipfile
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent
STORY = json.loads((ROOT / "story.json").read_text(encoding="utf-8"))
PAGES_DIR = ROOT / "pages"
FONT_PATH = "/Users/yanlitian/Documents/fonts/CatMono/dist/MiLi-FanTuanFonts-Regular.ttf"
FALLBACK_PATH = "/System/Library/Fonts/STHeiti Medium.ttc"

_FT = TTFont(FONT_PATH)
_CMAP = _FT.getBestCmap()
_HMTX = _FT["hmtx"]

S = 2
W, H = 1080, 1440

# ── 冷白清透调色板 ───────────────────────────────────────────
PAPER = (249, 250, 252)
INK = (26, 31, 38)
INK_SOFT = (76, 86, 98)
RED = (214, 44, 38)
BLUEGRAY = (196, 207, 220)
SHADOW = (216, 224, 234)
NIGHT_WALL = (222, 231, 242)
NIGHT_BLUE = (54, 74, 104)
NIGHT_HATCH = (86, 110, 142)
SCREEN = (216, 232, 246)
SCREEN_GLOW = (168, 204, 238)
SCREEN_DARK = (58, 86, 120)
ORANGE = (224, 152, 96)
ORANGE_DARK = (190, 112, 60)
ORANGE_LIGHT = (240, 202, 164)
WHITE_FUR = (250, 250, 250)
BLACK_FUR = (44, 49, 58)
BLACK_HI = (92, 104, 122)
AMBER = (226, 178, 86)
SKIN = (235, 214, 200)
SKIN_SH = (206, 186, 174)
SWEATER = (92, 102, 116)
SWEATER_SH = (66, 76, 90)
JEANS = (70, 86, 110)
SHOE = (244, 246, 248)
WOOD = (206, 203, 199)
WOOD_SH = (182, 180, 178)
METAL = (198, 206, 214)
METAL_SH = (166, 176, 188)
CANNED = (180, 192, 204)
NOODLE = (232, 220, 188)
LEAF = (150, 178, 158)

_FONT_CACHE = {}


def get_font(size, fallback=False):
    key = (round(size, 2), fallback)
    if key not in _FONT_CACHE:
        if fallback:
            _FONT_CACHE[key] = ImageFont.truetype(FALLBACK_PATH, round(size * S), index=1)
        else:
            _FONT_CACHE[key] = ImageFont.truetype(FONT_PATH, round(size * S))
    return _FONT_CACHE[key]


def make_paper():
    img = Image.new("RGB", (W * S, H * S), PAPER)
    d = ImageDraw.Draw(img)
    rng = random.Random(20261225)
    for _ in range(14000):
        x = rng.randrange(W * S)
        y = rng.randrange(H * S)
        v = rng.choice([-6, -4, -3, -2, 2, 3])
        c = tuple(max(0, min(255, ch + v)) for ch in PAPER)
        d.point((x, y), fill=c)
    for _ in range(180):
        x = rng.randrange(W * S)
        y = rng.randrange(H * S)
        ln = rng.randrange(10, 40)
        d.line([(x, y), (x + ln, y + rng.randrange(-3, 4))],
               fill=(238, 241, 245), width=1)
    return img.resize((W * S, H * S), Image.Resampling.BILINEAR)


PAPER_IMG = make_paper()


class Canvas:
    def __init__(self, seed=1):
        self.img = PAPER_IMG.copy()
        self.d = ImageDraw.Draw(self.img)
        self.seed = seed
        self.rng = random.Random(seed * 7919)

    def sc(self, pts):
        return [(round(x * S), round(y * S)) for x, y in pts]

    def line(self, pts, w=2.6, col=INK, jitter=0.0, seed=0, double=False):
        if len(pts) < 2:
            return
        out = []
        for i, (x, y) in enumerate(pts):
            if jitter:
                r = random.Random(self.seed * 10007 + seed * 131 + i * 17)
                x += r.uniform(-jitter, jitter)
                y += r.uniform(-jitter, jitter)
            out.append((round(x * S), round(y * S)))
        self.d.line(out, fill=col, width=max(1, round(w * S)), joint="curve")
        # 圆头笔触
        rr = max(1, round(w * S / 2))
        for px, py in (out[0], out[-1]):
            self.d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=col)
        if double:
            o2 = [(x + 1.1 * S, y + 0.7 * S) for x, y in out]
            self.d.line(o2, fill=col, width=max(1, round(w * 0.32 * S)), joint="curve")

    def poly(self, pts, fill=None, outline=INK, w=2.6, hatch=None, jitter=0.6, seed=0):
        if fill is not None:
            self.d.polygon(self.sc(pts), fill=fill)
        if hatch is not None:
            hcol, spacing, angle = hatch[0], hatch[1], hatch[2]
            cross = hatch[3] if len(hatch) > 3 else False
            hatch_poly(self.d, pts, hcol, spacing=spacing, angle=angle,
                       w=1.15, cross=cross, seed=seed)
        if outline is not None:
            self.line(list(pts) + [pts[0]], w=w, col=outline, jitter=jitter,
                      seed=seed, double=True)

    def oval(self, cx, cy, rx, ry, fill=None, outline=INK, w=2.6,
             wobble=1.1, seed=0, hatch=None, n=32):
        r = random.Random(self.seed * 313 + seed * 53)
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            j = r.uniform(-wobble, wobble) if wobble else 0
            pts.append((cx + (rx + j) * math.cos(a), cy + (ry + j) * math.sin(a)))
        self.poly(pts, fill=fill, outline=outline, w=w, hatch=hatch,
                  jitter=0.25, seed=seed)

    def rrect(self, x0, y0, x1, y1, rad, fill=None, outline=INK, w=2.6,
              hatch=None, seed=0):
        rad = min(rad, (x1 - x0) / 2, (y1 - y0) / 2)
        pts = []
        for cx, cy, a0 in [(x1 - rad, y0 + rad, -90), (x1 - rad, y1 - rad, 0),
                           (x0 + rad, y1 - rad, 90), (x0 + rad, y0 + rad, 180)]:
            for k in range(6):
                a = math.radians(a0 + k * 15)
                pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
        self.poly(pts, fill=fill, outline=outline, w=w, hatch=hatch,
                  jitter=0.35, seed=seed)

    def text(self, x, y, s, size, col=INK, anchor="ls", fallback=False):
        f = get_font(size, fallback=fallback)
        self.d.text((round(x * S), round(y * S)), s, font=f, fill=col, anchor=anchor)

    def text_width(self, s, size):
        return sum(_HMTX[_CMAP.get(ord(ch), "space")][0] for ch in s) * size / 1000.0


def smooth_curve(pts, steps=6):
    """Catmull-Rom 细分，让猫尾与手势呈自然弧线。"""
    if len(pts) < 3:
        return pts
    ext = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(steps):
            t = k / steps
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(pts[-1])
    return out


def hatch_poly(d, pts, col, spacing=9, angle=45, w=1.1, cross=False, seed=0):
    """多边形内部解析裁剪的彩铅斜排线 / 交叉排线。"""
    angles = [angle, angle + 90] if cross else [angle]
    for ai, ang in enumerate(angles):
        rad = math.radians(ang)
        ca, sa = math.cos(rad), math.sin(rad)
        rp = [(x * ca + y * sa, -x * sa + y * ca) for x, y in pts]
        xmin = min(p[0] for p in rp)
        xmax = max(p[0] for p in rp)
        x = xmin + ((seed + ai) % 4) * spacing * 0.22
        while x < xmax:
            ys = []
            for i in range(len(rp)):
                x1, y1 = rp[i]
                x2, y2 = rp[(i + 1) % len(rp)]
                if (x1 <= x < x2) or (x2 <= x < x1):
                    t = (x - x1) / (x2 - x1)
                    ys.append(y1 + t * (y2 - y1))
            ys.sort()
            for j in range(0, len(ys) - 1, 2):
                if ys[j + 1] - ys[j] < 3:
                    continue
                p1 = (x * ca - ys[j] * sa, x * sa + ys[j] * ca)
                p2 = (x * ca - ys[j + 1] * sa, x * sa + ys[j + 1] * ca)
                d.line([(round(p1[0] * S), round(p1[1] * S)),
                        (round(p2[0] * S), round(p2[1] * S))],
                       fill=col, width=max(1, round(w * S)))
            x += spacing


def draw_story_text(c, page):
    """上方 30%-38% 留白排版；原文连续短语原位正红。"""
    max_em = max(c.text_width(l, 1.0) for l in page["lines"])
    size = min(46.0, 964.0 / max_em)
    size = round(size, 1)
    red = page["red"]
    y0 = 104 + size * 1.05
    lh = size * 1.52
    for idx, line in enumerate(page["lines"]):
        pos = line.find(red)
        rrange = (pos, pos + len(red)) if pos >= 0 else None
        cx = 76.0
        yy = y0 + idx * lh
        for ci, ch in enumerate(line):
            col = RED if (rrange and rrange[0] <= ci < rrange[1]) else INK
            adv = _HMTX[_CMAP.get(ord(ch), "space")][0] * size / 1000.0
            if ord(ch) in _CMAP:
                c.text(cx, yy, ch, size, col=col)
            else:
                fb = get_font(size, fallback=True)
                bb = c.d.textbbox((0, 0), ch, font=fb, anchor="ls")
                cw = (bb[2] - bb[0]) / S
                c.text(cx + (adv - cw) / 2, yy, ch, size, col=col, fallback=True)
            cx += adv
    # 文案与自然留白间的手绘断续排线
    end_y = y0 + (len(page["lines"]) - 1) * lh + size * 0.62
    r = random.Random(c.seed * 41)
    for k in range(5):
        sx = 78 + k * 195 + r.uniform(-12, 12)
        ln = r.uniform(70, 145)
        c.line([(sx, end_y + r.uniform(-3, 3)), (sx + ln, end_y + r.uniform(-3, 3))],
               w=1.1, col=(206, 214, 224), jitter=0.8, seed=300 + k)
    return end_y


def paper_edge(c):
    r = random.Random(c.seed * 17)
    for side in range(4):
        pts = []
        for k in range(12):
            t = k / 11
            j = r.uniform(-1.4, 1.4)
            if side == 0:
                pts.append((20 + t * (W - 40), 20 + j))
            elif side == 1:
                pts.append((W - 20 + j, 20 + t * (H - 40)))
            elif side == 2:
                pts.append((20 + t * (W - 40), H - 20 + j))
            else:
                pts.append((20 + j, 20 + t * (H - 40)))
        c.line(pts, w=1.0, col=(224, 229, 235), jitter=0.4, seed=900 + side)


# ── 背景与场景基底 ───────────────────────────────────────────
def window(c, x, y, w, h, night=False, office=False):
    sky = NIGHT_BLUE if night else (226, 236, 246)
    c.rrect(x, y, x + w, y + h, 6, fill=sky, outline=INK, w=2.6, seed=11)
    if night:
        c.oval(x + w * 0.74, y + h * 0.26, 18, 18, fill=(244, 246, 238),
               outline=INK_SOFT, w=1.6, wobble=0.6, seed=12)
        for i, (ax, ay) in enumerate([(0.22, 0.2), (0.44, 0.34), (0.3, 0.56), (0.86, 0.5)]):
            cx, cy = x + w * ax, y + h * ay
            c.line([(cx - 4, cy), (cx + 4, cy)], w=1.2, col=(214, 226, 242), seed=20 + i)
            c.line([(cx, cy - 4), (cx, cy + 4)], w=1.2, col=(214, 226, 242), seed=30 + i)
    elif office:
        for i in range(3):
            bx = x + 18 + i * (w - 40) / 3
            bh = h * (0.42 + 0.14 * ((i * 7) % 3))
            c.rrect(bx, y + h - bh, bx + (w - 60) / 3, y + h, 2,
                    fill=(206, 218, 230), outline=INK_SOFT, w=1.5, seed=40 + i)
    else:
        for i in range(3):
            cx = x + w * (0.28 + i * 0.22)
            cy = y + h * (0.3 + (i % 2) * 0.16)
            c.oval(cx, cy, 24, 12, fill=(244, 248, 252), outline=None, seed=50 + i)
    c.line([(x + w / 2, y + 4), (x + w / 2, y + h - 4)], w=2.4, col=INK, seed=13)
    c.line([(x + 4, y + h * 0.56), (x + w - 4, y + h * 0.56)], w=2.4, col=INK, seed=14)
    c.rrect(x - 10, y + h + 2, x + w + 10, y + h + 12, 2,
            fill=WOOD, outline=INK, w=1.8, seed=15)


def scene_base(c, kind="day"):
    """统一舞台：上方留白始终冷白，插画延伸至底边。"""
    r = random.Random(c.seed * 23)
    if kind == "night":
        c.poly([(30, 400), (1050, 400), (1050, 1440), (30, 1440)],
               fill=NIGHT_WALL, outline=None, hatch=((208, 220, 234), 46, 62), seed=7)
        window(c, 818, 452, 182, 210, night=True)
        # 屏幕冷蓝光晕
        c.poly([(560, 740), (930, 700), (1020, 1170), (420, 1160)],
               fill=(206, 224, 244), outline=None, seed=8)
    elif kind == "office":
        window(c, 796, 450, 196, 200, office=True)
        # 白板一角
        c.rrect(58, 470, 240, 690, 4, fill=(246, 248, 250), outline=INK_SOFT,
                w=2.0, hatch=(BLUEGRAY, 26, -45), seed=9)
        c.line([(86, 520), (210, 520)], w=1.6, col=BLUEGRAY, seed=91)
        c.line([(86, 560), (185, 560)], w=1.6, col=BLUEGRAY, seed=92)
        c.line([(86, 600), (204, 600)], w=1.6, col=BLUEGRAY, seed=93)
    elif kind == "dinner":
        c.poly([(30, 400), (1050, 400), (1050, 1440), (30, 1440)],
               fill=(245, 246, 249), outline=None, hatch=(SHADOW, 30, -55), seed=6)
        window(c, 820, 440, 165, 180, night=False)
    else:
        # 生活细节：书架一角 + 窗
        c.rrect(48, 468, 168, 1180, 3, fill=(238, 240, 244), outline=INK_SOFT,
                w=1.8, seed=4)
        for sy in (620, 780, 940):
            c.line([(52, sy), (164, sy)], w=2.2, col=INK_SOFT, seed=int(sy))
        for bx, by, bw, bh, bcol in [(66, 520, 22, 96, BLUEGRAY),
                                     (92, 535, 18, 81, SCREEN),
                                     (114, 510, 28, 106, METAL),
                                     (62, 680, 30, 96, SHADOW),
                                     (98, 695, 22, 81, BLUEGRAY),
                                     (124, 668, 26, 108, SCREEN)]:
            c.rrect(bx, by, bx + bw, by + bh, 2, fill=bcol, outline=INK_SOFT,
                    w=1.4, seed=bx + by)
        window(c, 812, 448, 186, 205, night=False)
    # 地面与墙脚线
    c.line([(28, 1235), (1052, 1235)], w=2.0, col=INK_SOFT, jitter=0.9, seed=101)
    c.poly([(28, 1235), (1052, 1235), (1052, 1440), (28, 1440)],
           fill=(240, 243, 247), outline=None, hatch=(BLUEGRAY, 24, 38), seed=102)
    for k in range(3):
        sx = 120 + k * 340 + r.uniform(-20, 20)
        c.line([(sx, 1395), (sx + 160, 1395)], w=1.0, col=BLUEGRAY, seed=110 + k)


def floor_shadow(c, cx, y, rx, ry=14, seed=0, col=BLUEGRAY):
    c.oval(cx, y, rx, ry, fill=col, outline=None, wobble=0.6, seed=seed)
    hatch_poly(c.d, [(cx + rx * math.cos(a), y + ry * math.sin(a))
                     for a in [2 * math.pi * i / 24 for i in range(24)]],
               SHADOW, spacing=6, angle=35, w=0.9, seed=seed)


# ── 家具与道具 ───────────────────────────────────────────────
def desk(c, x0=360, x1=1020, top=1060, front=1160, seed=1):
    c.poly([(x0 + 16, top), (x1 - 16, top), (x1, front), (x0, front)],
           fill=WOOD, outline=INK, w=2.8, hatch=(WOOD_SH, 22, -32), seed=seed)
    c.rrect(x0 + 4, front, x1 - 4, front + 28, 3,
            fill=WOOD_SH, outline=INK, w=2.4, seed=seed + 1)
    for lx in (x0 + 42, x1 - 62):
        c.poly([(lx, front + 28), (lx + 24, front + 28),
                (lx + 22, 1400), (lx + 2, 1400)],
               fill=WOOD, outline=INK, w=2.4, hatch=(WOOD_SH, 16, 70), seed=seed + lx)
    floor_shadow(c, (x0 + x1) / 2, 1402, (x1 - x0) * 0.44, 12, seed=seed + 9)


def chair(c, x=225, ground=1380, seed=1):
    c.rrect(x - 95, ground - 270, x - 55, ground - 30, 8,
            fill=METAL, outline=INK, w=2.4, hatch=(METAL_SH, 14, 60), seed=seed)
    c.rrect(x - 120, ground - 150, x + 95, ground - 122, 8,
            fill=SWEATER, outline=INK, w=2.4, seed=seed + 1)
    c.line([(x - 82, ground - 122), (x - 96, ground)], w=3.0, col=INK, seed=seed + 2)
    c.line([(x + 72, ground - 122), (x + 86, ground)], w=3.0, col=INK, seed=seed + 3)
    floor_shadow(c, x - 10, ground + 4, 120, 10, seed=seed + 4)


def draw_screen(c, lines, x, y, w, h, glow=False, seed=1, align="left"):
    """屏幕大字内容，清晰可读不缩成细字。"""
    if glow:
        c.rrect(x - 8, y - 8, x + w + 8, y + h + 8, 8,
                fill=SCREEN_GLOW, outline=None, seed=seed)
    c.rrect(x, y, x + w, y + h, 6, fill=SCREEN, outline=INK, w=2.6, seed=seed)
    c.line([(x + 8, y + 30), (x + w - 8, y + 30)], w=1.4,
           col=(150, 174, 200), seed=seed + 1)
    for i, (dx, dy) in enumerate([(12, 12), (26, 12), (40, 12)]):
        c.oval(x + dx, y + 15, 4, 4, fill=(180, 152, 148) if i == 0 else BLUEGRAY,
               outline=None, seed=seed + i)
    if not lines:
        return
    n = len(lines)
    size = min(30.0, (h - 70) / (n * 1.55))
    size = min(size, (w - 44) / max(c.text_width(t, 1.0) for t in lines))
    size = max(15.0, round(size, 1))
    for i, s in enumerate(lines):
        tw = c.text_width(s, size)
        tx = x + (w - tw) / 2 if align == "center" else x + 22
        ty = y + 72 + i * size * 1.55
        c.text(tx, ty, s, size, col=SCREEN_DARK if glow else INK)


def laptop(c, x=690, base_y=1060, w=360, h=290, open=True, lines=None,
           glow=False, seed=1, sticker=True):
    if open:
        sx0, sx1 = x - w / 2, x + w / 2
        sy0, sy1 = base_y - h, base_y - 12
        c.rrect(sx0 - 8, sy0 - 8, sx1 + 8, sy1 + 8, 8,
                fill=METAL, outline=INK, w=2.8, hatch=(METAL_SH, 24, -40), seed=seed)
        draw_screen(c, lines or [], sx0 + 6, sy0 + 6, w - 12, h - 24,
                     glow=glow, seed=seed + 2)
        c.poly([(sx0 - 22, base_y - 12), (sx1 + 22, base_y - 12),
                (sx1 + 34, base_y + 18), (sx0 - 34, base_y + 18)],
               fill=METAL, outline=INK, w=2.8, seed=seed + 3)
        c.line([(sx0 + 50, base_y + 4), (sx1 - 50, base_y + 4)],
               w=1.6, col=INK_SOFT, seed=seed + 4)
        if sticker:
            # 机身一角小猫贴纸
            c.oval(sx1 - 34, sy1 - 14, 14, 11, fill=ORANGE_LIGHT,
                   outline=INK_SOFT, w=1.2, seed=seed + 5)
            c.poly([(sx1 - 45, sy1 - 20), (sx1 - 41, sy1 - 32), (sx1 - 35, sy1 - 22)],
                   fill=ORANGE, outline=INK_SOFT, w=1.1, seed=seed + 6)
            c.poly([(sx1 - 23, sy1 - 22), (sx1 - 27, sy1 - 32), (sx1 - 32, sy1 - 21)],
                   fill=ORANGE, outline=INK_SOFT, w=1.1, seed=seed + 7)
    else:
        c.poly([(x - w / 2 - 18, base_y - 14), (x + w / 2 + 18, base_y - 14),
                (x + w / 2 + 26, base_y + 2), (x - w / 2 - 26, base_y + 2)],
               fill=METAL, outline=INK, w=2.6, hatch=(METAL_SH, 22, -35), seed=seed)
        c.line([(x - 40, base_y - 7), (x + 40, base_y - 7)],
               w=1.4, col=INK_SOFT, seed=seed + 1)


def keyboard(c, x0=450, y0=1104, w=340, h=54, highlight=None, show_666=False, seed=1):
    c.poly([(x0 + 12, y0), (x0 + w - 12, y0), (x0 + w, y0 + h), (x0, y0 + h)],
           fill=(74, 82, 94), outline=INK, w=2.4, seed=seed)
    rows = 3
    cols = 12
    for r in range(rows):
        for col_i in range(cols):
            kx = x0 + 16 + col_i * (w - 32) / cols
            ky = y0 + 7 + r * (h - 14) / rows
            kw = (w - 38) / cols
            kh = (h - 20) / rows
            is_hl = (highlight == "ctrl" and r == 2 and col_i in (0, 1)) or \
                    (highlight == "f5" and r == 0 and col_i in (4, 5)) or \
                    (highlight == "power" and r == 0 and col_i == 11)
            kc = RED if is_hl else (108, 118, 132)
            c.rrect(kx, ky, kx + kw - 3, ky + kh - 2, 2, fill=kc,
                    outline=INK_SOFT, w=0.9, seed=seed + r * 13 + col_i)
    if show_666:
        c.text(x0 - 50, y0 - 64, "6666666", 26, col=RED)


def router(c, x=930, y=1092, bent=False, seed=1):
    c.rrect(x - 44, y - 4, x + 44, y + 28, 6, fill=(246, 248, 250),
            outline=INK, w=2.4, hatch=(SHADOW, 10, -50), seed=seed)
    for i, dx in enumerate((-22, 22)):
        if bent and i == 1:
            c.line([(x + dx, y - 4), (x + dx + 10, y - 66), (x + dx + 48, y - 84)],
                   w=4.2, col=INK, seed=seed + 10 + i)
        else:
            c.line([(x + dx, y - 4), (x + dx + (i * 8 - 4), y - 88)],
                   w=4.2, col=INK, seed=seed + 10 + i)
        c.oval(x + dx + (48 if (bent and i == 1) else (i * 8 - 4)),
               y - (84 if (bent and i == 1) else 88), 4, 4, fill=INK, outline=None, seed=seed)
    for i in range(3):
        c.oval(x - 24 + i * 18, y + 16, 3, 3, fill=(110, 160, 200), outline=None, seed=seed + 20 + i)


def draw_mouse(c, x=855, y=1128, seed=1):
    c.oval(x, y, 26, 36, fill=(92, 102, 116), outline=INK, w=2.2, seed=seed)
    c.line([(x, y - 30), (x, y - 4)], w=1.4, col=INK_SOFT, seed=seed + 1)


def can(c, x, y, s=1.0, flavor="chicken", seed=1):
    c.poly([(x - 34 * s, y - 58 * s), (x + 34 * s, y - 58 * s),
            (x + 32 * s, y), (x - 32 * s, y)],
           fill=CANNED, outline=INK, w=2.2, hatch=(METAL_SH, 9, -45), seed=seed)
    c.oval(x, y - 58 * s, 34 * s, 10 * s, fill=(232, 238, 244), outline=INK,
           w=2.0, seed=seed + 1)
    c.oval(x + 6 * s, y - 60 * s, 12 * s, 4 * s, fill=None, outline=INK, w=1.4, seed=seed + 2)
    c.rrect(x - 26 * s, y - 44 * s, x + 26 * s, y - 16 * s, 3,
            fill=(242, 246, 250), outline=INK_SOFT, w=1.3, seed=seed + 3)
    if flavor == "chicken":
        c.oval(x - 4 * s, y - 30 * s, 10 * s, 7 * s, fill=ORANGE, outline=INK_SOFT, w=1.2, seed=seed + 4)
        c.line([(x + 4 * s, y - 30 * s), (x + 17 * s, y - 35 * s)], w=3.0 * s,
               col=WHITE_FUR, seed=seed + 5)
        c.oval(x + 18 * s, y - 36 * s, 4 * s, 4 * s, fill=WHITE_FUR, outline=INK_SOFT, w=1.0, seed=seed + 6)
    else:
        c.poly([(x - 16 * s, y - 30 * s), (x + 10 * s, y - 38 * s),
                (x + 18 * s, y - 30 * s), (x + 10 * s, y - 22 * s)],
               fill=BLUEGRAY, outline=INK_SOFT, w=1.2, seed=seed + 4)


def noodle_bowl(c, x, y, s=1.0, seed=1):
    c.poly([(x - 66 * s, y - 52 * s), (x + 66 * s, y - 52 * s),
            (x + 46 * s, y), (x - 46 * s, y)],
           fill=(250, 250, 252), outline=INK, w=2.4, hatch=(SHADOW, 11, 55), seed=seed)
    c.oval(x, y - 52 * s, 66 * s, 14 * s, fill=NOODLE, outline=INK, w=2.2, seed=seed + 1)
    for i, dx in enumerate((-24, 4, 30)):
        c.line([(x + dx * s, y - 64 * s), (x + (dx + 8) * s, y - 110 * s),
                (x + (dx - 6) * s, y - 148 * s)],
               w=1.8, col=BLUEGRAY, jitter=1.4, seed=seed + 10 + i)
    c.line([(x + 12 * s, y - 60 * s), (x + 96 * s, y - 125 * s)],
           w=2.6, col=WOOD_SH, seed=seed + 20)
    c.line([(x + 24 * s, y - 60 * s), (x + 108 * s, y - 118 * s)],
           w=2.6, col=WOOD_SH, seed=seed + 21)


def coffee(c, x, y, s=1.0, seed=1):
    c.poly([(x - 20 * s, y - 46 * s), (x + 20 * s, y - 46 * s),
            (x + 15 * s, y), (x - 15 * s, y)],
           fill=(246, 248, 250), outline=INK, w=2.0, seed=seed)
    c.oval(x, y - 46 * s, 20 * s, 6 * s, fill=(128, 108, 96), outline=INK, w=1.6, seed=seed + 1)


def bug_icon(c, x, y, s=1.0, seed=1):
    c.oval(x, y, 13 * s, 17 * s, fill=(88, 96, 108), outline=INK, w=1.8, seed=seed)
    c.line([(x, y - 16 * s), (x, y + 16 * s)], w=1.2, col=INK, seed=seed + 1)
    for dy in (-8, 0, 8):
        c.line([(x - 12 * s, y + dy * s), (x - 24 * s, y + (dy - 6) * s)],
               w=1.6, col=INK, seed=seed + dy)
        c.line([(x + 12 * s, y + dy * s), (x + 24 * s, y + (dy - 6) * s)],
               w=1.6, col=INK, seed=seed + dy + 30)


def motion(c, x, y, angles=None, col=INK_SOFT, seed=1):
    for i, a in enumerate(angles or [-50, -25, 0, 25, 50]):
        rad = math.radians(a)
        x1, y1 = x + 28 * math.cos(rad), y + 28 * math.sin(rad)
        x2, y2 = x + 46 * math.cos(rad), y + 46 * math.sin(rad)
        c.line([(x1, y1), (x2, y2)], w=1.8, col=col, seed=seed + i)


# ── 角色：我（养猫的程序员）──────────────────────────────────
def draw_owner(c, x=225, ground=1380, s=1.0, pose="typing", mood="neutral",
               facing=1, seed=1):
    """脚底锚定 ground；深灰连帽卫衣、圆框眼镜、黑短发略乱、牛仔裤、白帆布鞋。"""
    f = facing
    # 椅子
    chair(c, x - 16 * f, ground, seed=seed + 1)
    hip = (x, ground - 178 * s)
    sh = (x + 12 * f * s, ground - 328 * s)
    head = (x + 22 * f * s, ground - 392 * s)

    # 腿与鞋（坐姿，膝在右前方）
    knee = (x + 122 * f * s, ground - 168 * s)
    ankle = (x + 116 * f * s, ground - 16 * s)
    c.poly([(hip[0] - 26 * s, hip[1] - 18 * s), (knee[0], knee[1] - 28 * s),
            (knee[0] + 8 * s, knee[1] + 20 * s), (hip[0] - 18 * s, hip[1] + 30 * s)],
           fill=JEANS, outline=INK, w=2.6, hatch=(SCREEN_DARK, 12, 55), seed=seed + 2)
    c.poly([(knee[0] - 18 * s, knee[1] - 8 * s), (knee[0] + 30 * s, knee[1] - 8 * s),
            (ankle[0] + 24 * s, ankle[1]), (ankle[0] - 20 * s, ankle[1])],
           fill=JEANS, outline=INK, w=2.6, hatch=(SCREEN_DARK, 12, 55), seed=seed + 3)
    c.poly([(ankle[0] - 24 * s, ankle[1] - 4 * s), (ankle[0] + 28 * s, ankle[1] - 4 * s),
            (ankle[0] + 38 * s, ground + 2 * s), (ankle[0] - 28 * s, ground + 2 * s)],
           fill=SHOE, outline=INK, w=2.4, seed=seed + 4)
    c.line([(ankle[0] - 24 * s, ground - 8 * s), (ankle[0] + 32 * s, ground - 8 * s)],
           w=1.4, col=INK_SOFT, seed=seed + 5)

    # 躯干（深灰连帽卫衣）
    c.poly([(hip[0] - 52 * s, hip[1] + 10 * s), (sh[0] - 54 * s, sh[1] + 6 * s),
            (sh[0] + 46 * s, sh[1] + 4 * s), (hip[0] + 52 * s, hip[1] + 10 * s)],
           fill=SWEATER, outline=INK, w=2.8, hatch=(SWEATER_SH, 13, -48), seed=seed + 6)
    # 帽子与帽绳
    c.line([(sh[0] - 44 * s, sh[1] + 8 * s), (sh[0] - 12 * s, sh[1] + 58 * s),
            (sh[0] + 34 * s, sh[1] + 10 * s)], w=2.4, col=INK, seed=seed + 7)
    for dx in (-6, 18):
        c.line([(sh[0] + dx * s, sh[1] + 34 * s),
                (sh[0] + (dx + 2) * s, sh[1] + 108 * s)],
               w=2.0, col=(228, 232, 238), seed=seed + 8 + dx)

    # 手臂（按姿势决定手部）
    if pose == "typing":
        hand = (x + 215 * s, ground - 238 * s)
    elif pose == "stare":
        hand = (x + 120 * s, ground - 245 * s)
    elif pose == "tired":
        hand = (x + 160 * s, ground - 250 * s)
    elif pose in ("wake", "rub_eyes"):
        hand = (head[0] + 14 * s, head[1] - 10 * s)
    elif pose == "smile":
        hand = (x + 170 * s, ground - 240 * s)
    elif pose == "chin":
        hand = (head[0] + 18 * s, head[1] + 44 * s)
    elif pose == "three":
        hand = (x + 185 * s, ground - 280 * s)
    else:
        hand = (x + 180 * s, ground - 245 * s)

    elbow = (sh[0] + 78 * s, sh[1] + 74 * s)
    c.poly([(sh[0] + 30 * s, sh[1] + 14 * s), (sh[0] + 46 * s, sh[1] + 54 * s),
            (elbow[0] + 12 * s, elbow[1] + 18 * s), (elbow[0] - 14 * s, elbow[1] - 8 * s)],
           fill=SWEATER, outline=INK, w=2.4, seed=seed + 12)
    c.poly([(elbow[0] - 12 * s, elbow[1] - 8 * s), (elbow[0] + 14 * s, elbow[1] + 18 * s),
            (hand[0] + 10 * s, hand[1] + 12 * s), (hand[0] - 10 * s, hand[1] - 10 * s)],
           fill=SKIN, outline=INK, w=2.2, seed=seed + 13)
    c.oval(hand[0], hand[1], 16 * s, 12 * s, fill=SKIN, outline=INK, w=2.0, seed=seed + 14)
    if pose == "three":
        for i, dx in enumerate((-10, 2, 14)):
            c.line([(hand[0] + dx * s, hand[1] - 6 * s),
                    (hand[0] + dx * s, hand[1] - 34 * s)], w=2.6, col=INK, seed=seed + 15 + i)

    # 颈部与头
    c.rrect(head[0] - 18 * s, head[1] + 34 * s, head[0] + 20 * s,
            sh[1] + 18 * s, 6, fill=SKIN, outline=INK, w=2.2, seed=seed + 18)
    c.oval(head[0], head[1], 50 * s, 58 * s, fill=SKIN, outline=INK, w=2.6,
           hatch=(SKIN_SH, 16, 60) if mood == "tired" else None, seed=seed + 19)
    # 黑短发略乱，无刘海
    c.poly([(head[0] - 52 * s, head[1] - 12 * s),
            (head[0] - 48 * s, head[1] - 52 * s),
            (head[0] - 22 * s, head[1] - 66 * s),
            (head[0] + 6 * s, head[1] - 60 * s),
            (head[0] + 38 * s, head[1] - 64 * s),
            (head[0] + 52 * s, head[1] - 34 * s),
            (head[0] + 46 * s, head[1] - 12 * s),
            (head[0] + 24 * s, head[1] - 30 * s),
            (head[0] - 16 * s, head[1] - 26 * s)],
           fill=INK, outline=INK, w=2.0, seed=seed + 20)
    for i, (hx, hy) in enumerate([(-30, -62), (-8, -70), (22, -70), (40, -58)]):
        c.line([(head[0] + hx * s, head[1] + hy * s),
                (head[0] + (hx + 6) * s, head[1] + (hy - 12) * s)],
               w=2.4, col=INK, seed=seed + 21 + i)
    # 圆框细金属眼镜
    for ex in (-17, 19):
        c.oval(head[0] + ex * s, head[1] + 2 * s, 15 * s, 13 * s,
               fill=None, outline=INK, w=1.8, wobble=0.3, seed=seed + 25 + ex)
    c.line([(head[0] - 2 * s, head[1] + 2 * s), (head[0] + 4 * s, head[1] + 2 * s)],
           w=1.6, col=INK, seed=seed + 28)
    c.line([(head[0] - 32 * s, head[1] + 1 * s), (head[0] - 46 * s, head[1] - 2 * s)],
           w=1.4, col=INK, seed=seed + 29)
    # 眉眼与嘴（克制真实）
    if mood == "tired":
        c.line([(head[0] - 24 * s, head[1] - 2 * s), (head[0] - 10 * s, head[1] + 2 * s)],
               w=1.8, col=INK, seed=seed + 30)
        c.line([(head[0] + 12 * s, head[1] + 2 * s), (head[0] + 26 * s, head[1] - 2 * s)],
               w=1.8, col=INK, seed=seed + 31)
        c.line([(head[0] + 8 * s, head[1] + 34 * s), (head[0] + 24 * s, head[1] + 34 * s)],
               w=1.8, col=INK, seed=seed + 32)
    elif mood == "surprise":
        for ex in (-17, 19):
            c.oval(head[0] + ex * s, head[1] + 2 * s, 3.5 * s, 4.5 * s,
                   fill=INK, outline=None, seed=seed + 33 + ex)
        c.oval(head[0] + 8 * s, head[1] + 34 * s, 5 * s, 6 * s,
               fill=None, outline=INK, w=1.8, seed=seed + 36)
    elif mood == "warm":
        for ex in (-17, 19):
            c.line([(head[0] + (ex - 6) * s, head[1] + 4 * s),
                    (head[0] + ex * s, head[1] + 7 * s),
                    (head[0] + (ex + 6) * s, head[1] + 4 * s)],
                   w=1.8, col=INK, seed=seed + 37 + ex)
        c.line([(head[0] - 2 * s, head[1] + 33 * s),
                (head[0] + 9 * s, head[1] + 39 * s),
                (head[0] + 22 * s, head[1] + 32 * s)], w=1.8, col=INK, seed=seed + 40)
    else:
        for ex in (-17, 19):
            c.oval(head[0] + ex * s, head[1] + 3 * s, 3 * s, 3.5 * s,
                   fill=INK, outline=None, seed=seed + 41 + ex)
        c.line([(head[0] + 2 * s, head[1] + 34 * s), (head[0] + 19 * s, head[1] + 34 * s)],
               w=1.8, col=INK, seed=seed + 44)
    if pose == "rub_eyes":
        c.oval(head[0] + 25 * s, head[1] - 6 * s, 16 * s, 12 * s,
               fill=SKIN, outline=INK, w=2.0, seed=seed + 45)


def draw_colleague(c, x=830, ground=1380, s=0.9, seed=1):
    """浅灰衬衫短发，不抢戏。"""
    hip = (x, ground - 178 * s)
    sh = (x, ground - 325 * s)
    head = (x, ground - 388 * s)
    c.poly([(hip[0] - 26 * s, hip[1]), (hip[0] - 12 * s, ground - 16 * s),
            (hip[0] + 14 * s, ground - 16 * s), (hip[0] + 26 * s, hip[1])],
           fill=JEANS, outline=INK, w=2.4, seed=seed)
    c.oval(hip[0] - 12 * s, ground - 6 * s, 24 * s, 9 * s, fill=SHOE, outline=INK, w=2.0, seed=seed + 1)
    c.oval(hip[0] + 18 * s, ground - 6 * s, 24 * s, 9 * s, fill=SHOE, outline=INK, w=2.0, seed=seed + 2)
    c.poly([(hip[0] - 46 * s, hip[1] + 8 * s), (sh[0] - 44 * s, sh[1]),
            (sh[0] + 44 * s, sh[1]), (hip[0] + 46 * s, hip[1] + 8 * s)],
           fill=(206, 211, 218), outline=INK, w=2.4, hatch=(METAL_SH, 14, 45), seed=seed + 3)
    c.line([(sh[0], sh[1] + 6 * s), (sh[0], hip[1])], w=1.6, col=INK_SOFT, seed=seed + 4)
    c.poly([(sh[0] - 44 * s, sh[1] + 10 * s), (sh[0] - 62 * s, hip[1] - 10 * s),
            (sh[0] - 42 * s, hip[1] - 6 * s), (sh[0] - 28 * s, sh[1] + 36 * s)],
           fill=(206, 211, 218), outline=INK, w=2.2, seed=seed + 5)
    c.oval(head[0], head[1], 44 * s, 52 * s, fill=SKIN, outline=INK, w=2.4, seed=seed + 6)
    c.poly([(head[0] - 45 * s, head[1] - 10 * s), (head[0] - 42 * s, head[1] - 46 * s),
            (head[0] + 42 * s, head[1] - 46 * s), (head[0] + 45 * s, head[1] - 12 * s),
            (head[0] + 12 * s, head[1] - 26 * s), (head[0] - 18 * s, head[1] - 22 * s)],
           fill=INK, outline=INK, w=1.8, seed=seed + 7)
    for ex in (-15, 14):
        c.oval(head[0] + ex * s, head[1] + 3 * s, 3 * s, 3 * s, fill=INK, outline=None, seed=seed + 8 + ex)
    c.line([(head[0] - 4 * s, head[1] + 29 * s), (head[0] + 12 * s, head[1] + 29 * s)],
           w=1.8, col=INK, seed=seed + 12)


# ── 角色：米粒（橘白圆滚滚）与饭团（纯黑敏捷）────────────────
def draw_cat(c, x, paw_y, s=1.0, which="mili", pose="sit", facing=-1,
             night=False, seed=1):
    """四爪基线锚定 paw_y；米粒=橘白圆滚滚，饭团=纯黑苗条敏捷。"""
    f = facing
    mili = which == "mili"
    body_col = ORANGE if mili else BLACK_FUR
    hatch_col = (ORANGE_DARK, 9, 48) if mili else (BLACK_HI, 11, 52)
    eye_col = AMBER

    # 姿态参数
    if pose == "sit":
        rx, ry = (82 * s, 74 * s) if mili else (52 * s, 76 * s)
        bc = (x, paw_y - ry - 20 * s)
        hc = (x + 46 * f * s, paw_y - 168 * s)
        tail = [(x - 62 * f * s, paw_y - 60 * s),
                (x - 118 * f * s, paw_y - 86 * s),
                (x - 150 * f * s, paw_y - 44 * s),
                (x - 132 * f * s, paw_y - 6 * s)] if mili else [
                (x - 40 * f * s, paw_y - 60 * s),
                (x - 110 * f * s, paw_y - 110 * s),
                (x - 158 * f * s, paw_y - 180 * s),
                (x - 132 * f * s, paw_y - 228 * s)]
        paws = [(x - 34 * s, paw_y - 8 * s), (x + 34 * s, paw_y - 8 * s)]
    elif pose == "keyboard_sit":
        rx, ry = (104 * s, 66 * s) if mili else (62 * s, 62 * s)
        bc = (x, paw_y - ry - 6 * s)
        hc = (x + 62 * f * s, paw_y - 122 * s)
        tail = [(x - 70 * f * s, paw_y - 55 * s),
                (x - 148 * f * s, paw_y - 92 * s),
                (x - 186 * f * s, paw_y - 48 * s),
                (x - 164 * f * s, paw_y - 10 * s)]
        paws = [(x + 36 * f * s, paw_y - 4 * s), (x - 28 * f * s, paw_y - 4 * s)]
    elif pose == "tap":
        rx, ry = (76 * s, 62 * s) if mili else (48 * s, 62 * s)
        bc = (x, paw_y - ry - 22 * s)
        hc = (x + 40 * f * s, paw_y - 154 * s)
        tail = [(x - 54 * f * s, paw_y - 60 * s),
                (x - 120 * f * s, paw_y - 100 * s),
                (x - 150 * f * s, paw_y - 56 * s)]
        paws = [(x - 30 * s, paw_y - 4 * s), (x + 32 * s, paw_y - 34 * s)]
    elif pose == "jump":
        rx, ry = (88 * s, 50 * s) if mili else (56 * s, 44 * s)
        bc = (x, paw_y - 96 * s)
        hc = (x + 92 * f * s, paw_y - 156 * s)
        tail = [(x - 72 * f * s, paw_y - 88 * s),
                (x - 152 * f * s, paw_y - 130 * s),
                (x - 190 * f * s, paw_y - 96 * s)]
        paws = [(x + 88 * f * s, paw_y - 62 * s), (x + 48 * f * s, paw_y - 54 * s)]
    elif pose == "sleep":
        rx, ry = (92 * s, 54 * s) if mili else (64 * s, 46 * s)
        bc = (x, paw_y - ry - 6 * s)
        hc = (x + 62 * f * s, paw_y - 72 * s)
        tail = [(x - 72 * f * s, paw_y - 40 * s), (x - 128 * f * s, paw_y - 30 * s),
                (x - 100 * f * s, paw_y - 6 * s)]
        paws = [(x + 40 * s, paw_y - 8 * s), (x - 20 * s, paw_y - 8 * s)]
    elif pose == "press":
        rx, ry = (78 * s, 68 * s) if mili else (48 * s, 68 * s)
        bc = (x - 25 * f * s, paw_y - ry - 26 * s)
        hc = (x + 30 * f * s, paw_y - 168 * s)
        tail = [(x - 80 * f * s, paw_y - 72 * s), (x - 140 * f * s, paw_y - 120 * s),
                (x - 170 * f * s, paw_y - 70 * s)]
        paws = [(x + 62 * f * s, paw_y - 2 * s), (x - 10 * s, paw_y - 12 * s)]
    elif pose == "eat":
        rx, ry = (80 * s, 62 * s) if mili else (50 * s, 64 * s)
        bc = (x, paw_y - ry - 14 * s)
        hc = (x + 36 * f * s, paw_y - 62 * s)
        tail = [(x - 60 * f * s, paw_y - 52 * s), (x - 122 * f * s, paw_y - 62 * s),
                (x - 144 * f * s, paw_y - 24 * s)]
        paws = [(x + 24 * f * s, paw_y - 14 * s), (x - 14 * f * s, paw_y - 14 * s)]
    elif pose == "look_up":
        rx, ry = (76 * s, 66 * s) if mili else (48 * s, 70 * s)
        bc = (x, paw_y - ry - 18 * s)
        hc = (x + 34 * f * s, paw_y - 172 * s)
        tail = [(x - 56 * f * s, paw_y - 56 * s), (x - 120 * f * s, paw_y - 96 * s),
                (x - 148 * f * s, paw_y - 44 * s)]
        paws = [(x - 26 * s, paw_y - 8 * s), (x + 30 * s, paw_y - 8 * s)]
    else:
        rx, ry = (76 * s, 66 * s) if mili else (48 * s, 70 * s)
        bc = (x, paw_y - ry - 18 * s)
        hc = (x + 38 * f * s, paw_y - 160 * s)
        tail = [(x - 54 * f * s, paw_y - 56 * s), (x - 115 * f * s, paw_y - 86 * s),
                (x - 140 * f * s, paw_y - 44 * s)]
        paws = [(x - 28 * s, paw_y - 8 * s), (x + 30 * s, paw_y - 8 * s)]

    # 尾巴（先画，位于身体后；Catmull-Rom 平滑 + 墨线描边）
    tail = smooth_curve(tail, steps=7)
    tw = (20 if mili else 12) * s
    c.line(tail, w=tw + 4.4, col=INK, seed=seed + 1)
    c.line(tail, w=tw, col=body_col, seed=seed + 1)
    if mili:
        for t in (0.42, 0.68):
            i = min(len(tail) - 2, int(t * (len(tail) - 1)))
            px, py = tail[i]
            c.line([(px - 7 * s, py - 7 * s), (px + 7 * s, py + 7 * s)],
                   w=3.0 * s, col=ORANGE_DARK, seed=seed + int(t * 10))
    # 身体
    c.oval(bc[0], bc[1], rx, ry, fill=body_col, outline=INK, w=2.8,
           hatch=hatch_col, wobble=1.0, seed=seed + 2)
    if mili:
        # 白色肚皮 / 白围兜
        c.oval(bc[0] + 18 * f * s, bc[1] + ry * 0.34, rx * 0.54, ry * 0.58,
               fill=WHITE_FUR, outline=INK_SOFT, w=1.4, wobble=0.8, seed=seed + 3)
        for dy in (-ry * 0.5, -ry * 0.24):
            c.line([(bc[0] - rx * 0.55, bc[1] + dy),
                    (bc[0] - rx * 0.18, bc[1] + dy + 8 * s)],
                   w=4.0 * s, col=ORANGE_DARK, seed=seed + int(dy))
    else:
        # 黑猫蓝灰高光排线
        c.oval(bc[0] - rx * 0.26, bc[1] - ry * 0.28, rx * 0.24, ry * 0.32,
               fill=None, outline=BLACK_HI, w=1.6, wobble=0.6, seed=seed + 3)
    # 爪子
    for i, (px, py) in enumerate(paws):
        c.oval(px, py, 18 * s, 11 * s,
               fill=WHITE_FUR if mili else BLACK_FUR, outline=INK, w=2.0,
               wobble=0.4, seed=seed + 10 + i)
        if not mili:
            c.line([(px - 5 * s, py + 2 * s), (px - 5 * s, py + 7 * s)],
                   w=1.2, col=BLACK_HI, seed=seed + 12 + i)
            c.line([(px + 5 * s, py + 2 * s), (px + 5 * s, py + 7 * s)],
                   w=1.2, col=BLACK_HI, seed=seed + 14 + i)

    # 头与耳朵
    hr = (46 if mili else 38) * s
    c.oval(hc[0], hc[1], hr * 1.08, hr * 0.96, fill=body_col, outline=INK,
           w=2.8, hatch=hatch_col, wobble=0.8, seed=seed + 20)
    for side in (-1, 1):
        ex = hc[0] + side * hr * 0.62
        ey = hc[1] - hr * 0.7
        c.poly([(ex - 15 * s, ey + 14 * s), (ex + side * 4 * s, ey - 26 * s),
                (ex + 15 * s, ey + 14 * s)],
               fill=body_col, outline=INK, w=2.4, seed=seed + 21 + side)
        c.poly([(ex - 7 * s, ey + 8 * s), (ex + side * 2 * s, ey - 13 * s),
                (ex + 7 * s, ey + 8 * s)],
               fill=(238, 196, 182) if mili else BLACK_HI, outline=None, seed=seed + 24 + side)
    if mili:
        # 头顶一小撮橘毛 + 白围兜延伸
        c.line([(hc[0] - 3 * s, hc[1] - hr * 0.95),
                (hc[0] + 4 * s, hc[1] - hr * 1.25),
                (hc[0] + 12 * s, hc[1] - hr * 0.96)],
               w=3.0 * s, col=ORANGE_DARK, seed=seed + 26)
        c.oval(hc[0] + 6 * f * s, hc[1] + hr * 0.52, hr * 0.52, hr * 0.32,
               fill=WHITE_FUR, outline=None, wobble=0.5, seed=seed + 27)
        for dx in (-10, 6):
            c.line([(hc[0] + dx * s, hc[1] - hr * 0.82),
                    (hc[0] + (dx + 6) * s, hc[1] - hr * 0.42)],
                   w=3.0 * s, col=ORANGE_DARK, seed=seed + 28 + dx)
    # 眼睛
    eye_y = hc[1] - hr * 0.02
    if pose == "sleep":
        for ex in (-15, 17):
            c.line([(hc[0] + (ex - 7) * s, eye_y),
                    (hc[0] + ex * s, eye_y + 5 * s),
                    (hc[0] + (ex + 7) * s, eye_y)],
                   w=2.2, col=INK if mili else (226, 232, 240), seed=seed + 30 + ex)
    else:
        for ex in (-16, 16):
            ecx = hc[0] + ex * s + 4 * f * s
            c.oval(ecx, eye_y, 9.5 * s, 10.5 * s,
                   fill=eye_col, outline=INK if mili else (180, 190, 204),
                   w=1.6, wobble=0.3, seed=seed + 31 + ex)
            c.oval(ecx, eye_y, 3.4 * s, 7.0 * s, fill=INK, outline=None,
                   wobble=0.2, seed=seed + 34 + ex)
            c.oval(ecx - 3 * s, eye_y - 4 * s, 2.2 * s, 2.2 * s,
                   fill=WHITE_FUR, outline=None, seed=seed + 36 + ex)
    # 鼻、嘴、须
    nx, ny = hc[0] + 4 * f * s, hc[1] + hr * 0.32
    c.poly([(nx - 5 * s, ny - 3 * s), (nx + 5 * s, ny - 3 * s), (nx, ny + 4 * s)],
           fill=(224, 152, 148), outline=INK if mili else (180, 190, 204), w=1.3, seed=seed + 40)
    c.line([(nx, ny + 4 * s), (nx - 6 * s, ny + 10 * s)], w=1.4,
           col=INK if mili else (180, 190, 204), seed=seed + 41)
    c.line([(nx, ny + 4 * s), (nx + 7 * s, ny + 10 * s)], w=1.4,
           col=INK if mili else (180, 190, 204), seed=seed + 42)
    wcol = INK_SOFT if mili else (150, 164, 182)
    for side in (-1, 1):
        for dy in (-4, 4):
            c.line([(hc[0] + side * hr * 0.55, ny + dy * s),
                    (hc[0] + side * (hr + 32) * s, ny + (dy - 6) * s)],
                   w=1.2, col=wcol, seed=seed + 44 + side * 3 + dy)
    if pose == "sleep":
        for i, (zx, zy) in enumerate([(hc[0] + 62 * s, hc[1] - 40 * s),
                                      (hc[0] + 84 * s, hc[1] - 72 * s)]):
            c.line([(zx - 8 * s, zy - 8 * s), (zx + 8 * s, zy - 8 * s),
                    (zx - 8 * s, zy + 8 * s), (zx + 8 * s, zy + 8 * s)],
                   w=1.6, col=INK_SOFT, seed=seed + 50 + i)


# ── 通用舞台组合 ─────────────────────────────────────────────
def workstation(c, kind="day", screen_lines=None, glow=False, keyboard_hl=None,
                show_666=False, closed=False, router_bent=False, mouse=False,
                owner_pose="typing", owner_mood="neutral", seed=1):
    scene_base(c, kind)
    desk(c, seed=seed + 1)
    laptop(c, open=not closed, lines=screen_lines, glow=glow, seed=seed + 2)
    if not closed:
        keyboard(c, highlight=keyboard_hl, show_666=show_666, seed=seed + 3)
    if router_bent:
        router(c, bent=True, seed=seed + 4)
    if mouse:
        draw_mouse(c, seed=seed + 5)
    if owner_pose is not None:
        draw_owner(c, pose=owner_pose, mood=owner_mood, seed=seed + 6)


# ── 22 页分镜 ────────────────────────────────────────────────
def scene(c, name, seed):
    if name == "intro_mili":
        workstation(c, screen_lines=["猫语翻译器", "v0.1"], owner_pose=None, seed=seed)
        draw_cat(c, 630, 1112, s=1.15, which="mili", pose="keyboard_sit", facing=1, seed=seed + 20)
        motion(c, 540, 1082, angles=[120, 150, 175], col=RED, seed=seed + 21)
        c.line([(250, 1150), (410, 1150)], w=2.0, col=INK_SOFT, seed=seed + 22)
        draw_owner(c, 225, 1380, pose="stare", mood="warm", seed=seed + 23)

    elif name == "intro_fantuan":
        workstation(c, screen_lines=["保存中..."], keyboard_hl="power",
                    owner_pose=None, seed=seed)
        draw_cat(c, 690, 1096, s=1.05, which="fantuan", pose="press", facing=-1, seed=seed + 20)
        motion(c, 760, 1060, angles=[-90, -60, -120], col=RED, seed=seed + 21)
        c.poly([(530, 1010), (550, 960), (575, 1010)], fill=RED, outline=INK, w=1.6, seed=seed + 22)
        draw_owner(c, 225, 1380, pose="stare", mood="surprise", seed=seed + 23)

    elif name == "coding":
        workstation(c, screen_lines=["猫语翻译器", "听懂猫叫", "人猫无障碍"],
                    owner_pose="typing", seed=seed)
        draw_cat(c, 920, 1090, s=0.72, which="mili", pose="sit", facing=-1, seed=seed + 20)
        draw_cat(c, 420, 1400, s=0.66, which="fantuan", pose="sit", facing=1, seed=seed + 21)

    elif name == "all_nighter":
        workstation(c, kind="night", screen_lines=["喵 × 500", "调参中..."],
                    glow=True, owner_pose="tired", owner_mood="tired", seed=seed)
        for i, cx in enumerate((430, 505, 580)):
            coffee(c, cx, 1110 - (i % 2) * 6, s=0.72, seed=seed + 20 + i)
        c.line([(820, 860), (860, 830), (900, 880), (940, 815), (980, 865)],
               w=2.2, col=SCREEN_GLOW, seed=seed + 25)
        for i in range(5):
            c.line([(820 + i * 32, 905), (820 + i * 32, 885 - (i % 3) * 18)],
                   w=2.0, col=SCREEN_GLOW, seed=seed + 30 + i)
        draw_cat(c, 960, 1090, s=0.62, which="fantuan", pose="look_up", facing=-1, night=True, seed=seed + 40)

    elif name == "first_run":
        workstation(c, screen_lines=["喵。喵喵。喵——", "今天天气不错。"],
                    owner_pose="stare", owner_mood="surprise", seed=seed)
        c.rrect(470, 880, 890, 980, 6, fill=(246, 248, 252), outline=RED, w=2.2, seed=seed + 20)
        c.text(490, 945, "今天天气不错。", 32, col=RED)
        draw_cat(c, 940, 1090, s=0.66, which="mili", pose="sit", facing=-1, seed=seed + 21)

    elif name == "stare_router":
        workstation(c, kind="night", screen_lines=["翻译：今天天气不错"],
                    glow=True, router_bent=False, owner_pose="stare",
                    owner_mood="neutral", seed=seed)
        router(c, x=930, y=1060, bent=False, seed=seed + 20)
        draw_cat(c, 930, 1058, s=0.72, which="fantuan", pose="sleep", facing=-1,
                 night=True, seed=seed + 21)
        # 质问气泡（不写字，只用墨线与感叹号）
        c.oval(360, 675, 62, 44, fill=(246, 248, 252), outline=INK, w=2.2, seed=seed + 22)
        c.poly([(395, 710), (430, 748), (405, 705)], fill=(246, 248, 252), outline=INK, w=1.8, seed=seed + 23)
        c.line([(360, 652), (360, 684)], w=3.4, col=RED, seed=seed + 24)
        c.oval(360, 697, 3, 3, fill=RED, outline=None, seed=seed + 25)

    elif name == "antenna":
        workstation(c, kind="night", glow=True, router_bent=True,
                    screen_lines=["信号中断", "喵？"],
                    owner_pose=None, seed=seed)
        router(c, x=930, y=1070, bent=True, seed=seed + 20)
        draw_cat(c, 810, 1090, s=0.92, which="fantuan", pose="press", facing=1,
                 night=True, seed=seed + 21)
        motion(c, 950, 985, angles=[-60, -25, 15], col=RED, seed=seed + 22)
        draw_owner(c, 225, 1380, pose="stare", mood="surprise", seed=seed + 23)

    elif name == "ctrl_666":
        workstation(c, kind="night", glow=True, keyboard_hl="ctrl",
                    screen_lines=["while true:", "  生成「喵」"],
                    show_666=True, owner_pose=None, seed=seed)
        draw_cat(c, 640, 1122, s=1.12, which="mili", pose="keyboard_sit", facing=-1,
                 night=True, seed=seed + 20)
        motion(c, 470, 1140, angles=[110, 140, 170], col=RED, seed=seed + 21)
        draw_owner(c, 225, 1380, pose="stare", mood="surprise", seed=seed + 22)

    elif name == "rescue_loop":
        workstation(c, kind="night", glow=True, screen_lines=["while: 喵 → 喵", "自动生成「喵」"],
                    owner_pose="typing", owner_mood="tired", seed=seed)
        c.oval(690, 950, 78, 54, fill=None, outline=RED, w=2.6, seed=seed + 20)
        c.text(658, 962, "喵", 36, col=RED)
        c.line([(760, 910), (795, 880), (770, 875)], w=2.4, col=RED, seed=seed + 21)
        draw_cat(c, 940, 1095, s=0.68, which="mili", pose="keyboard_sit", facing=-1,
                 night=True, seed=seed + 22)

    elif name == "dinner":
        scene_base(c, "dinner")
        c.poly([(110, 1080), (970, 1080), (1010, 1180), (70, 1180)],
               fill=WOOD, outline=INK, w=2.8, hatch=(WOOD_SH, 22, -32), seed=seed + 1)
        c.rrect(90, 1180, 990, 1214, 3, fill=WOOD_SH, outline=INK, w=2.4, seed=seed + 2)
        for lx in (150, 890):
            c.poly([(lx, 1214), (lx + 26, 1214), (lx + 24, 1400), (lx + 2, 1400)],
                   fill=WOOD, outline=INK, w=2.4, seed=seed + lx)
        can(c, 480, 1100, s=1.05, flavor="chicken", seed=seed + 3)
        can(c, 620, 1100, s=1.05, flavor="fish", seed=seed + 4)
        noodle_bowl(c, 330, 1120, s=0.82, seed=seed + 5)
        draw_cat(c, 520, 1080, s=0.74, which="mili", pose="eat", facing=1, seed=seed + 6)
        draw_cat(c, 700, 1080, s=0.72, which="fantuan", pose="eat", facing=-1, seed=seed + 7)
        draw_owner(c, 185, 1380, s=0.88, pose="smile", mood="warm", seed=seed + 8)

    elif name == "midnight_wake":
        workstation(c, kind="night", closed=True, owner_pose=None, seed=seed)
        # 合上的电脑 + 仍亮着的指示灯
        c.oval(770, 1064, 5, 5, fill=SCREEN_GLOW, outline=None, seed=seed + 20)
        for i in range(4):
            c.line([(460 + i * 30, 1020 - (i % 2) * 18),
                    (475 + i * 30, 992 - (i % 2) * 18)],
                   w=2.0, col=SCREEN_GLOW, seed=seed + 21 + i)
        draw_owner(c, 225, 1380, pose="wake", mood="surprise", seed=seed + 25)

    elif name == "tap_dance":
        workstation(c, kind="night", glow=True, keyboard_hl=None,
                    screen_lines=["输入中...", "喵 喵 喵 喵"], owner_pose=None, seed=seed)
        draw_cat(c, 555, 1125, s=0.92, which="mili", pose="tap", facing=1,
                 night=True, seed=seed + 20)
        draw_cat(c, 765, 1125, s=0.88, which="fantuan", pose="tap", facing=-1,
                 night=True, seed=seed + 21)
        for i, mx in enumerate((490, 580, 690, 790, 860)):
            c.line([(mx, 1050 - (i % 2) * 22), (mx + 8, 1018 - (i % 2) * 22)],
                   w=2.0, col=SCREEN_GLOW, seed=seed + 30 + i)
        draw_owner(c, 225, 1380, pose="wake", mood="surprise", seed=seed + 40)

    elif name == "glow_screen":
        workstation(c, kind="night", glow=True,
                    screen_lines=["喵呜——", "别熬夜了。"], owner_pose=None, seed=seed)
        draw_cat(c, 525, 1120, s=0.94, which="mili", pose="look_up", facing=1,
                 night=True, seed=seed + 20)
        draw_cat(c, 845, 1120, s=0.90, which="fantuan", pose="look_up", facing=-1,
                 night=True, seed=seed + 21)
        for i in range(6):
            c.line([(440, 720 + i * 55), (940, 700 + i * 55)],
                   w=1.0, col=(190, 214, 240), seed=seed + 30 + i)
        draw_owner(c, 225, 1380, pose="wake", mood="warm", seed=seed + 40)

    elif name == "translations":
        workstation(c, kind="night", glow=True,
                    screen_lines=["喵！ 罐头要鸡肉味的", "喵喵喵——", "摸肚皮 少 37%"],
                    owner_pose=None, seed=seed)
        draw_cat(c, 540, 1125, s=0.85, which="mili", pose="keyboard_sit", facing=1,
                 night=True, seed=seed + 20)
        draw_cat(c, 820, 1125, s=0.82, which="fantuan", pose="tap", facing=-1,
                 night=True, seed=seed + 21)
        can(c, 970, 1100, s=0.58, flavor="chicken", seed=seed + 22)
        draw_owner(c, 225, 1380, pose="rub_eyes", mood="surprise", seed=seed + 23)

    elif name == "auto_learn":
        workstation(c, kind="night", glow=True,
                    screen_lines=["自动学习模式", "叫声 + 动作 已记录", "████████"],
                    owner_pose="rub_eyes", owner_mood="surprise", seed=seed)
        draw_cat(c, 930, 1095, s=0.68, which="mili", pose="look_up", facing=-1,
                 night=True, seed=seed + 20)
        for i, (ax, ay) in enumerate([(500, 670), (550, 645), (600, 680), (650, 635)]):
            c.line([(ax, ay - 12), (ax, ay + 12)], w=2.2, col=SCREEN_GLOW, seed=seed + 25 + i)

    elif name == "last_line":
        workstation(c, kind="night", glow=True,
                    screen_lines=["我们不是想捣乱。", "想让你也对着我们笑。"],
                    owner_pose=None, seed=seed)
        draw_cat(c, 545, 1125, s=0.90, which="mili", pose="look_up", facing=1,
                 night=True, seed=seed + 20)
        draw_cat(c, 835, 1125, s=0.86, which="fantuan", pose="look_up", facing=-1,
                 night=True, seed=seed + 21)
        draw_owner(c, 225, 1380, pose="stare", mood="warm", seed=seed + 22)

    elif name == "f5_mouse":
        workstation(c, kind="night", glow=True, keyboard_hl="f5", mouse=True,
                    screen_lines=["F5 刷新", "刷新完成"],
                    owner_pose="smile", owner_mood="warm", seed=seed)
        draw_cat(c, 620, 1125, s=0.86, which="mili", pose="press", facing=1,
                 night=True, seed=seed + 20)
        draw_cat(c, 900, 1125, s=0.80, which="fantuan", pose="press", facing=-1,
                 night=True, seed=seed + 21)
        c.line([(840, 1110), (780, 1135)], w=2.0, col=SCREEN_GLOW, seed=seed + 22)
        c.line([(760, 1125), (720, 1125)], w=1.4, col=RED, seed=seed + 23)
        c.line([(720, 1125), (710, 1118)], w=1.4, col=RED, seed=seed + 24)
        c.line([(720, 1125), (710, 1132)], w=1.4, col=RED, seed=seed + 25)

    elif name == "new_feature":
        workstation(c, screen_lines=["今日份陪伴已到账", "请查收。"],
                    owner_pose=None, seed=seed)
        c.rrect(470, 830, 910, 930, 6, fill=(246, 248, 252), outline=RED, w=2.2, seed=seed + 20)
        c.text(492, 895, "今日份陪伴已到账", 30, col=RED)
        draw_cat(c, 925, 1095, s=0.68, which="mili", pose="sit", facing=-1, seed=seed + 21)
        draw_owner(c, 225, 1380, pose="smile", mood="warm", seed=seed + 22)

    elif name == "ide_calm":
        workstation(c, screen_lines=["IDE", "cat_translator.py", "def meow():"],
                    owner_pose="typing", owner_mood="warm", mouse=True, seed=seed)
        # 米粒趴在「我」腿上打呼噜
        draw_cat(c, 285, 1235, s=0.72, which="mili", pose="sleep", facing=1, seed=seed + 20)
        draw_cat(c, 870, 1090, s=0.62, which="fantuan", pose="press", facing=-1, seed=seed + 21)
        bug_icon(c, 830, 905, s=0.75, seed=seed + 22)
        motion(c, 880, 890, angles=[120, 160, 200], col=RED, seed=seed + 23)

    elif name == "comment":
        workstation(c, screen_lines=["// 本程序由米粒和饭团联合测试", "bug率0%  治愈率100%"],
                    owner_pose="typing", owner_mood="warm", seed=seed)
        c.rrect(460, 895, 920, 985, 6, fill=(246, 248, 252), outline=RED, w=2.0, seed=seed + 20)
        c.text(478, 955, "治愈率100%。", 30, col=RED)
        draw_cat(c, 930, 1095, s=0.65, which="mili", pose="sit", facing=-1, seed=seed + 21)
        draw_cat(c, 420, 1400, s=0.62, which="fantuan", pose="sit", facing=1, seed=seed + 22)

    elif name == "colleague":
        scene_base(c, "office")
        desk(c, x0=340, x1=720, top=1060, front=1160, seed=seed + 1)
        laptop(c, x=530, base_y=1060, w=300, h=250, lines=["猫语翻译器"], seed=seed + 2)
        draw_owner(c, 225, 1380, pose="three", mood="neutral", seed=seed + 3)
        draw_colleague(c, 845, 1380, s=0.92, seed=seed + 4)
        c.oval(350, 690, 54, 38, fill=(246, 248, 252), outline=INK, w=2.0, seed=seed + 5)
        c.text(332, 703, "？", 32, col=INK)

    elif name == "accuracy":
        scene_base(c, "office")
        desk(c, x0=340, x1=720, top=1060, front=1160, seed=seed + 1)
        laptop(c, x=530, base_y=1060, w=300, h=250, lines=["鸡肉味 → 99%"], seed=seed + 2)
        draw_owner(c, 225, 1380, pose="chin", mood="warm", seed=seed + 3)
        draw_colleague(c, 845, 1380, s=0.92, seed=seed + 4)
        can(c, 760, 1100, s=0.72, flavor="chicken", seed=seed + 5)
        # 角落里两只猫偷笑（呼应标题与开头）
        draw_cat(c, 665, 1072, s=0.48, which="mili", pose="look_up", facing=-1, seed=seed + 6)
        draw_cat(c, 965, 1380, s=0.58, which="fantuan", pose="look_up", facing=-1, seed=seed + 7)
    else:
        raise ValueError("unknown scene: " + name)


def render_one(page):
    c = Canvas(seed=page["n"] * 13 + 7)
    paper_edge(c)
    draw_story_text(c, page)
    scene(c, page["scene"], seed=page["n"] * 31 + 3)
    out = PAGES_DIR / ("%02d.jpg" % page["n"])
    q = 90
    while q >= 68:
        c.img.resize((W, H), Image.Resampling.LANCZOS).save(out, "JPEG", quality=q, optimize=True)
        if out.stat().st_size <= 500 * 1024:
            break
        q -= 4
    return out, out.stat().st_size, q


def make_overview(paths):
    cols, rows = 4, 6
    tw, th = 270, 360
    sheet = Image.new("RGB", (cols * tw, rows * th), (232, 236, 242))
    for i, p in enumerate(paths):
        im = Image.open(p).resize((tw - 8, th - 8), Image.Resampling.LANCZOS)
        sheet.paste(im, ((i % cols) * tw + 4, (i // cols) * th + 4))
    sheet.save(ROOT / "overview.jpg", "JPEG", quality=86, optimize=True)


def package():
    zip_path = ROOT / "story.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(PAGES_DIR.glob("*.jpg")):
            z.write(p, arcname="pages/" + p.name)
        z.write(ROOT / "story.json", arcname="story.json")
    # MP4：ffmpeg concat
    lst = ROOT / "concat.txt"
    lst.write_text("".join("file '%s'\nduration 2.4\n" % str(PAGES_DIR / ("%02d.jpg" % i))
                           for i in range(1, len(STORY["pages"]) + 1)) +
                   "file '%s'\n" % str(PAGES_DIR / ("%02d.jpg" % len(STORY["pages"]))),
                   encoding="utf-8")
    mp4 = ROOT / "short-film.mp4"
    subprocess.run(["/opt/homebrew/bin/ffmpeg", "-y", "-f", "concat", "-safe", "0",
                    "-i", str(lst), "-fps_mode", "vfr", "-pix_fmt", "yuv420p",
                    "-crf", "22", "-movflags", "+faststart", str(mp4)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return zip_path, mp4


def main():
    if not PAGES_DIR.exists():
        PAGES_DIR.mkdir()
    paths = []
    for page in STORY["pages"]:
        out, size, q = render_one(page)
        paths.append(out)
        print("%02d %-18s %6.1f KB  q=%d" % (page["n"], page["scene"], size / 1024.0, q), flush=True)
    make_overview(paths)
    zp, mp4 = package()
    print("ZIP:", zp, zp.stat().st_size // 1024, "KB")
    print("MP4:", mp4, mp4.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
