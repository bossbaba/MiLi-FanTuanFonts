#!/usr/bin/env python3
"""Prototype three 'spirit / expressiveness' (传神) directions for Cat Mono.

Keeps official dist/CatMono-Regular.ttf untouched (uses .qa/v03_backup as base).
Writes A/B/C prototype TTFs + WOFF2s into .qa/spirit_proto/, plus comparison sheets
and an offline HTML live-compare page.
"""
from __future__ import annotations

import base64
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / '.deps'))

from shapely import BufferCapStyle, BufferJoinStyle, union_all
from shapely.geometry import LineString, Point, Polygon
from shapely.affinity import rotate as shp_rotate, scale as shp_scale, translate as shp_tr
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from PIL import Image, ImageDraw, ImageFont

from brush_engine import smooth_polyline, bean_dot, poly_to_clean_contours
from cat_glyph_features import _slice_y_top, _stroke_buffer

OUT = ROOT / '.qa' / 'spirit_proto'
OUT.mkdir(parents=True, exist_ok=True)
BASE_TTF = ROOT / '.qa' / 'v03_backup' / 'CatMono-Regular.ttf'

R_CJK = 45.5


def P(*pts):
    return [(float(x), float(y)) for x, y in pts]


def cubic(p0, p1, p2, p3, n=18):
    out = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
        out.append((x, y))
    return out


def quad(p0, p1, p2, n=20):
    out = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        out.append((mt*mt*p0[0] + 2*mt*t*p1[0] + t*t*p2[0],
                    mt*mt*p0[1] + 2*mt*t*p1[1] + t*t*p2[1]))
    return out


def join_c(*segs):
    out = []
    for s in segs:
        out.extend(s if not out else s[1:])
    return out


def omega_pts(cx, cy_base, hw, hh, tilt=0.0):
    """Kitty omega mouth centerline: high outer corners, two soft cups, center dip."""
    left = join_c(
        cubic((cx - hw * 1.08, cy_base + hh * 1.65), (cx - hw * 1.10, cy_base + hh * 0.42),
              (cx - hw * 0.86, cy_base - hh * 0.10), (cx - hw * 0.48, cy_base), 16),
        cubic((cx - hw * 0.48, cy_base), (cx - hw * 0.16, cy_base + hh * 0.02),
              (cx - hw * 0.08, cy_base + hh * 0.45), (cx, cy_base + hh * 0.95), 12),
    )
    right = join_c(
        cubic((cx, cy_base + hh * 0.95), (cx + hw * 0.08, cy_base + hh * 0.45),
              (cx + hw * 0.16, cy_base + hh * 0.02), (cx + hw * 0.48, cy_base), 12),
        cubic((cx + hw * 0.48, cy_base), (cx + hw * 0.86, cy_base - hh * 0.10),
              (cx + hw * 1.10, cy_base + hh * 0.42), (cx + hw * 1.08, cy_base + hh * 1.65), 16),
    )
    pts = left + right[1:]
    if tilt:
        a = math.radians(tilt)
        ca, sa = math.cos(a), math.sin(a)
        pts = [(cx + (x - cx) * ca - (y - cy_base) * sa,
                cy_base + (x - cx) * sa + (y - cy_base) * ca) for x, y in pts]
    return pts


def box_lively(x0, x1, y0, y1, lean=8.0):
    """Hand-drawn three-stroke box (竖, 横折, 横) with gentle bow and rising top."""
    xm = (x0 + x1) / 2
    s1 = P((x0, y1), (x0 - 3, (y0 + y1) / 2), (x0 + lean * 0.3, y0))
    s2 = P((x0, y1), (xm, y1 + 10), (x1, y1 + 4), (x1 - 2, (y0 + y1) / 2), (x1 - lean * 0.3, y0))
    s3 = P((x0 + lean * 0.3, y0), (xm, y0 + 5), (x1 - lean * 0.3, y0))
    return [s1, s2, s3]


# Lively hand-drawn skeletons (final font units, UPM=1000, baseline y=0)
SPIRIT_BASE = {
    '萌': [
        P((176, 718), (500, 732), (828, 746)),
        P((358, 798), (352, 730), (342, 658)),
        P((636, 808), (644, 732), (654, 662)),
    ] + box_lively(166, 430, 146, 594) + [
        P((170, 368), (298, 376), (428, 380)),
        P((554, 618), (552, 470), (536, 318), (496, 198), (442, 110)),
        P((554, 618), (698, 630), (846, 634), (844, 460), (840, 196), (826, 130), (780, 120)),
        P((556, 432), (698, 440), (842, 446)),
        P((552, 272), (696, 278), (840, 284)),
    ],
    '喵': [
        P((392, 744), (630, 756), (878, 764)),
        P((512, 814), (516, 746), (510, 676)),
        P((754, 820), (762, 750), (768, 680)),
    ] + box_lively(426, 872, 108, 634) + [
        P((430, 372), (648, 380), (870, 376)),
        P((649, 626), (645, 370), (649, 114)),
    ],
    '酱': [
        P((226, 668), (276, 608)),
        P((166, 456), (256, 506), (348, 558)),
        P((378, 758), (374, 578), (376, 396)),
        P((578, 780), (532, 690), (464, 598), (410, 548)),
        P((542, 698), (688, 710), (714, 682), (662, 590), (524, 476)),
        P((556, 600), (606, 538)),
        P((116, 414), (500, 424), (884, 432)),
        P((262, 354), (256, 214), (262, 76)),
        P((262, 354), (500, 364), (740, 354), (738, 214), (736, 76)),
        P((424, 348), (420, 282), (404, 214)),
        P((578, 348), (582, 282), (596, 214)),
        P((262, 76), (500, 82), (736, 76)),
    ],
    '猫': [
        P((304, 756), (244, 676), (150, 584)),
        P((172, 708), (248, 586), (272, 442), (266, 286), (232, 176), (178, 134), (142, 148)),
        P((262, 478), (186, 370), (96, 264)),
        P((408, 742), (640, 754), (878, 760)),
        P((526, 812), (530, 748), (524, 678)),
        P((754, 818), (762, 752), (768, 684)),
    ] + box_lively(414, 870, 108, 634) + [
        P((418, 372), (644, 380), (868, 374)),
        P((643, 626), (639, 370), (643, 114)),
    ],
    '咪': [
        P((420, 716), (456, 656), (484, 612)),
        P((778, 724), (734, 660), (706, 616)),
        P((380, 496), (628, 508), (874, 522)),
        P((628, 818), (622, 560), (626, 320), (630, 96)),
        P((594, 474), (530, 366), (448, 258), (352, 166)),
        P((654, 468), (728, 372), (814, 266), (898, 194), (918, 190)),
    ],
    '爱': [
        P((618, 748), (488, 738), (346, 704), (258, 666)),
        P((248, 642), (282, 584)),
        P((486, 650), (494, 592)),
        P((704, 664), (660, 600)),
        P((192, 556), (180, 454)),
        P((202, 544), (500, 556), (798, 548), (776, 472)),
        P((286, 378), (500, 390), (716, 398)),
        P((446, 448), (400, 324), (304, 204), (162, 104)),
        P((388, 248), (526, 264), (656, 268), (598, 182), (486, 110), (348, 72)),
        P((404, 208), (526, 154), (666, 98), (824, 62), (882, 58)),
    ],
    '可': [
        P((120, 704), (500, 716), (884, 724)),
    ] + box_lively(230, 466, 288, 532) + [
        P((670, 704), (666, 480), (666, 256), (658, 142), (622, 112), (588, 130)),
    ],
    '软': [
        P((118, 592), (272, 600), (428, 608)),
        P((316, 684), (258, 524), (178, 412), (284, 416), (424, 422)),
        P((92, 204), (258, 226), (434, 248)),
        P((314, 686), (310, 420), (314, 150), (318, 70)),
        P((628, 772), (592, 658), (510, 558), (456, 512)),
        P((554, 632), (690, 646), (826, 648), (794, 572)),
        P((606, 470), (582, 342), (532, 222), (468, 118)),
        P((588, 352), (700, 236), (822, 142), (906, 108)),
    ],
    '圆': [
        P((138, 42), (128, 270), (130, 546), (146, 744), (340, 764), (500, 770), (660, 764), (854, 744), (870, 546), (872, 270), (862, 44)),
    ] + box_lively(330, 670, 506, 644, lean=4.0) + [
        P((292, 378), (288, 292), (292, 210)),
        P((292, 378), (500, 386), (708, 378), (706, 292), (704, 210)),
        P((452, 362), (424, 282), (374, 208), (332, 172)),
        P((546, 282), (602, 228), (650, 178)),
        P((132, 42), (500, 50), (862, 44)),
    ],
    '方': [
        P((464, 814), (528, 742)),
        P((118, 612), (500, 626), (884, 634)),
        P((434, 474), (566, 484), (704, 480), (698, 322), (680, 188), (646, 122), (604, 114)),
        P((458, 614), (410, 458), (316, 298), (166, 118)),
    ],
    '寸': [
        P((126, 544), (500, 558), (878, 568)),
        P((588, 796), (584, 540), (582, 280), (574, 152), (538, 118), (504, 134)),
        P((270, 448), (348, 350)),
    ],
    '之': [
        P((424, 812), (494, 728)),
        P((246, 576), (442, 596), (648, 600), (590, 504), (462, 404), (328, 318)),
        P((120, 296), (266, 286), (418, 250), (576, 200), (742, 142), (876, 106)),
    ],
    '间': [
        P((246, 806), (308, 732)),
        P((178, 740), (172, 412), (176, 64)),
        P((384, 742), (604, 754), (826, 746), (822, 450), (818, 158), (796, 120), (764, 118)),
    ] + box_lively(354, 646, 206, 562, lean=4.0) + [
        P((356, 386), (500, 392), (644, 386)),
    ],
    '字': [
        P((482, 774), (522, 738)),
        P((218, 656), (208, 598)),
        P((208, 668), (506, 700), (798, 690), (774, 612)),
        P((336, 518), (500, 530), (656, 518), (594, 438)),
        P((572, 476), (562, 352), (540, 226), (498, 138), (452, 106), (414, 118)),
        P((124, 332), (500, 348), (880, 354)),
    ],
    '有': [
        P((134, 656), (500, 670), (876, 678)),
        P((488, 804), (444, 640), (352, 474), (224, 316), (112, 196)),
        P((428, 524), (424, 368), (412, 232), (390, 114)),
        P((428, 524), (586, 536), (748, 528), (746, 336), (740, 164), (720, 122), (692, 118)),
        P((430, 388), (588, 394), (746, 396)),
        P((426, 248), (586, 254), (746, 256)),
    ],
    '天': [
        P((302, 744), (500, 758), (698, 752)),
        P((162, 518), (500, 534), (838, 548)),
        P((480, 742), (454, 526), (366, 346), (236, 214), (124, 122)),
        P((508, 518), (604, 396), (714, 268), (842, 154), (894, 134)),
    ],
    '地': [
        P((100, 514), (226, 522), (350, 528)),
        P((228, 724), (224, 448), (226, 168)),
        P((94, 152), (238, 196), (384, 242)),
        P((366, 552), (578, 564), (794, 552), (782, 380)),
        P((578, 790), (576, 510), (578, 208)),
        join_c(P((404, 404), (400, 282), (416, 178), (468, 120)),
               cubic((468, 120), (540, 96), (680, 100), (798, 124), 14),
               cubic((798, 124), (878, 142), (890, 218), (878, 312), 14)),
    ],
    '国': [
        P((132, 754), (126, 400), (132, 44)),
        P((132, 754), (500, 766), (868, 754), (864, 400), (862, 44)),
        P((292, 592), (500, 602), (708, 594)),
        P((314, 412), (500, 420), (686, 416)),
        P((500, 598), (496, 418), (500, 214)),
        P((568, 340), (626, 286)),
        P((264, 214), (500, 222), (736, 212)),
        P((132, 44), (500, 50), (862, 44)),
    ],
    '安': [
        P((482, 774), (522, 738)),
        P((218, 656), (208, 598)),
        P((208, 668), (506, 700), (796, 688), (772, 610)),
        P((476, 576), (424, 456), (336, 330), (470, 308), (692, 286)),
        P((580, 568), (528, 446), (442, 320), (342, 222), (236, 160)),
        P((244, 392), (496, 404), (772, 414)),
    ],
    '家': [
        P((482, 774), (522, 738)),
        P((218, 656), (208, 598)),
        P((208, 668), (506, 700), (796, 688), (772, 610)),
        P((330, 554), (500, 562), (670, 556)),
        P((432, 552), (376, 466), (294, 388), (222, 350)),
        P((516, 554), (496, 432), (456, 300), (396, 202), (336, 162)),
        P((428, 436), (358, 362), (282, 304)),
        P((394, 326), (312, 256), (232, 194)),
        P((526, 432), (604, 344), (694, 258), (798, 176)),
    ],
    '口': box_lively(228, 770, 178, 594, lean=8.0),
    '日': box_lively(236, 762, 146, 692, lean=6.0) + [
        P((240, 420), (500, 430), (760, 420)),
    ],
}

# Mouth-radical omega replacements for B and C (喵 and 咪)
OMEGA_BOX = {
    '喵': P(*omega_pts(196, 286, 86, 102, tilt=-2.0)),
    '咪': P(*omega_pts(184, 284, 80, 98, tilt=2.0)),
}
OMEGA_BOX_C = {
    '喵': P(*omega_pts(196, 284, 88, 104, tilt=-7.0)),
    '咪': P(*omega_pts(184, 282, 82, 100, tilt=6.0)),
}


# ---------------------------------------------------------------------------
# Soft pressure brush
# ---------------------------------------------------------------------------

def stroke_geom(st, base_r, mode='auto'):
    if isinstance(st[0], str) and st[0] == 'dot':
        _, cx, cy, cr = st
        return Point(cx, cy).buffer(cr, quad_segs=12)
    pts = [(float(p[0]), float(p[1])) for p in st]
    if len(pts) == 1:
        return Point(pts[0][0], pts[0][1]).buffer(base_r, quad_segs=12)
    raw_len = sum(math.hypot(pts[k][0] - pts[k-1][0], pts[k][1] - pts[k-1][1]) for k in range(1, len(pts)))
    is_closed = math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 9.0
    if not is_closed and raw_len < base_r * 2.15:
        return bean_dot(pts[0][0], pts[0][1], pts[-1][0], pts[-1][1], base_r * 1.02)
    sm = smooth_polyline(pts, simplify_tol=3.8 if mode != 'latin' else 2.0,
                         corner_cut=112.0 if mode != 'latin' else 34.0, closed=is_closed)
    if len(sm) < 2:
        return Point(pts[0][0], pts[0][1]).buffer(base_r, quad_segs=12)
    # Extra gentle flow smoothing so long strokes bend continuously (handwritten feel)
    if not is_closed and mode != 'latin':
        for _ in range(3):
            sm = [sm[0]] + [(0.24*sm[i-1][0] + 0.52*sm[i][0] + 0.24*sm[i+1][0],
                             0.24*sm[i-1][1] + 0.52*sm[i][1] + 0.24*sm[i+1][1]) for i in range(1, len(sm)-1)] + [sm[-1]]
    ls = LineString(sm)
    L = ls.length
    if L < 1.0:
        return Point(sm[0][0], sm[0][1]).buffer(base_r, quad_segs=12)
    if is_closed or mode == 'uniform':
        return ls.buffer(base_r, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)

    x0, y0 = sm[0]
    x1, y1 = sm[-1]
    dx, dy = x1 - x0, y1 - y0
    kind = 'generic'
    if abs(dy) < 0.32 * abs(dx):
        kind = 'heng'
    elif dx < -0.42 * L and dy < -0.35 * L:
        kind = 'pie'
    elif dx > 0.42 * L and dy < -0.35 * L:
        kind = 'na'

    def rf(t):
        if kind == 'heng':
            return 0.97 + 0.045 * math.sin(math.pi * t) + 0.04 * t
        if kind == 'pie':
            return 1.05 - 0.21 * (t ** 1.5)
        if kind == 'na':
            return 0.89 + 0.21 * math.sin(math.pi * min(1.0, t * 1.12))
        return 1.0 + 0.028 * math.sin(2 * math.pi * t)

    n = max(6, int(L / 5.5))
    circles = []
    for i in range(n + 1):
        t = i / n
        p = ls.interpolate(t * L)
        circles.append(Point(p.x, p.y).buffer(base_r * rf(t), quad_segs=10))
    return union_all(circles, grid_size=0.2)


# ---------------------------------------------------------------------------
# Expressive cat parts
# ---------------------------------------------------------------------------

def _fillet_corner(A, B, C, r, steps=14):
    """Quadratic fillet from edge AB to edge BC with exact radius r at vertex B."""
    ux, uy = A[0] - B[0], A[1] - B[1]
    vx, vy = C[0] - B[0], C[1] - B[1]
    la, lb = math.hypot(ux, uy), math.hypot(vx, vy)
    ux, uy, vx, vy = ux / la, uy / la, vx / lb, vy / lb
    cosang = max(-1.0, min(1.0, ux * vx + uy * vy))
    ang = math.acos(cosang)  # interior angle between rays
    half = max(0.12, ang / 2.0)
    t = min(r / math.tan(half), la * 0.46, lb * 0.46)
    r_eff = t * math.tan(half)
    p1 = (B[0] + ux * t, B[1] + uy * t)
    p2 = (B[0] + vx * t, B[1] + vy * t)
    return quad(p1, B, p2, steps)


def curved_ear(geom, cx, apex_y=930.0, width=178.0, side_sign=-1.0, lean=16.0, embed=30.0, round_r=26.0, height=None):
    """Plump broad rounded-tip cat ear with explicit absolute apex height."""
    top_y = _slice_y_top(geom, cx)
    if top_y is None:
        top_y = geom.bounds[3]
    base_y = top_y - embed
    if height is not None:
        apex_y = base_y + height
    apex = (cx + side_sign * lean, apex_y)
    bl = (cx - width * 0.55, base_y)
    br = (cx + width * 0.45, base_y)
    tri = _rounded_triangle(bl, apex, br, r_bl=round_r*0.62, r_apex=round_r, r_br=round_r*0.62, bow_ab=12.0, bow_bc=7.0)
    return Polygon(tri).buffer(0)


def _rounded_triangle(A, B, C, r_bl=18.0, r_apex=26.0, r_br=18.0, bow_ab=6.0, bow_bc=4.0):
    # Order loop A -> B -> C -> A
    fA = _fillet_corner(C, A, B, r_bl, 10)   # a1 (on CA) .. a2 (on AB)
    fB = _fillet_corner(A, B, C, r_apex, 12) # b1 (on AB) .. b2 (on BC)
    fC = _fillet_corner(B, C, A, r_br, 10)   # c1 (on BC) .. c2 (on CA)

    def edge(P, Q, bow, n=14):
        # outward normal for counter-clockwise loop (A->B->C): right-hand side of tangent
        tx, ty = Q[0] - P[0], Q[1] - P[1]
        ln = math.hypot(tx, ty) or 1.0
        nx, ny = ty / ln, -tx / ln
        mid = ((P[0] + Q[0]) / 2 + nx * bow, (P[1] + Q[1]) / 2 + ny * bow)
        return quad(P, mid, Q, n)

    pts = fA + edge(fA[-1], fB[0], bow_ab) + fB + edge(fB[-1], fC[0], bow_bc) + fC + edge(fC[-1], fA[0], -3.0)
    return pts


def soft_whiskers(geom, specs, side='both', length=70.0, r=16.5):
    """specs: list of (y, tip_dy, bow) for fanned natural whiskers."""
    out = []
    for y, tip_dy, bow in specs:
        line = LineString([(0, y), (1000, y)])
        inter = geom.intersection(line)
        items = [inter] if inter.geom_type == 'LineString' else list(getattr(inter, 'geoms', []))
        ivs = sorted([(g.bounds[0], g.bounds[2]) for g in items if g.geom_type == 'LineString' and g.length > 5])
        if not ivs:
            continue
        lx, rx = ivs[0][0], ivs[-1][1]
        if side in ('both', 'left'):
            p0, p2 = (lx + 26, y), (lx - length, y + tip_dy)
            p1 = ((p0[0] + p2[0]) / 2, (p0[1] + p2[1]) / 2 + bow)
            out.append(_stroke_buffer(quad(p0, p1, p2, 16), r, cut=10))
        if side in ('both', 'right'):
            p0, p2 = (rx - 26, y), (rx + length, y + tip_dy)
            p1 = ((p0[0] + p2[0]) / 2, (p0[1] + p2[1]) / 2 + bow)
            out.append(_stroke_buffer(quad(p0, p1, p2, 16), r, cut=10))
    return out


def _holes(geom):
    polys = [geom] if geom.geom_type == 'Polygon' else list(getattr(geom, 'geoms', []))
    hs = []
    for p in polys:
        if p.geom_type == 'Polygon':
            for ring in p.interiors:
                hs.append(Polygon(ring).bounds)
    return hs


def _arch(cx, cy, w=56.0, h=24.0, r=9.0):
    pts = quad((cx - w / 2, cy - h * 0.38), (cx, cy + h * 0.85), (cx + w / 2, cy - h * 0.38), 16)
    return LineString(pts).buffer(r, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)


def _tiny_omega(cx, cy, hw=32.0, hh=17.0, r=7.5, tilt=0.0):
    pts = omega_pts(cx, cy, hw, hh, tilt=tilt)
    # omega_pts returns full double-lobed mouth spanning ~2.16*hw; scale is already small
    return LineString(pts).buffer(r, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)


def face_in_hole(geom, style='happy'):
    hs = _holes(geom)
    if not hs:
        return []
    hx0, hy0, hx1, hy1 = max(hs, key=lambda b: (b[2]-b[0])*(b[3]-b[1]))
    cx, cy = (hx0 + hx1) / 2, (hy0 + hy1) / 2
    hw, hh = hx1 - hx0, hy1 - hy0
    parts = []
    if style == 'happy':
        ey = cy + hh * 0.16
        ex = hw * 0.27
        parts.append(_arch(cx - ex, ey, w=hw*0.205, h=hh*0.095, r=min(hw, hh)*0.036))
        parts.append(_arch(cx + ex, ey, w=hw*0.205, h=hh*0.095, r=min(hw, hh)*0.036))
        parts.append(_tiny_omega(cx, cy - hh*0.19, hw=hw*0.105, hh=hh*0.062, r=min(hw, hh)*0.032))
    else:  # wink: left open pupil with glint, right happy eye, tilted omega smirk
        ey = cy + hh * 0.16
        ex = hw * 0.27
        pr = min(hw, hh) * 0.088
        pupil = Point(cx - ex, ey + pr*0.1).buffer(pr, quad_segs=14)
        glint = Point(cx - ex - pr*0.30, ey + pr*0.40).buffer(pr*0.30, quad_segs=10)
        parts.append(pupil.difference(glint))
        parts.append(_arch(cx + ex, ey, w=hw*0.205, h=hh*0.098, r=min(hw, hh)*0.036))
        parts.append(_tiny_omega(cx, cy - hh*0.19, hw=hw*0.108, hh=hh*0.064, r=min(hw, hh)*0.032, tilt=-8.0))
    face = union_all(parts, grid_size=0.2)
    for factor in (0.92, 0.85):
        if face.intersection(geom).area > 0.5:
            face = shp_scale(face, xfact=factor, yfact=factor, origin=(cx, cy))
    return [face]


def paw_pad_in_hole(geom):
    hs = _holes(geom)
    if not hs:
        return []
    hx0, hy0, hx1, hy1 = max(hs, key=lambda b: (b[2]-b[0])*(b[3]-b[1]))
    cx, cy = (hx0 + hx1) / 2, (hy0 + hy1) / 2 - 6
    hw = hx1 - hx0
    ss = hw * 0.235
    main_pad = shp_scale(Point(0, 0).buffer(1.0, quad_segs=14), xfact=ss * 1.12, yfact=ss * 0.88)
    main_pad = shp_tr(main_pad, xoff=cx, yoff=cy - ss * 0.62)
    toes = []
    for dx, dy in [(-1.42, 0.24), (-0.50, 1.05), (0.50, 1.05), (1.42, 0.24)]:
        t = shp_scale(Point(0, 0).buffer(1.0, quad_segs=10), xfact=ss * 0.37, yfact=ss * 0.45)
        toes.append(shp_tr(t, xoff=cx + dx * ss, yoff=cy + dy * ss * 0.90 + ss * 0.02))
    paw = union_all([main_pad] + toes, grid_size=0.2)
    if paw.intersection(geom).area > 0.5:
        paw = shp_scale(paw, xfact=0.88, yfact=0.88, origin=(cx, cy))
    return [paw]


# ---------------------------------------------------------------------------
# Direction-specific decorator factories
# ---------------------------------------------------------------------------

def deco_for(ch, direction):
    is_c = direction == 'C'
    is_a = direction == 'A'

    if ch in ('o', 'O'):
        def do(geom, bounds):
            # Ears outer edge flows from cheek line (round head silhouette, no side ledges)
            lx, rx = 162.0, 338.0
            if ch == 'o':
                apex_a, apex_b = 590.0, 578.0
                w_l, w_r = 136.0, 134.0
            else:
                apex_a, apex_b = 856.0, 842.0
                w_l, w_r = 136.0, 134.0
            if direction == 'A':
                return [
                    curved_ear(geom, lx, apex_y=apex_a - 4, width=w_l, side_sign=-1, lean=14, embed=34),
                    curved_ear(geom, rx, apex_y=apex_a - 6, width=w_r, side_sign=1, lean=14, embed=34),
                ]
            if is_c:
                ears = [
                    curved_ear(geom, lx, apex_y=apex_a + 6, width=w_l + 2, side_sign=-1, lean=12, embed=34),
                    curved_ear(geom, rx, apex_y=apex_b - 10, width=w_r + 4, side_sign=1, lean=30, embed=32, round_r=28),
                ]
                return ears + face_in_hole(geom, style='wink')
            return [
                curved_ear(geom, lx, apex_y=apex_a, width=w_l, side_sign=-1, lean=10, embed=34, round_r=30),
                curved_ear(geom, rx, apex_y=apex_b, width=w_r, side_sign=1, lean=20, embed=34, round_r=30),
            ] + face_in_hole(geom, style='happy')
        return do

    if ch in ('圆', '国'):
        def dframe(geom, bounds):
            # Outer ear base aligns with outer cheek wall (x~140 / x~860): no ledge, true cat-head profile!
            beam_top = _slice_y_top(geom, 500.0) or 780.0
            apex_b = beam_top + (150 if not is_c else 154)
            if is_c:
                ears = [
                    curved_ear(geom, 246, apex_y=apex_b + 14, width=192, side_sign=-1, lean=12, embed=32),
                    curved_ear(geom, 754, apex_y=apex_b - 14, width=194, side_sign=1, lean=32, embed=30, round_r=28),
                ]
            elif is_a:
                ears = [
                    curved_ear(geom, 246, apex_y=apex_b, width=188, side_sign=-1, lean=8, embed=32),
                    curved_ear(geom, 754, apex_y=apex_b, width=188, side_sign=1, lean=8, embed=32),
                ]
            else:
                ears = [
                    curved_ear(geom, 246, apex_y=apex_b + 6, width=192, side_sign=-1, lean=8, embed=32),
                    curved_ear(geom, 754, apex_y=apex_b - 10, width=190, side_sign=1, lean=22, embed=32),
                ]
            wh = soft_whiskers(geom, [(438, 14, 7), (380, -12, -6)], length=52, r=16.5)
            return ears + wh
        return dframe

    if ch in ('字', '安', '家'):
        def droof(geom, bounds):
            # Measure roof top away from center tuft and left drop; ears stand clearly proud
            beam_top = max(_slice_y_top(geom, 340.0) or 745.0, _slice_y_top(geom, 660.0) or 745.0)
            apex_b = max(beam_top + 142, 890.0 if ch == '字' else 884.0)
            if is_c:
                return [
                    curved_ear(geom, 308, apex_y=apex_b + 12, width=134, side_sign=-1, lean=14, embed=30, round_r=30),
                    curved_ear(geom, 692, apex_y=apex_b - 14, width=136, side_sign=1, lean=32, embed=28, round_r=30),
                ]
            if is_a:
                return [
                    curved_ear(geom, 308, apex_y=apex_b, width=132, side_sign=-1, lean=10, embed=30, round_r=30),
                    curved_ear(geom, 692, apex_y=apex_b, width=132, side_sign=1, lean=10, embed=30, round_r=30),
                ]
            return [
                curved_ear(geom, 308, apex_y=apex_b + 6, width=134, side_sign=-1, lean=10, embed=30, round_r=30),
                curved_ear(geom, 692, apex_y=apex_b - 10, width=134, side_sign=1, lean=22, embed=30, round_r=30),
            ]
        return droof

    if ch in ('喵', '猫'):
        def dmiao(geom, bounds):
            # Whiskers from right side of Tian (avoid touching inner cross by targeting outer right band)
            specs = [(332, 22, 12), (262, -18, -10)] if not is_c else [(338, 28, 15), (252, -24, -13)]
            # locate right wall stroke near x ~ 860..920 via horizontal slice intervals
            out = []
            for y, dy, bow in specs:
                inter = geom.intersection(LineString([(0, y), (1000, y)]))
                items = [inter] if inter.geom_type == 'LineString' else list(getattr(inter, 'geoms', []))
                ivs = sorted([(g.bounds[0], g.bounds[2]) for g in items if g.geom_type == 'LineString' and g.length > 5])
                if not ivs:
                    continue
                # rightmost interval is outer wall of 田 (whiskers fan outward right from it)
                x0w, x1w = ivs[-1]
                if x0w < 700:
                    continue
                p0, p2 = (x0w + 24, y), (x1w + 72, y + dy)
                p1 = ((p0[0] + p2[0]) / 2, (p0[1] + p2[1]) / 2 + bow)
                out.append(_stroke_buffer(quad(p0, p1, p2, 16), 17.5, cut=10))
            # In C also add subtle left-side whiskers from 喵/猫 right component? Keep asymmetric (one side) clean.
            return out
        return dmiao

    if ch == '口':
        def dkou(geom, bounds):
            bx0, _, bx1, _ = bounds
            w = bx1 - bx0
            beam_top = _slice_y_top(geom, 500.0) or 640.0
            lx, rx = bx0 + w * 0.31, bx1 - w * 0.31
            ears = [
                curved_ear(geom, lx, apex_y=beam_top + (122 if is_c else 114), width=150, side_sign=-1, lean=14, embed=30),
                curved_ear(geom, rx, apex_y=beam_top + (102 if is_c else 112), width=150, side_sign=1, lean=30 if is_c else 16, embed=30),
            ]
            return ears + paw_pad_in_hole(geom)
        return dkou

    if ch == '日':
        def dri(geom, bounds):
            bx0, _, bx1, _ = bounds
            w = bx1 - bx0
            beam_top = _slice_y_top(geom, 500.0) or 740.0
            lx, rx = bx0 + w * 0.31, bx1 - w * 0.31
            ears = [
                curved_ear(geom, lx, apex_y=beam_top + 112, width=144, side_sign=-1, lean=12, embed=30),
                curved_ear(geom, rx, apex_y=beam_top + (104 if not is_c else 94), width=144, side_sign=1, lean=18 if not is_c else 30, embed=30),
            ]
            return ears + soft_whiskers(geom, [(418, 13, 7), (352, -11, -6)], length=50, r=15.5)
        return dri

    return None


C_POSES = {
    '萌': (1.4, 4), '喵': (-2.3, 9), '酱': (1.3, 2), '猫': (-1.8, 7), '咪': (2.5, 6), '爱': (-1.6, 5),
    '可': (-1.2, 3), '软': (1.8, 5), '圆': (-1.1, 2), '方': (1.8, 4), '寸': (-1.5, 0), '之': (-2.2, 8),
    '间': (1.3, 3), '字': (1.6, 6), '有': (-1.4, 4), '天': (1.5, 3), '地': (-1.6, 0), '国': (-1.2, 2),
    '安': (-1.7, 5), '家': (1.4, 6), '口': (-1.5, 4), '日': (1.6, 3),
}


def build_glyph_contours(strokes, base_r, direction, ch=None, is_latin=False):
    geoms = [stroke_geom(st, base_r, mode='latin' if is_latin else 'auto') for st in strokes if st]
    merged = union_all(geoms, grid_size=0.2)
    deco = deco_for(ch, direction) if ch else None
    if deco is not None:
        extras = deco(merged, merged.bounds)
        if extras:
            merged = union_all([merged] + list(extras), grid_size=0.2)
    merged = merged.simplify(0.42, preserve_topology=True)

    if direction == 'C' and ch in C_POSES and not is_latin:
        ang, bounce = C_POSES[ch]
        merged = shp_rotate(merged, ang, origin=(500, 420))
        merged = shp_tr(merged, xoff=0, yoff=bounce)
    elif is_latin and direction == 'C' and ch in ('o', 'O'):
        merged = shp_rotate(merged, -2.2, origin=(250, 250))

    minx, miny, maxx, maxy = merged.bounds
    bw = max(1.0, maxx - minx)
    max_w = 884.0 if not is_latin else (462.0 if ch == 'o' else 456.0)
    max_y_lim, min_y_lim = 862.0, -218.0
    # Uniform scale about a LOW pivot so baseline stays planted (never pushes glyph below baseline)
    pivot_y = 40.0 if not is_latin else -20.0
    s_fit = min(1.0, max_w / bw, (max_y_lim - pivot_y) / max(1.0, maxy - pivot_y),
                (pivot_y - min_y_lim) / max(1.0, pivot_y - miny))
    if s_fit < 0.999:
        merged = shp_scale(merged, xfact=s_fit, yfact=s_fit, origin=(500.0 if not is_latin else 250.0, pivot_y))
    minx, miny, maxx, maxy = merged.bounds
    target_cx = 500.0 if not is_latin else (minx + maxx) / 2
    dx = (target_cx - (minx + maxx) / 2.0) * (0.8 if not is_latin else 1.0)
    lo = (28.0 - minx) if not is_latin else (24.0 - minx)
    hi = (1000.0 - 28.0 - maxx) if not is_latin else ((500.0 - 24.0) - maxx)
    dx = max(lo, min(hi, dx))
    if abs(dx) > 0.05:
        merged = shp_tr(merged, xoff=dx, yoff=0.0)
    return poly_to_clean_contours(merged)


def get_strokes_for(ch, direction):
    strokes = [list(s) for s in SPIRIT_BASE[ch]]
    if ch == '喵':
        if direction in ('B', 'C'):
            return [OMEGA_BOX[ch] if direction == 'B' else OMEGA_BOX_C[ch]] + strokes
        return box_lively(126, 308, 254, 522, lean=6.0) + strokes
    if ch == '咪':
        if direction in ('B', 'C'):
            return [OMEGA_BOX[ch] if direction == 'B' else OMEGA_BOX_C[ch]] + strokes
        return box_lively(124, 304, 254, 522, lean=6.0) + strokes
    return strokes


def _oval_pts(cx, cy, rx, ry, n=72):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]


LATIN_OVALS = {
    'o': [_oval_pts(250, 214, 186, 186)],  # round cat head: 454x454 outer body, circular 290x290 hole
    'O': [_oval_pts(250, 322, 186, 332)],  # O keeps cap height but with fuller cheeks
}


def make_direction_ttf(direction):
    tt = TTFont(str(BASE_TTF))
    glyf = tt['glyf']
    cmap = tt.getBestCmap()
    targets = sorted(SPIRIT_BASE.keys())
    issues = []
    for ch in targets:
        contours = build_glyph_contours(get_strokes_for(ch, direction), R_CJK, direction, ch=ch)
        pen = TTGlyphPen(None)
        for c in contours:
            pen.moveTo(c[0])
            for pt in c[1:]:
                pen.lineTo(pt)
            pen.closePath()
        gname = cmap[ord(ch)]
        glyf[gname] = pen.glyph()
        tt['hmtx'][gname] = (1000, min(min(p[0] for p in c) for c in contours) if contours else 0)
        xs = [p[0] for c in contours for p in c]
        ys = [p[1] for c in contours for p in c]
        if xs and (min(xs) < 20 or max(xs) > 980 or min(ys) < -225 or max(ys) > 875):
            issues.append((ch, min(xs), max(xs), min(ys), max(ys)))

    for ch, adv in [('o', 500), ('O', 500)]:
        # prevent low-pivot x scaling from shrinking o body: center pivot on glyph itself
        contours = build_glyph_contours(LATIN_OVALS[ch], 40.0, direction, ch=ch, is_latin=True)
        pen = TTGlyphPen(None)
        for c in contours:
            pen.moveTo(c[0])
            for pt in c[1:]:
                pen.lineTo(pt)
            pen.closePath()
        gname = cmap[ord(ch)]
        glyf[gname] = pen.glyph()
        tt['hmtx'][gname] = (adv, min(min(p[0] for p in c) for c in contours) if contours else 0)
        xs = [p[0] for c in contours for p in c]
        if xs and (min(xs) < 18 or max(xs) > adv - 18):
            issues.append((ch, min(xs), max(xs)))

    ttf_path = OUT / f'CatMono-{direction}.ttf'
    woff2_path = OUT / f'CatMono-{direction}.woff2'
    tt.save(str(ttf_path))
    w = TTFont(str(ttf_path))
    w.flavor = 'woff2'
    w.save(str(woff2_path))
    print(f'Direction {direction}: saved {ttf_path.name} ({ttf_path.stat().st_size//1024} KB), bounds issues: {issues}')
    return ttf_path, woff2_path


def render_sheets(paths):
    sysf = '/System/Library/Fonts/STHeiti Medium.ttc'
    SF = lambda s: ImageFont.truetype(sysf, s)
    ink = (36, 38, 42)
    soft = (130, 116, 110)
    bg = (251, 249, 246)
    F = lambda path, sz: ImageFont.truetype(str(path), sz)

    cards = [
        ('baseline', BASE_TTF, '当前 v0.3（对照）', ['几何积木感偏重：横平竖直像方框，猫耳是统一贴上去的尖角，o 内五官挤成一小团'], False),
        ('A', paths['A'], '方向 A · 笔意传神', ['只做笔势与猫耳造型：横画轻扬微弓、撇捺柔弧舒展、点画顾盼；耳朵改圆软曲耳；', '喵/咪 保留正常口字旁，o/O 不画脸（干净耐看，适合日常正文）'], False),
        ('B', paths['B'], '方向 B · 神态传神 ★推荐', ['A 的灵动笔势 + 猫的神情：喵/咪 左口变圆润小猫 ω 嘴、耳朵微歪高低错落、', 'o 变圆脸笑眼（弯月笑眼 + 小 ω 嘴）—— 有表情但不夸张'], True),
        ('C', paths['C'], '方向 C · 俏皮姿态', ['在 B 基础上加歪头杀：整字 ±1.5°~2.5° 微倾与轻重起伏、一立一歪耳、', 'o/O 做眨眼（左圆瞳 + 右弯月笑眼）和歪嘴笑 —— 最有戏，适合标题展示'], False),
    ]

    W = 1500
    H = 140 + len(cards) * 548 + 30
    im = Image.new('RGB', (W, H), bg)
    d = ImageDraw.Draw(im)
    d.text((50, 32), 'Cat Mono —「传神」方向对比小样', font=SF(38), fill=ink)
    d.text((50, 86), '真实轮廓字体渲染 · 正式版 CatMono-Regular.ttf 未改动 · A/B/C 为独立试验字库', font=SF(22), fill=soft)

    cm_cmap = TTFont(str(paths['B'])).getBestCmap()
    def safe_font_text(s):
        for ch in s:
            assert ord(ch) in cm_cmap, f'missing char in sample: {ch}'
        return s

    y = 140
    for tag, ttf, title, desc, rec in cards:
        d.rounded_rectangle([35, y, W - 35, y + 530], radius=28, fill=(255, 253, 250),
                            outline=(236, 176, 158) if rec else (234, 224, 218), width=4 if rec else 2)
        d.text((75, y + 22), title, font=SF(31), fill=(212, 102, 88) if rec else ink)
        for li, line in enumerate(desc):
            d.text((75, y + 66 + li * 30), line, font=SF(21), fill=soft)

        ft_big = F(ttf, 138)
        chars_row = ['萌', '喵', '酱', '猫', '咪', '爱', '圆']
        for i, ch in enumerate(chars_row):
            x = 92 + i * 194
            d.text((x, y + 122), ch, font=ft_big, fill=ink)

        d.text((80, y + 286), '猫咪可爱  字有天地', font=F(ttf, 52), fill=ink)
        d.text((930, y + 278), 'meow', font=F(ttf, 64), fill=ink)
        d.text((1230, y + 278), 'o', font=F(ttf, 78), fill=ink)
        d.line([(75, y + 378), (W - 75, y + 378)], fill=(238, 230, 225), width=2)

        d.text((75, y + 394), '38px', font=SF(20), fill=soft)
        d.text((160, y + 390), safe_font_text('萌喵酱 猫咪可爱 方圆之间 字有天地'), font=F(ttf, 38), fill=ink)
        d.text((75, y + 454), '30px', font=SF(20), fill=soft)
        d.text((160, y + 450), safe_font_text('圆国字安家口日喵猫可软有天 o O Q 道过还进通这'), font=F(ttf, 30), fill=(84, 78, 78))
        y += 548
    p1 = ROOT / 'dist' / 'preview-spirit-directions.png'
    im.save(p1)
    print('Saved', p1)

    # Sheet 2: native-scale closeup of cat features (1420px wide -> minimal viewer scaling)
    detail_chars = ['o', '圆', '字', '口', '喵', '咪']
    ZW = 1420
    ZH = 104 + len(cards) * 258 + 30
    im2 = Image.new('RGB', (ZW, ZH), bg)
    d2 = ImageDraw.Draw(im2)
    d2.text((40, 28), '猫神态特写（o 眼神 / 猫耳轮廓 / 字顶层次 / ω 嘴）', font=SF(32), fill=ink)
    for r, (tag, ttf, title, desc, rec) in enumerate(cards):  # noqa: B007
        yy = 96 + r * 258
        d2.text((36, yy + 88), ['v0.3', 'A', 'B ★', 'C'][r], font=SF(32), fill=(212, 102, 88) if rec else soft)
        f = F(ttf, 172)
        for i, ch in enumerate(detail_chars):
            x = 114 + i * 214
            d2.rounded_rectangle([x, yy, x + 198, yy + 238], radius=20,
                                 fill=(255, 255, 255), outline=(238, 228, 222), width=2)
            d2.text((x + 99, yy + 120), ch, font=f, fill=ink, anchor='mm')
    p2 = ROOT / 'dist' / 'preview-spirit-closeup.png'
    im2.save(p2)
    print('Saved', p2)


def build_compare_html(paths, woff2s):
    b64s = {k: base64.b64encode(str(p) and Path(p).read_bytes()).decode('ascii') for k, p in woff2s.items()}
    base_woff = ROOT / '.qa' / 'v03_backup' / 'CatMono-Regular.woff2'
    b64s['baseline'] = base64.b64encode(base_woff.read_bytes()).decode('ascii')
    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cat Mono · 传神方向对比</title>
<style>
@font-face {{ font-family: 'CM-base'; src: url(data:font/woff2;base64,{b64s['baseline']}) format('woff2'); }}
@font-face {{ font-family: 'CM-A'; src: url(data:font/woff2;base64,{b64s['A']}) format('woff2'); }}
@font-face {{ font-family: 'CM-B'; src: url(data:font/woff2;base64,{b64s['B']}) format('woff2'); }}
@font-face {{ font-family: 'CM-C'; src: url(data:font/woff2;base64,{b64s['C']}) format('woff2'); }}
body {{ margin:0; padding:28px; background:#faf7f4; color:#28262a; font-family:-apple-system,'PingFang SC',sans-serif; }}
h1 {{ margin:0 0 8px; font-size:26px; }}
p.sub {{ margin:0 0 18px; color:#8a7d78; font-size:14px; }}
.bar {{ background:#fff; border:1px solid #eadfd8; border-radius:16px; padding:14px 18px; margin-bottom:20px; display:flex; gap:18px; align-items:center; flex-wrap:wrap; }}
.bar input[type=text] {{ flex:1; min-width:300px; font-size:20px; padding:10px 14px; border:1px solid #e3d5cc; border-radius:10px; }}
textarea {{ width:100%; box-sizing:border-box; min-height:88px; font-size:18px; padding:12px; border:1px solid #e3d5cc; border-radius:12px; margin-bottom:18px; }}
.grid {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; }}
.card {{ background:#fffdfb; border:1px solid #eadfd8; border-radius:20px; padding:20px 24px; }}
.card.rec {{ border:2.5px solid #e9a18e; }}
.card h2 {{ margin:0 0 6px; font-size:20px; }}
.card .note {{ color:#8a7d78; font-size:13px; margin-bottom:14px; line-height:1.6; }}
.sample {{ font-family:var(--ff); font-size:var(--sz,72px); line-height:1.45; word-break:break-word; white-space:pre-wrap; }}
.small {{ margin-top:12px; padding-top:12px; border-top:1px dashed #eadfd8; font-family:var(--ff); font-size:24px; line-height:1.6; }}
button {{ padding:8px 14px; border-radius:10px; border:1px solid #dccac0; background:#fff; cursor:pointer; font-size:14px; }}
button.on {{ background:#2b292d; color:#fff; }}
@media(max-width:900px) {{ .grid {{ grid-template-columns:1fr; }} }}
</style></head><body>
<h1>Cat Mono —「传神」三个方向实时对比</h1>
<p class="sub">原型字体仅内嵌在本页，未安装到系统、未改动正式版 CatMono-Regular.ttf。目前 A/B/C 对 22 个招牌汉字 + o/O 做了重绘（其余字暂沿用 v0.3，方便先看方向）。</p>
<div class="bar">
  <label>预览字号 <input id="sz" type="range" min="24" max="150" value="76" oninput="document.documentElement.style.setProperty('--sz', this.value+'px'); document.getElementById('szv').textContent=this.value+'px'"> <span id="szv">76px</span></label>
  <button id="darkBtn" onclick="toggleDark()">切换深色底</button>
  <span style="color:#8a7d78;font-size:13px">提示：样品主要重绘了「萌喵酱猫咪爱可软圆方寸之间字有天地国·安·家·口·日」和 o/O；其他汉字还是旧骨架。</span>
</div>
<textarea id="txt" oninput="updateText()">萌喵酱  猫咪可爱
方寸之间，字有天地
圆 国 安 家 口 日 有 软
meow meow Cat Mono o O</textarea>
<div class="grid">
  <div class="card"><h2>当前 v0.3（对照）</h2><div class="note">几何积木骨架 + 统一尖角猫耳</div><div class="sample" style="font-family:'CM-base'"></div><div class="small" style="font-family:'CM-base'"></div></div>
  <div class="card"><h2>方向 A · 笔意传神</h2><div class="note">横画轻扬、撇捺柔弧舒展、点画顾盼；耳朵改圆软曲耳；o/O 只有耳、不画脸</div><div class="sample" style="font-family:'CM-A'"></div><div class="small" style="font-family:'CM-A'"></div></div>
  <div class="card rec"><h2>方向 B · 神态传神 ★推荐</h2><div class="note">A 的笔势 + 喵/咪左口变成小猫 ω 嘴、圆软微歪耳、o/O 内嵌弯月笑眼 ⌒⌒ 和小 ω 嘴</div><div class="sample" style="font-family:'CM-B'"></div><div class="small" style="font-family:'CM-B'"></div></div>
  <div class="card"><h2>方向 C · 俏皮姿态</h2><div class="note">B 的基础上加整字微倾与重心起伏、一立一歪猫耳、o/O 眨眼 wink 和歪嘴笑</div><div class="sample" style="font-family:'CM-C'"></div><div class="small" style="font-family:'CM-C'"></div></div>
</div>
<script>
function updateText() {{
  const v = document.getElementById('txt').value;
  document.querySelectorAll('.sample').forEach(e => e.textContent = v);
  document.querySelectorAll('.small').forEach(e => e.textContent = v + ' 0123 ABC abc');
}}
let dark = false;
function toggleDark() {{
  dark = !dark;
  document.body.style.background = dark ? '#222026' : '#faf7f4';
  document.querySelectorAll('.card').forEach(c => {{
    c.style.background = dark ? '#2d2a32' : '#fffdfb';
    c.style.color = dark ? '#f4ece8' : '#28262a';
  }});
}}
updateText();
</script></body></html>"""
    out_html = ROOT / 'spirit-compare.html'
    out_html.write_text(html, encoding='utf-8')
    print('Saved', out_html)


def main():
    paths = {}
    woff2s = {}
    for d in ('A', 'B', 'C'):
        t, w = make_direction_ttf(d)
        paths[d] = t
        woff2s[d] = w
    render_sheets(paths)
    build_compare_html(paths, woff2s)


if __name__ == '__main__':
    main()
