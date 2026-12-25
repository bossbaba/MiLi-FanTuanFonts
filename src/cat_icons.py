"""Original cat-themed icons for Cat Mono (12 glyphs mapped to U+E000..U+E00B).

All icons are synthesized geometrically with the same rounded brush language,
advance width = 1000 (full-width, 1:1 with a CJK character).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / '.deps'))

from shapely import BufferCapStyle, BufferJoinStyle, union_all, difference
from shapely.geometry import Point, Polygon, LineString
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from brush_engine import smooth_polyline

ADV = 1000

ICON_NAMES = {
    0xE000: 'cat.face',
    0xE001: 'cat.happy',
    0xE002: 'cat.sleepy',
    0xE003: 'cat.love',
    0xE004: 'cat.paw',
    0xE005: 'cat.sit',
    0xE006: 'cat.curl',
    0xE007: 'cat.fish',
    0xE008: 'cat.yarn',
    0xE009: 'cat.bell',
    0xE00A: 'cat.star',
    0xE00B: 'cat.tea',
    0xE00C: 'cat.wink',
    0xE00D: 'cat.mad',
    0xE00E: 'cat.shy',
    0xE00F: 'cat.cry',
    0xE010: 'cat.fishbone',
    0xE011: 'cat.milkbox',
    0xE012: 'cat.cloud',
    0xE013: 'cat.moon',
    0xE014: 'cat.flower',
    0xE015: 'cat.bow',
    0xE016: 'cat.pudding',
    0xE017: 'cat.hearteyes',
    0xE018: 'cat.wand',
    0xE019: 'cat.ghost',
    0xE01A: 'cat.sun',
    0xE01B: 'cat.knead',
    0xE01C: 'cat.stretch',
    0xE01D: 'cat.hugfish',
    0xE01E: 'cat.rainbow',
    0xE01F: 'cat.dango',
    0xE020: 'cat.mili',
    0xE021: 'cat.fantuan',
}

# Discretionary ligatures (dlig) — OFF by default, enabled only when user asks
LIGATURES = [
    ('=^.^=', 0xE000),
    ('[cat]', 0xE000),
    ('^w^', 0xE001),
    ('[meow]', 0xE001),
    ('u_u', 0xE002),
    ('[sleep]', 0xE002),
    ('*<3*', 0xE003),
    ('[love]', 0xE003),
    ('[paw]', 0xE004),
    ('[neko]', 0xE005),
    ('[loaf]', 0xE006),
    ('[fish]', 0xE007),
    ('[yarn]', 0xE008),
    ('[bell]', 0xE009),
    ('[star]', 0xE00A),
    ('[tea]', 0xE00B),
    ('[milk]', 0xE00B),
    ('[wink]', 0xE00C),
    ('[angry]', 0xE00D),
    ('[shy]', 0xE00E),
    ('[cry]', 0xE00F),
    ('[fishbone]', 0xE010),
    ('[milkbox]', 0xE011),
    ('[cloud]', 0xE012),
    ('[moon]', 0xE013),
    ('[flower]', 0xE014),
    ('[bow]', 0xE015),
    ('[pudding]', 0xE016),
    ('[wow]', 0xE017),
    ('[wand]', 0xE018),
    ('[ghost]', 0xE019),
    ('[catsun]', 0xE01A),
    ('[knead]', 0xE01B),
    ('[stretch]', 0xE01C),
    ('[hugfish]', 0xE01D),
    ('[rainbow]', 0xE01E),
    ('[dango]', 0xE01F),
    ('[fantuan]', 0xE021),
    ('[mili]', 0xE020),
    ('[饭团]', 0xE021),
    ('[米粒]', 0xE020),
    ('米粒', 0xE020),
    ('饭团', 0xE021),
]

# Human-friendly gallery metadata: (cp, label, trigger example)
ICON_META = [
    (0xE000, '经典猫猫头', '=^.^='),
    (0xE001, '开心猫', '^w^'),
    (0xE002, '困困猫', 'u_u'),
    (0xE003, '猫耳爱心', '[love]'),
    (0xE004, '猫爪肉球', '[paw]'),
    (0xE005, '端坐小猫', '[neko]'),
    (0xE006, '蜷缩猫饼', '[loaf]'),
    (0xE007, '小鱼干', '[fish]'),
    (0xE008, '毛线球', '[yarn]'),
    (0xE009, '猫铃铛', '[bell]'),
    (0xE00A, '猫星饼干', '[star]'),
    (0xE00B, '猫耳奶茶', '[tea]'),
    (0xE00C, '眨眼猫', '[wink]'),
    (0xE00D, '气呼呼猫', '[angry]'),
    (0xE00E, '害羞猫', '[shy]'),
    (0xE00F, '哭哭猫', '[cry]'),
    (0xE010, '小鱼骨', '[fishbone]'),
    (0xE011, '猫咪牛奶盒', '[milkbox]'),
    (0xE012, '云朵困猫', '[cloud]'),
    (0xE013, '弯月伴星', '[moon]'),
    (0xE014, '五瓣小花', '[flower]'),
    (0xE015, '软蝴蝶结', '[bow]'),
    (0xE016, '猫耳布丁', '[pudding]'),
    (0xE017, '爱心眼猫', '[wow]'),
    (0xE018, '猫星魔法棒', '[wand]'),
    (0xE019, '猫耳小幽灵', '[ghost]'),
    (0xE01A, '猫耳小太阳', '[catsun]'),
    (0xE01B, '双爪踩奶', '[knead]'),
    (0xE01C, '伸懒腰猫', '[stretch]'),
    (0xE01D, '猫咪抱小鱼', '[hugfish]'),
    (0xE01E, '彩虹云朵', '[rainbow]'),
    (0xE01F, '三色猫团子', '[dango]'),
    (0xE020, '米粒 · 金渐层猫', '米粒 / [mili]'),
    (0xE021, '饭团 · 饭团小猫', '饭团 / [fantuan]'),
]


def bez(p0, p1, p2, p3, n=26):
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def join(*paths):
    out = []
    for p in paths:
        for pt in p:
            if not out or math.hypot(pt[0] - out[-1][0], pt[1] - out[-1][1]) > 0.5:
                out.append(pt)
    return out


def stroke_geom(pts, r, smooth=True, cut=30.0):
    pts = [(float(x), float(y)) for x, y in pts]
    if len(pts) < 2:
        return Point(pts[0]).buffer(r, quad_segs=12)
    closed = math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 3.0
    if smooth:
        pts = smooth_polyline(pts, simplify_tol=3.0, corner_cut=cut, closed=closed)
    return LineString(pts).buffer(r, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)


def disc(cx, cy, r):
    return Point(cx, cy).buffer(r, quad_segs=12)


def ell(cx, cy, rx, ry, angle_deg=0.0, n=64):
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return Polygon(pts)


def ring(cx, cy, r, width_r):
    return stroke_geom([(cx + r * math.cos(2 * math.pi * i / 64), cy + r * math.sin(2 * math.pi * i / 64)) for i in range(64)] + [(cx + r, cy)], width_r, smooth=False)


def soft_poly(pts, expand=14.0):
    p = Polygon(pts).buffer(0)
    # Round corners via morphological opening/closing with positive buffer (convex corners rounded)
    return p.buffer(expand, join_style=BufferJoinStyle.round, quad_segs=10)


def ear_tri(cx, base_y, w=175, h=195, tip_shift=0.0):
    return soft_poly([
        (cx - w / 2, base_y),
        (cx - w * 0.28 + tip_shift, base_y + h),
        (cx + w / 2, base_y),
    ], expand=16.0)


def cat_head_parts(ear_base_y=535.0, head_cy=405.0, head_r=238.0):
    head = ring(500, head_cy, head_r, 25.5)
    el = ear_tri(340, ear_base_y, 195, 200, tip_shift=-22)
    er = ear_tri(660, ear_base_y, 195, 200, tip_shift=22)
    return union_all([head, el, er], grid_size=0.2)


def u_mouth(y_top=345.0, w=160.0, r=20.0):
    hw = w / 2
    pts = join(
        bez((500 - hw, y_top), (500 - hw + 8, y_top - 58), (500 - 12, y_top - 58), (500, y_top - 4), 14),
        bez((500, y_top - 4), (500 + 12, y_top - 58), (500 + hw - 8, y_top - 58), (500 + hw, y_top), 14)[1:],
    )
    return stroke_geom(pts, r)


def build_icons() -> dict[int, object]:
    icons = {}

    # E000 Classic cat face
    parts = [cat_head_parts(),
             disc(408, 428, 29), disc(592, 428, 29),
             disc(500, 368, 17), stroke_geom([(500, 368), (500, 338)], 14, smooth=False),
             u_mouth(340, 165, 19)]
    for y0, dy in [(418, 22), (360, -4), (305, -32)]:
        parts.append(stroke_geom([(196, y0), (76, y0 + dy)], 18.0))
        parts.append(stroke_geom([(804, y0), (924, y0 + dy)], 18.0))
    icons[0xE000] = union_all(parts, grid_size=0.2)

    # E001 Happy cat ^w^
    parts = [cat_head_parts(535, 405, 238)]
    for cx in (405, 595):
        arc = bez((cx - 62, 412), (cx - 34, 482), (cx + 34, 482), (cx + 62, 412), 20)
        parts.append(stroke_geom(arc, 22.0))
    parts.append(u_mouth(342, 180, 21))
    # blush cheeks (two short slanted beans each side)
    for sgn in (-1, 1):
        bx = 500 + sgn * 205
        parts.append(stroke_geom([(bx - 20, 356), (bx - 8, 370)], 13.0, smooth=False))
        parts.append(stroke_geom([(bx + 14, 348), (bx + 26, 362)], 13.0, smooth=False))
    parts.extend([stroke_geom([(200, 400), (88, 428)], 17.0), stroke_geom([(800, 400), (912, 428)], 17.0)])
    icons[0xE001] = union_all(parts, grid_size=0.2)

    # E002 Sleepy cat with bubble
    parts = [cat_head_parts(525, 400, 232)]
    for cx in (405, 595):
        arc = bez((cx - 58, 434), (cx - 28, 386), (cx + 28, 386), (cx + 58, 434), 18)
        parts.append(stroke_geom(arc, 21.0))
    parts.append(ring(500, 330, 24, 13))
    parts.append(ring(712, 690, 62, 19))
    parts.append(ring(785, 786, 24, 13))
    parts.extend([stroke_geom([(205, 395), (90, 370)], 17.0), stroke_geom([(795, 395), (880, 378)], 17.0)])
    icons[0xE002] = union_all(parts, grid_size=0.2)

    # E003 Cat-ear heart with tiny paw pad inside
    heart_pts = []
    for i in range(120):
        t = 2 * math.pi * i / 120
        x = 16 * (math.sin(t) ** 3)
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        heart_pts.append((500 + x * 18.0, 430 + y * 18.5))
    heart_ring = LineString(heart_pts + [heart_pts[0]]).buffer(24, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    ear_l = soft_poly([(260, 590), (250, 805), (430, 675)], 18)
    ear_r = soft_poly([(740, 590), (750, 805), (570, 675)], 18)
    mini_pad = [ell(500, 375, 62, 48), disc(424, 468, 23), disc(475, 502, 24), disc(525, 502, 24), disc(576, 468, 23)]
    icons[0xE003] = union_all([heart_ring, ear_l, ear_r] + mini_pad, grid_size=0.2)

    # E004 Cat paw beans (solid chubby pads)
    parts = [ell(500, 285, 158, 118)]
    toes = [(245, 492, -26), (405, 610, -9), (595, 610, 9), (755, 492, 26)]
    for tx, ty, ang in toes:
        parts.append(ell(tx, ty, 48, 62, ang))
    icons[0xE004] = union_all(parts, grid_size=0.2)

    # E005 Sitting cat silhouette with upturned tail
    body = ell(500, 255, 172, 200)
    head = ell(495, 535, 172, 148)
    ear_l = soft_poly([(338, 595), (325, 782), (475, 655)], 18)
    ear_r = soft_poly([(652, 595), (665, 782), (515, 655)], 18)
    tail = stroke_geom(bez((625, 145), (875, 110), (905, 390), (795, 495), 32), 38.0)
    sil = union_all([body, head, ear_l, ear_r, tail], grid_size=0.2)
    # two tiny cutout eyes
    eyes = unary_union([disc(438, 545, 17), disc(552, 545, 17)])
    icons[0xE005] = difference(sil, eyes, grid_size=0.2)

    # E006 Curled cat loaf ("猫饼")
    body_ring = ell(495, 375, 272, 236).boundary.buffer(27, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    ear = soft_poly([(250, 545), (250, 755), (425, 610)], 18)
    inner_tail = stroke_geom(bez((742, 255), (680, 135), (380, 145), (355, 285), 30), 26.0)
    eye = stroke_geom(bez((298, 448), (330, 418), (368, 418), (398, 448), 16), 19.0)
    nose = disc(318, 392, 15)
    icons[0xE006] = union_all([body_ring, ear, inner_tail, eye, nose], grid_size=0.2)

    # E007 Little fish snack
    body = ell(445, 410, 215, 132).boundary.buffer(26, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    tail = LineString([(625, 410), (815, 560), (815, 260), (625, 410)]).buffer(24, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    eye = disc(320, 442, 22)
    gill1 = stroke_geom(bez((445, 520), (415, 455), (415, 365), (445, 300), 20), 17.0)
    gill2 = stroke_geom(bez((530, 510), (505, 450), (505, 370), (530, 310), 20), 17.0)
    icons[0xE007] = union_all([body, tail, eye, gill1, gill2], grid_size=0.2)

    # E008 Yarn ball with loose thread
    cx, cy, R = 465, 405, 245
    ball_ring = ring(cx, cy, R, 25.0)
    inner_mask = disc(cx, cy, R - 20)
    s1 = stroke_geom(bez((cx - 280, cy + 95), (cx - 90, cy + 185), (cx + 90, cy - 20), (cx + 280, cy + 95), 30), 20.0)
    s2 = stroke_geom(bez((cx - 260, cy - 105), (cx - 60, cy + 30), (cx + 90, cy - 170), (cx + 245, cy - 60), 30), 20.0)
    s3 = stroke_geom(bez((cx - 95, cy + 280), (cx + 40, cy + 70), (cx - 40, cy - 80), (cx + 75, cy - 280), 30), 20.0)
    strands = union_all([s1, s2, s3]).intersection(inner_mask)
    tail = stroke_geom(join(bez((cx + 185, cy - 170), (cx + 330, cy - 310), (cx + 420, cy + 40), (cx + 505, cy - 115), 26),
                            bez((cx + 505, cy - 115), (cx + 545, cy - 205), (cx + 455, cy - 225), (cx + 445, cy - 160), 16)[1:]), 21.0)
    icons[0xE008] = union_all([ball_ring, strands, tail], grid_size=0.2)

    # E009 Cat collar bell
    bell_ring = ell(500, 335, 222, 210).boundary.buffer(27, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    strap = stroke_geom([(265, 575), (735, 575)], 34.0)
    slit = stroke_geom([(355, 275), (645, 275)], 21.0)
    clapper = disc(500, 195, 34)
    shine = stroke_geom(bez((365, 425), (380, 465), (405, 485), (435, 495), 12), 16.0)
    icons[0xE009] = union_all([bell_ring, strap, slit, clapper, shine], grid_size=0.2)

    # E00A Star kitty cookie (rounded star + tiny cat face inside)
    star_pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = 265 if i % 2 == 0 else 130
        star_pts.append((500 + rad * math.cos(ang), 415 + rad * math.sin(ang)))
    outer_stroke = LineString(star_pts + [star_pts[0]]).buffer(23, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    parts = [outer_stroke, disc(445, 405, 22), disc(555, 405, 22), u_mouth(345, 108, 16)]
    icons[0xE00A] = union_all(parts, grid_size=0.2)

    # E00B Cat-ear bubble tea cup
    cup = LineString([(305, 565), (695, 565), (660, 105), (340, 105), (305, 565)]).buffer(25, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    lid_bar = stroke_geom([(255, 590), (745, 590)], 27.0)
    dome = stroke_geom(bez((305, 590), (325, 745), (675, 745), (695, 590), 28), 25.0)
    ear_l = soft_poly([(355, 700), (365, 845), (475, 730)], 16)
    ear_r = soft_poly([(525, 730), (635, 845), (645, 700)], 16)
    pearls = [disc(408, 185, 27), disc(500, 172, 27), disc(592, 185, 27), disc(452, 255, 24), disc(548, 255, 24)]
    eyes = [disc(432, 408, 20), disc(568, 408, 20)]
    smile = stroke_geom(bez((472, 358), (485, 334), (515, 334), (528, 358), 12), 15.0)
    icons[0xE00B] = union_all([cup, lid_bar, dome, ear_l, ear_r, smile] + pearls + eyes, grid_size=0.2)

    # ---------- 12 NEW v0.4 icons (U+E00C..U+E017) ----------

    # E00C Wink cat: left round pupil, right happy wink arc, omega smile
    parts = [cat_head_parts(535, 405, 238)]
    parts.append(disc(408, 424, 30))
    wink_arc = bez((542, 416), (572, 466), (622, 466), (652, 416), 20)
    parts.append(stroke_geom(wink_arc, 23.0))
    parts.append(u_mouth(340, 168, 20))
    parts.extend([stroke_geom([(196, 400), (88, 426)], 17.0), stroke_geom([(804, 400), (912, 426)], 17.0)])
    icons[0xE00C] = union_all(parts, grid_size=0.2)

    # E00D Grumpy / pouty cat: angled brows, squeezed > < eyes, tiny puff
    parts = [cat_head_parts(535, 405, 238)]
    for cx, sgn in [(405, 1), (595, -1)]:
        parts.append(stroke_geom([(cx - sgn * 58, 502), (cx + sgn * 52, 466)], 21.0))
        # > on left, < on right (inward squeeze)
        parts.append(stroke_geom([(cx - sgn * 45, 432), (cx + sgn * 25, 402), (cx - sgn * 45, 372)], 19.0, cut=12.0))
    parts.append(stroke_geom(bez((455, 305), (480, 328), (520, 328), (545, 305), 14), 18.0))
    parts.append(stroke_geom([(196, 390), (96, 365)], 17.0))
    parts.append(stroke_geom([(804, 390), (904, 365)], 17.0))
    icons[0xE00D] = union_all(parts, grid_size=0.2)

    # E00E Shy cat: round dot eyes, wavy shy mouth, three blush strokes per cheek
    parts = [cat_head_parts(535, 405, 238)]
    parts += [disc(412, 425, 26), disc(588, 425, 26)]
    shy_m = join(
        bez((446, 330), (472, 356), (492, 356), (505, 332), 12),
        bez((505, 332), (518, 310), (540, 310), (558, 332), 12)[1:],
    )
    parts.append(stroke_geom(shy_m, 17.0))
    for sgn in (-1, 1):
        bx = 500 + sgn * 185
        for k in range(3):
            x = bx + (k - 1) * 30
            parts.append(stroke_geom([(x + 8, 372), (x - 10, 334)], 13.5, smooth=False))
    icons[0xE00E] = union_all(parts, grid_size=0.2)

    # E00F Crybaby cat: closed curved eyes, big glossy teardrops, wavy mouth
    parts = [cat_head_parts(525, 415, 232)]
    for cx in (405, 595):
        arc = bez((cx - 58, 446), (cx - 26, 492), (cx + 26, 492), (cx + 58, 446), 18)
        parts.append(stroke_geom(arc, 21.0))
    for tx in (382, 618):
        drop = Polygon([(tx, 398), (tx - 34, 312), (tx - 27, 276), (tx, 266), (tx + 27, 276), (tx + 34, 312)])
        parts.append(drop.buffer(17, join_style=BufferJoinStyle.round, quad_segs=10))
    cry_m = join(bez((442, 318), (475, 350), (495, 350), (510, 325), 12),
                 bez((510, 325), (525, 302), (548, 304), (562, 326), 12)[1:])
    parts.append(stroke_geom(cry_m, 17.0))
    icons[0xE00F] = union_all(parts, grid_size=0.2)

    # E010 Fishbone
    parts = [stroke_geom([(175, 395), (735, 395)], 23.0)]
    for rx, h in [(295, 92), (405, 115), (515, 115), (625, 90)]:
        parts.append(stroke_geom([(rx, 395 + h), (rx - 22, 395), (rx, 395 - h)], 19.0, cut=10.0))
    head = LineString([(155, 395), (315, 528), (305, 262), (155, 395)]).buffer(22, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    parts.append(head)
    tail = LineString([(730, 395), (875, 528), (875, 262), (730, 395)]).buffer(21, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    parts.append(tail)
    icons[0xE010] = difference(union_all(parts, grid_size=0.2), disc(225, 405, 22), grid_size=0.2)

    # E011 Cat milk carton with straw
    body = LineString([(285, 505), (715, 505), (715, 105), (285, 105), (285, 505)]).buffer(25, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    roof_l = stroke_geom([(285, 505), (385, 675)], 25.0)
    roof_r = stroke_geom([(715, 505), (615, 675)], 25.0)
    roof_top = stroke_geom([(385, 675), (615, 675)], 25.0)
    ridge = stroke_geom([(385, 505), (615, 505)], 20.0)
    ear_l = soft_poly([(295, 640), (290, 805), (420, 675)], 16)
    ear_r = soft_poly([(705, 640), (710, 805), (580, 675)], 16)
    straw = stroke_geom([(565, 660), (630, 815), (705, 815)], 22.0, cut=18.0)
    face = [disc(418, 335, 23), disc(582, 335, 23), u_mouth(272, 115, 16)]
    icons[0xE011] = union_all([body, roof_l, roof_r, roof_top, ridge, ear_l, ear_r, straw] + face, grid_size=0.2)

    # E012 Cloud kitty (wide fluffy cloud outline + short wide-set cat ears + sleepy face)
    cloud = union_all([
        disc(300, 325, 132), disc(500, 405, 172), disc(700, 325, 132),
        LineString([(300, 225), (700, 225)]).buffer(90, cap_style=BufferCapStyle.round),
    ], grid_size=0.2)
    ear_l = soft_poly([(252, 548), (245, 705), (392, 572)], 18)
    ear_r = soft_poly([(608, 572), (755, 705), (748, 548)], 18)
    # Merge solid ear triangles then subtract inner offset of cloud fill to keep ring clean
    outer_sil = union_all([cloud, ear_l, ear_r], grid_size=0.2)
    ring_only = outer_sil.boundary.buffer(24, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    eye_l = stroke_geom(bez((395, 382), (420, 350), (450, 350), (472, 382), 14), 18.0)
    eye_r = stroke_geom(bez((528, 382), (550, 350), (580, 350), (605, 382), 14), 18.0)
    icons[0xE012] = union_all([ring_only, eye_l, eye_r, u_mouth(312, 80, 15)], grid_size=0.2)

    # E013 Crescent moon with a tiny star
    outer_c = disc(445, 410, 275)
    inner_c = disc(555, 485, 235)
    crescent = difference(outer_c, inner_c, grid_size=0.2)
    # Round the two cusp tips slightly via morphological closing
    crescent = crescent.buffer(-6, quad_segs=8).buffer(6, quad_segs=8)
    star_pts = []
    for i in range(10):
        ang = math.pi / 2 + i * math.pi / 5
        r = 86 if i % 2 == 0 else 38
        star_pts.append((725 + r * math.cos(ang), 610 + r * math.sin(ang)))
    star = Polygon(star_pts).buffer(16, join_style=BufferJoinStyle.round, quad_segs=10)
    icons[0xE013] = union_all([crescent, star], grid_size=0.2)

    # E014 Five-petal flower with round center
    petals = []
    for i in range(5):
        ang = math.pi / 2 + i * 2 * math.pi / 5
        petals.append(disc(500 + 178 * math.cos(ang), 410 + 178 * math.sin(ang), 118))
    flower_out = union_all(petals, grid_size=0.2)
    flower_ring = flower_out.boundary.buffer(24, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    center = ring(500, 410, 58, 22.0)
    icons[0xE014] = union_all([flower_ring, center], grid_size=0.2)

    # E015 Soft ribbon bow
    loop_l = soft_poly([(478, 415), (205, 615), (185, 205)], 28)
    loop_r = soft_poly([(522, 415), (795, 615), (815, 205)], 28)
    bow_ring = union_all([loop_l, loop_r]).boundary.buffer(24, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    # Better: make solid rounded loops with inner triangular cutouts for classic bow silhouette
    loop_l_solid = soft_poly([(485, 415), (210, 610), (195, 220)], 26)
    loop_r_solid = soft_poly([(515, 415), (790, 610), (805, 220)], 26)
    knot = disc(500, 415, 72)
    ribbon_tails = stroke_geom([(455, 345), (365, 110)], 26.0), stroke_geom([(545, 345), (635, 110)], 26.0)
    bow_union = union_all([loop_l_solid, loop_r_solid, knot] + list(ribbon_tails), grid_size=0.2)
    cut_l = Polygon([(442, 415), (262, 512), (258, 318)]).buffer(-4, join_style=BufferJoinStyle.round)
    cut_r = Polygon([(558, 415), (738, 512), (742, 318)]).buffer(10, join_style=BufferJoinStyle.round)
    icons[0xE015] = difference(bow_union, union_all([cut_l, cut_r]), grid_size=0.2)

    # E016 Cat pudding (caramel cap + rounded body + cat ears + cute face)
    body = soft_poly([(290, 470), (710, 470), (772, 130), (228, 130)], 32)
    body_ring = body.boundary.buffer(24, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    cap = stroke_geom(bez((278, 468), (380, 420), (620, 420), (722, 468), 24), 34.0)
    top_line = stroke_geom([(288, 472), (712, 472)], 24.0)
    ear_l = soft_poly([(325, 505), (325, 668), (458, 515)], 18)
    ear_r = soft_poly([(675, 505), (675, 668), (542, 515)], 18)
    face = [disc(425, 302, 22), disc(575, 302, 22), u_mouth(248, 108, 15)]
    icons[0xE016] = union_all([body_ring, cap, ear_l, ear_r] + face, grid_size=0.2)

    # E017 Heart-eyes cat (lovestruck)
    parts = [cat_head_parts(535, 405, 238)]
    for hx in (408, 592):
        hp = []
        for i in range(90):
            t = 2 * math.pi * i / 90
            x = 16 * (math.sin(t) ** 3)
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            hp.append((hx + x * 3.3, 432 + y * 3.4))
        parts.append(Polygon(hp).buffer(4, join_style=BufferJoinStyle.round))
    parts.append(ring(500, 330, 26, 16))
    icons[0xE017] = union_all(parts, grid_size=0.2)

    # ---------- 8 NEW v0.5 icons (U+E018..U+E01F, total 32) ----------

    # E018 Cat paw star wand (outline star wand + sparkle accents)
    wand = stroke_geom([(195, 140), (585, 530)], 25.0)
    spts = []
    for i in range(10):
        ang = math.pi / 2 + i * math.pi / 5
        rad = 215 if i % 2 == 0 else 104
        spts.append((632 + rad * math.cos(ang), 592 + rad * math.sin(ang)))
    star_ring = LineString(spts + [spts[0]]).buffer(24, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    # tiny paw pad inside the star
    sp_pad = ell(632, 568, 42, 32)
    sp_toes = [disc(592, 628, 15), disc(620, 642, 15), disc(646, 642, 15), disc(672, 628, 15)]
    sparkle1 = stroke_geom([(845, 715), (845, 805)], 17.0), stroke_geom([(800, 760), (890, 760)], 17.0)
    sparkle2 = disc(445, 760, 18), disc(885, 435, 20)
    icons[0xE018] = union_all([wand, star_ring, sp_pad] + sp_toes + list(sparkle1) + list(sparkle2), grid_size=0.2)

    # E019 Cat-ear little ghost (outer silhouette ring + dot eyes + small o mouth)
    g_ears_l = soft_poly([(315, 590), (310, 800), (468, 668)], 16)
    g_ears_r = soft_poly([(685, 590), (690, 800), (532, 668)], 16)
    g_top = disc(500, 480, 220)
    g_body = soft_poly([(280, 480), (720, 480), (720, 185), (280, 185)], 20)
    g_scal = [disc(330, 185, 72), disc(500, 185, 72), disc(670, 185, 72)]
    g_sil = union_all([g_top, g_body, g_ears_l, g_ears_r] + g_scal, grid_size=0.2)
    g_ring = g_sil.boundary.buffer(25, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    icons[0xE019] = union_all([g_ring, disc(422, 472, 25), disc(578, 472, 25), ring(500, 388, 22, 13)], grid_size=0.2)

    # E01A Cat-ear sun (cat face in circle + ears + 8 clean outer rays)
    sun_head = ring(500, 410, 200, 24.0)
    sun_ear_l = soft_poly([(322, 545), (322, 685), (448, 588)], 18)
    sun_ear_r = soft_poly([(678, 545), (678, 685), (552, 588)], 18)
    sun_rays = []
    for deg in range(0, 360, 45):
        a = math.radians(deg)
        sun_rays.append(stroke_geom([(500 + 312 * math.cos(a), 410 + 312 * math.sin(a)),
                                     (500 + 382 * math.cos(a), 410 + 382 * math.sin(a))], 21.0, smooth=False))
    # Happy eyes and smile inside head
    se1 = stroke_geom(bez((412, 420), (430, 452), (456, 452), (474, 420), 12), 17.0)
    se2 = stroke_geom(bez((526, 420), (544, 452), (570, 452), (588, 420), 12), 17.0)
    icons[0xE01A] = union_all([sun_head, sun_ear_l, sun_ear_r, se1, se2, u_mouth(365, 95, 15)] + sun_rays, grid_size=0.2)

    # E01B Two kneading paws (double paw pads)
    def _small_paw(cx, cy, rot=0.0):
        pad = ell(cx, cy - 40, 98, 74, rot)
        toes = []
        for dx, dy, ang in [(-92, 72, -25), (-32, 118, -8), (32, 118, 8), (92, 72, 25)]:
            a = math.radians(rot)
            tx, ty = cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a)
            toes.append(ell(tx, ty, 30, 40, ang + rot))
        return [pad] + toes
    icons[0xE01B] = union_all(_small_paw(338, 365, -14) + _small_paw(662, 405, 14), grid_size=0.2)

    # E01C Stretching cat silhouette (classic front-down cat stretch, rear high, tail straight up)
    st_body = ell(505, 438, 180, 104, -22)
    st_head = ell(708, 300, 102, 90)
    st_el = soft_poly([(635, 358), (625, 495), (745, 385)], 15)
    st_er = soft_poly([(738, 365), (812, 482), (805, 345)], 15)
    st_fleg1 = stroke_geom([(688, 245), (668, 125)], 28.0)
    st_fleg2 = stroke_geom([(742, 238), (732, 125)], 28.0)
    st_rleg = stroke_geom([(365, 395), (345, 125)], 31.0)
    st_tail = stroke_geom(bez((368, 515), (255, 620), (265, 810), (385, 805), 32), 30.0)
    st_sil = union_all([st_body, st_head, st_el, st_er, st_fleg1, st_fleg2, st_rleg, st_tail], grid_size=0.2)
    st_eye = disc(738, 312, 17)
    icons[0xE01C] = difference(st_sil, st_eye, grid_size=0.2)

    # E01D Cat hugging a fish (cat face above, fish held in front, two round paws)
    hf_head = ring(500, 535, 178, 22.0)
    hf_el = soft_poly([(338, 640), (332, 812), (472, 705)], 16)
    hf_er = soft_poly([(662, 640), (668, 812), (528, 705)], 16)
    hf_e1 = stroke_geom(bez((418, 548), (435, 578), (460, 578), (477, 548), 12), 17.0)
    hf_e2 = stroke_geom(bez((523, 548), (540, 578), (565, 578), (582, 548), 12), 17.0)
    hf_mouth = u_mouth(498, 82, 14)
    fish_body = ell(465, 265, 195, 102).boundary.buffer(21, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    fish_tail = LineString([(635, 265), (805, 378), (805, 152), (635, 265)]).buffer(20, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    fish_eye = disc(352, 288, 18)
    hf_paws = [disc(390, 382, 36), disc(590, 382, 36)]
    icons[0xE01D] = union_all([hf_head, hf_el, hf_er, hf_e1, hf_e2, hf_mouth, fish_body, fish_tail, fish_eye] + hf_paws, grid_size=0.2)

    # E01E Rainbow with two cloud puffs (arcs overlap into clouds cleanly)
    rb_parts = []
    for rad in (335.0, 258.0, 181.0):
        arc = [(500 + rad * math.cos(math.pi * (0.04 + 0.92 * i / 48)), 255 + rad * math.sin(math.pi * (0.04 + 0.92 * i / 48))) for i in range(49)]
        rb_parts.append(LineString(arc).buffer(22, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10))
    def _cloud_puff(cx, cy):
        sil = union_all([disc(cx - 45, cy - 12, 62), disc(cx, cy + 24, 78), disc(cx + 45, cy - 12, 62)], grid_size=0.2)
        return sil.boundary.buffer(20, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    rb_parts += [_cloud_puff(185, 215), _cloud_puff(815, 215)]
    icons[0xE01E] = union_all(rb_parts, grid_size=0.2)

    # E01F Three-color dango balls on a skewer (non-overlapping rings, clean skewer segments)
    import math as _m
    # Direction along skewer (top-left to bottom-right), unit length scaled
    ux, uy = 0.645, -0.764
    L = 232.0
    # Ball i sits at base + i * (L*ux, L*uy); skewer segments use the SAME vector below.
    centers = [(500 + (i - 1) * L * ux, 420 + (i - 1) * L * uy) for i in range(3)]
    def _pt(cx, cy, t):
        return (cx + t * L * ux, cy + t * L * uy)
    c0, c1, c2 = centers
    d_parts = [
        stroke_geom([_pt(*c0, -0.52), _pt(*c0, -1.48)], 22.0, smooth=False),
        stroke_geom([_pt(*c0, 0.50), _pt(*c1, -0.50)], 22.0, smooth=False),
        stroke_geom([_pt(*c1, 0.50), _pt(*c2, -0.50)], 22.0, smooth=False),
        stroke_geom([_pt(*c2, 0.50), _pt(*c2, 1.48)], 22.0, smooth=False),
    ]
    for i, (cx, cy) in enumerate(centers):
        d_parts.append(ring(cx, cy, 88, 20.0))
        # two tiny dot eyes on each dango ball
        d_parts.append(disc(cx - 26, cy + 12, 11))
        d_parts.append(disc(cx + 26, cy + 12, 11))
        if i == 1:
            d_parts.append(stroke_geom(bez((cx - 18, cy - 14), (cx - 8, cy - 26), (cx + 8, cy - 26), (cx + 18, cy - 14), 10), 9.5))
    icons[0xE01F] = union_all(d_parts, grid_size=0.2)

    # E020 米粒专属 —— 金渐层圆胖包子脸 + 头顶小粒米呆毛 + 高光圆眼 (for the owner's cat 米粒)
    def _shiny_eye(cx, cy, r=40.0, gr=12.5):
        return difference(disc(cx, cy, r), disc(cx - r * 0.30, cy + r * 0.34, gr), grid_size=0.2)

    m_head = LineString(list(ell(500, 376, 266, 218, n=96).exterior.coords)).buffer(
        26, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=12)
    m_el = soft_poly([(250, 512), (242, 708), (426, 594)], 34)
    m_er = soft_poly([(750, 512), (758, 708), (574, 594)], 34)
    m_tuft = ell(502, 632, 24, 38, angle_deg=18)
    m_parts = [
        m_head, m_el, m_er, m_tuft, _shiny_eye(398, 406, 40, 12.5), _shiny_eye(602, 406, 40, 12.5),
        ell(500, 344, 18, 13), u_mouth(318, 126, 15),
        stroke_geom([(262, 396), (142, 418)], 14.5), stroke_geom([(268, 344), (152, 334)], 14.5),
        stroke_geom([(738, 396), (858, 418)], 14.5), stroke_geom([(732, 344), (848, 334)], 14.5),
        stroke_geom([(306, 326), (316, 346)], 10.5, smooth=False),
        stroke_geom([(332, 320), (342, 340)], 10.5, smooth=False),
        stroke_geom([(668, 346), (678, 326)], 10.5, smooth=False),
        stroke_geom([(658, 340), (668, 320)], 10.5, smooth=False),
    ]
    icons[0xE020] = union_all(m_parts, grid_size=0.2)

    # E021 饭团专属 —— 三角饭团小猫：圆角梯形饭团身 + 双耳 + 海苔腰带 + 高光圆眼 (for the owner's cat 饭团)
    ft_trap = Polygon([(428, 650), (572, 650), (808, 185), (192, 185)])
    ft_r = ft_trap.buffer(54, join_style=BufferJoinStyle.round, quad_segs=18)
    f_body = LineString(list(ft_r.exterior.coords)).buffer(25, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=12)
    f_el = soft_poly([(308, 560), (282, 754), (448, 612)], 26)
    f_er = soft_poly([(692, 560), (718, 754), (552, 612)], 26)
    nori_poly = Polygon([(326, 218), (674, 218), (674, 298), (326, 298)])
    nc = list(nori_poly.exterior.coords)
    f_nori = LineString(nc + [nc[0]]).buffer(14, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=8)
    f_parts = [
        f_body, f_el, f_er, f_nori, _shiny_eye(440, 446, 29, 9.5), _shiny_eye(560, 446, 29, 9.5),
        u_mouth(382, 92, 13),
        stroke_geom([(318, 430), (256, 442)], 11.5), stroke_geom([(322, 392), (264, 386)], 11.5),
        stroke_geom([(682, 430), (744, 442)], 11.5), stroke_geom([(678, 392), (736, 386)], 11.5),
    ]
    icons[0xE021] = union_all(f_parts, grid_size=0.2)

    # Normalize icon horizontal centering & keep all icons inside safe vertical band
    out = {}
    from shapely.affinity import translate, scale as _scale
    for cp, geom in icons.items():
        minx, miny, maxx, maxy = geom.bounds
        if maxy > 858.0 or miny < -212.0:
            s_fit = min((858.0 - 410.0) / max(1.0, maxy - 410.0),
                        (410.0 - (-212.0)) / max(1.0, 410.0 - miny))
            geom = _scale(geom, xfact=s_fit, yfact=s_fit, origin=(500.0, 410.0))
            minx, miny, maxx, maxy = geom.bounds
        dx = (500.0 - (minx + maxx) / 2.0)
        geom = translate(geom, xoff=dx, yoff=0)
        out[cp] = geom
    return out
