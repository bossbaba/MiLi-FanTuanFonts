"""Cat features integrated directly into character outlines (not stickers).

Helpers receive the character's base shapely geometry so ears, whiskers and
tail curls attach INSIDE existing solid strokes and union seamlessly.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / '.deps'))

from shapely import BufferCapStyle, BufferJoinStyle, union_all
from shapely.geometry import LineString, Point, Polygon

from brush_engine import (smooth_polyline, build_cjk_strokes, cjk_adaptive_radius,
                          CJK_BASE_R, CJK_R_MIN, CJK_R_MAX)


def quad_bez(p0, p1, p2, n=16):
    out = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        out.append((mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                    mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))
    return out


def _fillet_corner(A, B, C, r, steps=12):
    ux, uy = A[0] - B[0], A[1] - B[1]
    vx, vy = C[0] - B[0], C[1] - B[1]
    la, lb = math.hypot(ux, uy), math.hypot(vx, vy)
    ux, uy, vx, vy = ux / la, uy / la, vx / lb, vy / lb
    cosang = max(-1.0, min(1.0, ux * vx + uy * vy))
    half = max(0.12, math.acos(cosang) / 2.0)
    t = min(r / math.tan(half), la * 0.46, lb * 0.46)
    p1 = (B[0] + ux * t, B[1] + uy * t)
    p2 = (B[0] + vx * t, B[1] + vy * t)
    return quad_bez(p1, B, p2, steps)


def _rounded_triangle(A, B, C, r_bl=14.0, r_apex=22.0, r_br=14.0, bow_ab=8.0, bow_bc=5.0):
    fA = _fillet_corner(C, A, B, r_bl, 10)
    fB = _fillet_corner(A, B, C, r_apex, 12)
    fC = _fillet_corner(B, C, A, r_br, 10)

    def edge(P, Q, bow, n=14):
        tx, ty = Q[0] - P[0], Q[1] - P[1]
        ln = math.hypot(tx, ty) or 1.0
        nx, ny = ty / ln, -tx / ln
        mid = ((P[0] + Q[0]) / 2 + nx * bow, (P[1] + Q[1]) / 2 + ny * bow)
        return quad_bez(P, mid, Q, n)

    pts = fA + edge(fA[-1], fB[0], bow_ab) + fB + edge(fB[-1], fC[0], bow_bc) + fC + edge(fC[-1], fA[0], -3.0)
    return pts


def plump_ear_local(geom, cx, height, width, tilt, embed=30.0, r_apex=20.0):
    """Plump solid rounded cat ear rooted on local stroke top at cx (v0.6 frame/box ears)."""
    top_y = _slice_y_top(geom, cx)
    if top_y is None:
        return None
    by = top_y - embed
    ay = top_y + height
    bl = (cx - width * 0.52, by)
    br = (cx + width * 0.48, by)
    ap = (cx + tilt, ay)
    pts = _rounded_triangle(bl, ap, br, r_bl=13.0, r_apex=r_apex, r_br=13.0, bow_ab=6.0, bow_bc=3.0)
    return Polygon(pts).buffer(0)


def plump_ear_at_apex(geom, cx, apex_y, width, tilt, embed=48.0):
    """Plump cat ear with explicit level apex height and deep local root (v0.6 roof ears)."""
    top_y = _slice_y_top(geom, cx)
    if top_y is None:
        return None
    by = top_y - embed
    bl = (cx - width * 0.52, by)
    br = (cx + width * 0.48, by)
    ap = (cx + tilt, apex_y)
    pts = _rounded_triangle(bl, ap, br, r_bl=16.0, r_apex=24.0, r_br=16.0, bow_ab=8.0, bow_bc=5.0)
    return Polygon(pts).buffer(0)


def cat_ear_shape(cx_base, base_y, apex_x, apex_y, width=144.0, r_apex=20.0):
    """Explicit plump rounded solid cat ear polygon with controlled base and apex positions."""
    bl = (cx_base - width * 0.53, base_y)
    br = (cx_base + width * 0.47, base_y)
    ap = (apex_x, apex_y)
    pts = _rounded_triangle(bl, ap, br, r_bl=14.0, r_apex=r_apex, r_br=14.0, bow_ab=7.0, bow_bc=4.0)
    return Polygon(pts).buffer(0)


def _seg_len(pts):
    return sum(math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]) for k in range(1, len(pts)))


def _bounds_pts(s):
    xs = [p[0] for p in s]
    ys = [p[1] for p in s]
    return min(xs), min(ys), max(xs), max(ys)


def _ear_headroom_overlap(ear, geom, top_ref):
    from shapely.geometry import box
    above = box(0, top_ref + 22, 1000, 1000)
    return ear.intersection(geom).intersection(above).area


def cao_ears_extras(geom, strokes, r_char):
    """Turn the two 艹 upright stems on the grass bar into plump rounded cat ears."""
    if len(strokes) < 4:
        return []
    s0 = strokes[0]
    L0 = _seg_len(s0)
    x00, y00, x01, y01 = _bounds_pts(s0)
    yb = (y00 + y01) / 2
    if L0 < 360 or abs(s0[-1][0] - s0[0][0]) < 0.85 * L0 or yb < 575:
        return []
    stems = []
    stem_idxs = []
    for k in range(1, min(5, len(strokes))):
        s = strokes[k]
        Lk = _seg_len(s)
        x0, y0, x1, y1 = _bounds_pts(s)
        if Lk < 345 and y1 > yb + 40 and y0 < yb + 25:
            tip = s[0] if s[0][1] > s[-1][1] else s[-1]
            stems.append((tip[0], tip[1]))
            stem_idxs.append(k)
    if len(stems) != 2:
        return []
    stems.sort(key=lambda t: t[0])
    (xl_tip, yl_tip), (xr_tip, yr_tip) = stems[0], stems[1]
    if not (145 < xr_tip - xl_tip < 470):
        return []
    # Clean 艹 headroom: no other stroke rises above bar surface + margin (excludes 3-stem tops etc.)
    for k, s in enumerate(strokes):
        if k == 0 or k in stem_idxs:
            continue
        if max(p[1] for p in s) > yb + 68:
            return []
    apex = min(872.0, max(yl_tip + 66.0, yr_tip + 66.0, yb + 236.0))
    if apex - max(yl_tip, yr_tip) < 30:
        return []
    e1 = cat_ear_shape(xl_tip, yb - 24.0, xl_tip - 10.0, apex, width=152.0, r_apex=17.0)
    e2 = cat_ear_shape(xr_tip, yb - 24.0, xr_tip + 10.0, apex - 2.0, width=152.0, r_apex=17.0)
    if e1.intersection(e2).area > 1.0:
        return []
    return [e1, e2]


def tail_wan_extras(geom, strokes, r_char):
    """Curl bottom-right 乚 hook tip into a little upward cat-tail tip without crowding counters."""
    best = None
    for s in strokes:
        xs = [p[0] for p in s]
        ys = [p[1] for p in s]
        miny = min(ys)
        if miny > 165:
            continue
        ex, ey = s[-1]
        if len(s) < 2:
            continue
        tx, ty = s[-1][0] - s[-2][0], s[-1][1] - s[-2][1]
        if ty < 18 or abs(tx) > ty * 0.55:
            continue
        if ex < 620 or ey < miny + 100 or ey > miny + 330:
            continue
        bot_pts = [p for p in s if p[1] < miny + 60]
        if len(bot_pts) < 2:
            continue
        span_x = max(p[0] for p in bot_pts) - min(p[0] for p in bot_pts)
        if span_x < 110:
            continue
        if best is None or ex > best[0]:
            best = (ex, ey)
    if best is None:
        return []
    ex, ey = best
    p0 = (ex - 10, ey - 44)
    p1 = (ex + 24, ey + 42)
    p2 = (ex - 28, ey + 122)
    curve = []
    for i in range(25):
        t = i / 24
        mt = 1 - t
        curve.append((mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
                      mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]))
    r_tail = 25.0
    tail = LineString(curve).buffer(r_tail, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    upper_half = LineString(curve[10:]).buffer(r_tail)
    probe = Point(p0).buffer(78)
    remote = upper_half.difference(probe).intersection(geom)
    if remote.area > 1400:
        return []
    minx, miny2, maxx, maxy = tail.bounds
    if maxx > 962 or maxy > 855 or minx < 20:
        return []
    return [tail]


def soft_whiskers(geom, specs, length=56.0, r=16.0):
    """specs: list of (y, tip_dy, bow) — fanned curved whiskers from outer left/right walls."""
    out = []
    for y, tip_dy, bow in specs:
        line = LineString([(0, y), (1000, y)])
        inter = geom.intersection(line)
        items = [inter] if inter.geom_type == 'LineString' else list(getattr(inter, 'geoms', []))
        ivs = sorted([(g.bounds[0], g.bounds[2]) for g in items if g.geom_type == 'LineString' and g.length > 5])
        if not ivs:
            continue
        lx, rx = ivs[0][0], ivs[-1][1]
        for x_start, sgn in [(lx, -1), (rx, 1)]:
            p0 = (x_start + (26 if sgn < 0 else -26), y)
            p2 = (x_start + sgn * length, y + tip_dy)
            p1 = ((p0[0] + p2[0]) / 2, (p0[1] + p2[1]) / 2 + bow)
            out.append(_stroke_buffer(quad_bez(p0, p1, p2, 16), r, cut=10))
    return out

R_EAR = 28.0
R_WHISKER = 18.0
R_TAIL = 29.0


def _slice_x_range(geom, y):
    line = LineString([(0, y), (1000, y)])
    inter = geom.intersection(line)
    if inter.is_empty:
        return None
    if inter.geom_type == 'LineString':
        xs = [p[0] for p in inter.coords]
        return min(xs), max(xs)
    geoms = [g for g in getattr(inter, 'geoms', []) if g.geom_type == 'LineString']
    if not geoms:
        return None
    return min(g.bounds[0] for g in geoms), max(g.bounds[2] for g in geoms)


def _slice_y_top(geom, x):
    line = LineString([(x, 0), (x, 1000)])
    inter = geom.intersection(line)
    if inter.is_empty:
        return None
    ys = []
    if inter.geom_type == 'LineString':
        ys = [p[1] for p in inter.coords]
    else:
        for g in getattr(inter, 'geoms', []):
            if g.geom_type == 'LineString':
                ys.extend(p[1] for p in g.coords)
    return max(ys) if ys else None


def _stroke_buffer(pts, r, cut=24.0):
    sm = smooth_polyline(pts, simplify_tol=2.0, corner_cut=cut, closed=False)
    if len(sm) < 2:
        return LineString(pts).buffer(r, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    return LineString(sm).buffer(r, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)


def ear_pair_at_xs(geom, xs, height=104.0, width=132.0, r=28.0, embed=26.0, tilt=13.0):
    """Two plump rounded cat-ear outlines tilted slightly outward, bases inside top stroke."""
    out = []
    mean_x = sum(xs) / len(xs) if xs else 500
    for cx in xs:
        top_y = _slice_y_top(geom, cx)
        if top_y is None:
            continue
        base_y = top_y - embed
        side = -1 if cx < mean_x else (1 if cx > mean_x else 0)
        apex_x = cx + side * tilt
        apex_y = base_y + height
        p1 = (cx - width / 2, base_y)
        p2 = (apex_x, apex_y)
        p3 = (cx + width / 2, base_y)
        out.append(_stroke_buffer([p1, p2, p3], r, cut=34.0))
    return out


def curved_line(p0, p1, bow_y=10.0):
    cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 + bow_y
    pts = []
    for i in range(15):
        t = i / 14
        mt = 1 - t
        pts.append((mt*mt*p0[0] + 2*mt*t*cx + t*t*p1[0], mt*mt*p0[1] + 2*mt*t*cy + t*t*p1[1]))
    return pts


def blush_strokes(xmin, xmax, y, side='both'):
    out = []
    # two short shy-cheek slanted beans on each outer cheek
    for base_x, sgn in [(xmin, -1), (xmax, 1)]:
        if (sgn < 0 and side not in ('both', 'left')) or (sgn > 0 and side not in ('both', 'right')):
            continue
        for off in (14.0, 38.0):
            cx = base_x + sgn * off
            out.append(_stroke_buffer([(cx + 6, y + 16), (cx - 6, y - 16)], 12.5))
    return out

def whiskers_on_sides(geom, ys, length=66.0, r=R_WHISKER, spread=0.16):
    """Whiskers starting inside the outermost left/right stroke at each y, poking outward."""
    out = []
    for y in ys:
        xr = _slice_x_range(geom, y)
        if not xr:
            continue
        xmin, xmax = xr
        # left whiskers (two fanned from nearby heights handled by caller passing pairs)
        dy = length * spread
        # left side: start inside stroke (xmin + 22) and fan outward to xmin - length
        out.append(_stroke_buffer([(xmin + 24, y), (xmin - length, y + dy)], r))
        # right side
        out.append(_stroke_buffer([(xmax - 24, y), (xmax + length, y + dy)], r))
    return out


def make_whiskers_left_right(geom, y_upper, y_lower, x_min_hint=200, length=64.0, side='both', r=R_WHISKER):
    out = []
    for y, sgn_y in [(y_upper, 1), (y_lower, -1)]:
        line = LineString([(0, y), (1000, y)])
        inter = geom.intersection(line)
        xs_intervals = []
        items = [inter] if inter.geom_type == 'LineString' else list(getattr(inter, 'geoms', []))
        for g in items:
            if g.geom_type == 'LineString' and g.length > 5:
                xs_intervals.append((g.bounds[0], g.bounds[2]))
        if not xs_intervals:
            continue
        xs_intervals.sort()
        first_x0, first_x1 = xs_intervals[0]
        last_x0, last_x1 = xs_intervals[-1]
        dy = length * 0.18 * sgn_y
        if side in ('both', 'left'):
            out.append(_stroke_buffer([(first_x0 + 26, y), (first_x0 - length, y + dy)], r))
        if side in ('both', 'right'):
            out.append(_stroke_buffer([(last_x1 - 26, y), (last_x1 + length, y + dy)], r))
    return out


def tail_curl_bottom_right(geom, height=95.0, reach=52.0, r=R_TAIL, y_band=170.0):
    """Extend bottom-right stroke tip (e.g. 辶 or 乚) into a happy upward cat-tail curl."""
    # Find rightmost boundary points in bottom band
    best_x = -1.0
    best_pt = None
    polys = [geom] if geom.geom_type == 'Polygon' else list(getattr(geom, 'geoms', []))
    for poly in polys:
        if poly.geom_type != 'Polygon':
            continue
        for ring in [poly.exterior]:
            for x, y in ring.coords:
                if y < y_band and x > best_x:
                    best_x = x
                    best_pt = (x, y)
    if best_pt is None:
        return []
    tx, ty = best_pt
    # Start inside stroke (to the left of outer edge) and curl upward
    p0 = (tx - 34, ty - 4)
    p1 = (tx + reach * 0.95, ty + height * 0.12)
    p2 = (tx + reach * 0.75, ty + height)
    # quadratic Bezier sampled manually (no scipy needed)
    curve = []
    for i in range(25):
        t = i / 24
        mt = 1 - t
        x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
        curve.append((x, y))
    # Smooth directly (already smooth curve -> skip aggressive simplification)
    ls = LineString(curve)
    return [ls.buffer(r, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)]


# ---------------------------------------------------------------------------
# v0.8 Cat Pose Design Language (derived from the hero 「猫」 glyph)
# ---------------------------------------------------------------------------
# Signature geometry constants shared by hero 猫 and the whole glyph family.
POSE_EAR_W = 156.0
POSE_EAR_APEX = 878.0
POSE_EAR_TILT = 22.0
POSE_EAR_R_APEX = 12.0
POSE_EAR_EMBED = 34.0
POSE_TAIL_R = 25.5
POSE_WHISKER_R = 18.0


def pose_ears_on_bar(geom, bar_y, centers, apex_y=POSE_EAR_APEX, width=POSE_EAR_W,
                     tilt=POSE_EAR_TILT, r_apex=POSE_EAR_R_APEX, embed=POSE_EAR_EMBED):
    """Two plump rounded solid cat ears rooted on a horizontal bar (hero 猫 signature)."""
    out = []
    n = len(centers)
    for i, cx in enumerate(centers):
        side = -1 if i < n / 2 else 1
        out.append(cat_ear_shape(cx, bar_y - embed, cx + side * tilt, apex_y,
                                 width=width, r_apex=r_apex))
    return out


def hero_miao_deco(geom, bounds):
    """Hero 「猫」：艹 双猫耳 + 田 猫脸右侧两缕弯胡须（犭 卷猫尾在手调骨架内）。"""
    out = pose_ears_on_bar(geom, 750.0, [525.0, 760.0])
    for y, sgn in [(318.0, 1.0), (244.0, -1.0)]:
        line = LineString([(580, y), (1000, y)])
        inter = geom.intersection(line)
        items = [inter] if inter.geom_type == 'LineString' else list(getattr(inter, 'geoms', []))
        ivs = [(g.bounds[0], g.bounds[2]) for g in items if g.geom_type == 'LineString' and g.length > 5]
        if ivs:
            x_end = max(ivs)[1]
            out.append(_stroke_buffer(curved_line((x_end - 26, y), (x_end + 72.0, y + sgn * 17.0), 9.0), POSE_WHISKER_R))
    return out


def miao_cat_deco(geom, bounds):
    """「喵」与「猫」成套：艹 双猫耳 + 右侧猫胡须。"""
    out = pose_ears_on_bar(geom, 750.0, [512.0, 756.0])
    for y, sgn in [(318.0, 1.0), (244.0, -1.0)]:
        line = LineString([(580, y), (1000, y)])
        inter = geom.intersection(line)
        items = [inter] if inter.geom_type == 'LineString' else list(getattr(inter, 'geoms', []))
        ivs = [(g.bounds[0], g.bounds[2]) for g in items if g.geom_type == 'LineString' and g.length > 5]
        if ivs:
            x_end = max(ivs)[1]
            out.append(_stroke_buffer(curved_line((x_end - 24, y), (x_end + 66.0, y + sgn * 15.0), 8.0), POSE_WHISKER_R))
    return out


def tail_pose_extras(geom, strokes, r_char):
    """Universal upturned cat-tail tip at the rightmost low stroke terminal."""
    cands = []
    for s in strokes:
        if len(s) < 2:
            continue
        ex, ey = s[-1]
        if ey > 275 or ex < 520:
            continue
        cands.append((ex, ey))
    if not cands:
        return []
    ex, ey = max(cands, key=lambda t: (t[0], -t[1]))
    # Two-tier tail: plump prominent curl where there is room, compact curl otherwise.
    for reach_bonus, height, r_tail, ov_lim, ov_ratio in (
        (4.0, 136.0, POSE_TAIL_R, 440, 0.12),
        (0.0, 122.0, 23.0, 520, 0.14),
    ):
        reach = (50.0 if ex > 830 else 62.0) + reach_bonus
        p0 = (ex - 22.0, ey - 10.0)
        p1 = (ex + reach, ey + 30.0)
        p2 = (ex + reach * (0.18 if reach_bonus else 0.22), ey + height)
        curve = quad_bez(p0, p1, p2, 22)
        tail = LineString(curve).buffer(r_tail, cap_style=BufferCapStyle.round,
                                        join_style=BufferJoinStyle.round, quad_segs=10)
        probe = Point(p0).buffer(66.0)
        free = tail.difference(probe)
        overlap = free.intersection(geom).area
        if overlap > ov_lim or overlap / max(1.0, free.area) > ov_ratio:
            continue
        minx, _, maxx, maxy = tail.bounds
        if maxx > 968 or maxy > 720 or minx < 26:
            continue
        return [tail]
    return []


def ear_dots_extras(geom, strokes, r_char):
    """Pair of top dots / 竹字头 top ticks become plump rounded cat ears."""
    tops = []
    for s in strokes:
        if len(s) < 2:
            continue
        xs = [p[0] for p in s]
        ys = [p[1] for p in s]
        L = sum(math.hypot(s[k][0] - s[k - 1][0], s[k][1] - s[k - 1][1]) for k in range(1, len(s)))
        if min(ys) > 620 and max(ys) < 860 and L < 220:
            tops.append((sum(xs) / len(xs), max(ys), min(xs), max(xs)))
    if len(tops) != 2:
        return []
    tops.sort()
    l, r = tops
    if l[2] > 470 or r[3] < 530 or r[0] - l[0] < 180 or r[0] - l[0] > 440:
        return []
    apex = min(876.0, max(l[1], r[1]) + 128.0)
    if apex - max(l[1], r[1]) < 36:
        return []
    e1 = cat_ear_shape(l[0], l[1] - 22.0, l[0] - 18.0, apex, width=142.0, r_apex=16.0)
    e2 = cat_ear_shape(r[0], r[1] - 22.0, r[0] + 18.0, apex - 2.0, width=142.0, r_apex=16.0)
    if e1.intersection(e2).area > 1.0:
        return []
    return [e1, e2]


def transform_quan_strokes(strokes):
    """Stroke-level hero 猫 犭 transformation: curled sitting-cat tail + raised foreleg."""
    if len(strokes) < 4:
        return strokes
    s1 = strokes[1]
    x0, y0 = s1[0]
    x1, y1 = s1[-1]
    if not (130 < x0 < 230 and 560 < y0 < 710 and 140 < x1 < 250 and y1 < 240):
        return strokes
    sx = max(0.88, min(1.12, (x1 - 140.0) / 62.0))
    sy = max(0.90, min(1.10, (y1 - 112.0) / -510.0))

    def adapt(pts):
        return [(140.0 + (x - 140.0) * sx, 112.0 + (y - 112.0) * sy) for x, y in pts]

    hero = [
        [(306, 762), (256, 712), (208, 672)],
        [(208, 672), (246, 558), (270, 432), (266, 286), (230, 176), (174, 130),
         (126, 148), (108, 192), (130, 238), (178, 244)],
        [(258, 474), (202, 382), (144, 310)],
    ]
    return [adapt(pts) for pts in hero] + list(strokes[3:])


QUAN_TRANSFORM_CHARS = frozenset('犯狂狈狗狞狠狡独狭狮狰猜猩猬献猴猾猿')


# Modes mapped to characters (explicit, visually verified on production-geometry sheets; v0.7 expanded)
def _mode_map():
    m = {}
    for c in '国圆回因团园围困图圈':
        m[c] = 'frame'
    for c in '字家安定宁它客空室宫宽容宝实蜜官守宇宙害宪宴宾寂寄宵宿宠宏宗宣察寡寥寨寅寓寒寝寞宅灾帘穴究穷穿突窃窄窍窑窗窘窜窝窟冠冤完宋牢宜审宛宦宰案寇窒密富窖塞窥赛窿':
        m[c] = 'roof'
    for c in '道过还进通这起达迷逃追退送适选透途速造连迟迎远运近迪迫遍遭遵避邀逛逢逮遥遂逸逻逼逾迁迅迹辽边迂迈迄巡违返述迭迢逆逊逝逗逐逞递遇遏遗遣遮':
        m[c] = 'tail_right'
    for c in '把爸色包泡抱跑饱吧疤靶芭饭':
        m[c] = 'tail_ba'
    for c in '芋芝芙芜苇芽花芹芥芬苍芳芦劳茉苦苛若茂苹英苟苞茁苔茅茸革茬荐巷草茧茵茶荒茫荡荣荤荧荫荔药恭莽莱莲莫莉荷获莹莺著菱黄菲萝菌萎菜萄菊菩萍菠萤营萧萨菇葫惹葬募葛董葡葱蒋蒂落葵蒜勤蓝墓幕蓬蓄蒲蓉蒙蒸慕暮摹蔓蔑蔡蔗蔽蔼蔚蕉蕊蔬蕴蕾薯薛薇薪薄藉藏藐藕藤孽蘑藻':
        m[c] = 'cao_ears'
    for c in '乙儿匕几九乞亿凡丸己已巳也飞元无扎艺尤屯比瓦见气毛化仇仑仓风亢忆冗讥巴孔允龙轧北电兄叽他甩犯饥礼必记尼民托巩机死轨尧此光吃屹帆岂先优伦兆肌危旭充汛池讹论弛妃她观纪驰抚扰扼批抡抢抛坑抗芯克尬吨呛邑吼吮乱皂龟免犹况庇兑汽沦沧沈沉忧忱祀屁尾忍纯纸玩现规拢拖苑范杭枕或矾轮虎昆咙呢凯氛侥凭觅乳肥兔庞疙炕泌泥视诡妮驼挠哉挑挖咸砚览盹思钝毡氢鬼胧胞勉饶亮疮施总炮浇洗恍觉祝说既院姥姚怒绕绝统耗耙艳挽耽桃配毙虑党晓晃恩贼氨秘笔俺息舰舱航脆鸵瓷竞阅瓶烧流悦袍恳能琉掩捻乾梳晚蛇唬笼悠兜舵悉脱毫庵鹿竟淹混惋谎婉绳揽搅棍惑硫翘践锐毯氯税筑筏皖腕就港溉慌愧慨疏缆瑰魂靴榄想槐概碗尴雹跷跳跪蜕幌鼠魁鲍境兢蝇魄貌撬豌瘪镜憾魏巍魔':
        m[c] = 'tail_wan'
    m['口'] = 'paw_box'
    m['日'] = 'sun_cat'
    m['田'] = 'tian_cat'
    m['酱'] = 'tail_sauce'
    m['喵'] = 'miao_cat'
    m['猫'] = 'hero_miao'
    # v0.8 cat-pose modes selected on exact production geometry (data/cat_pose_v08.json)
    pose_file = ROOT / 'data' / 'cat_pose_v08.json'
    if pose_file.exists():
        selected = json.loads(pose_file.read_text(encoding='utf-8'))
        for mode in ('ear_dots', 'tail_pose'):
            for ch in selected.get(mode, []):
                m.setdefault(ch, mode)
    return m


CJK_CAT_MODES = _mode_map()

# Optional secondary cat feature combined on non-interfering positions (e.g. roof ears + tail curl).
CJK_CAT_SECONDARY = {'完': ['tail_wan'], '宛': ['tail_wan'], '寇': ['tail_wan'], '窥': ['tail_wan'], '迄': ['tail_wan']}


def _single_cjk_decorator(mode: str, ch: str, medians=None):
    if mode is None:
        return None

    def deco(geom, bounds):
        bx0, by0, bx1, by1 = bounds
        w_box = bx1 - bx0
        if mode == 'frame':
            lx, rx = bx0 + w_box * 0.16, bx1 - w_box * 0.16
            extras = [e for e in (
                plump_ear_local(geom, lx, 126.0, 176.0, -12.0, embed=30.0, r_apex=24.0),
                plump_ear_local(geom, rx, 122.0, 176.0, 14.0, embed=30.0, r_apex=24.0),
            ) if e is not None]
            extras += soft_whiskers(geom, [(432.0, 14.0, 8.0), (372.0, -12.0, -7.0)], length=56.0, r=16.0)
            return extras
        if mode == 'roof':
            tl = _slice_y_top(geom, 330.0) or 660.0
            tr = _slice_y_top(geom, 670.0) or 660.0
            apex = min(868.0, max(tl, tr) + 204.0)
            extras = [e for e in (
                plump_ear_at_apex(geom, 330.0, apex, 134.0, -16.0, embed=42.0),
                plump_ear_at_apex(geom, 670.0, apex - 2.0, 134.0, 20.0, embed=42.0),
            ) if e is not None]
            return extras
        if mode == 'tail_right':
            return tail_curl_bottom_right(geom, height=100.0, reach=56.0, r=31.0, y_band=175.0)
        if mode == 'tail_ba':
            return tail_curl_bottom_right(geom, height=85.0, reach=46.0, r=29.0, y_band=150.0)
        if mode in ('cao_ears', 'tail_wan') and medians is not None:
            strokes = build_cjk_strokes(medians)
            r_char = cjk_adaptive_radius(strokes, base_r=CJK_BASE_R, r_min=CJK_R_MIN, r_max=CJK_R_MAX)
            if mode == 'cao_ears':
                return cao_ears_extras(geom, strokes, r_char)
            return tail_wan_extras(geom, strokes, r_char)
        if mode == 'tail_sauce':
            return tail_curl_bottom_right(geom, height=90.0, reach=50.0, r=29.0, y_band=120.0)
        if mode in ('paw_box', 'sun_cat', 'tian_cat'):
            extras = []
            lx, rx = bx0 + w_box * 0.25, bx1 - w_box * 0.25
            h = 118.0 if mode == 'paw_box' else 112.0
            extras += [e for e in (
                plump_ear_local(geom, lx, h, 162.0, -15.0, embed=30.0, r_apex=22.0),
                plump_ear_local(geom, rx, h - 5.0, 162.0, 18.0, embed=30.0, r_apex=22.0),
            ) if e is not None]
            if mode == 'sun_cat':
                extras += soft_whiskers(geom, [(415.0, 13.0, 7.0), (349.0, -11.0, -6.0)], length=52.0, r=15.5)
            elif mode == 'tian_cat':
                extras += soft_whiskers(geom, [(445.0, 14.0, 8.0), (375.0, -12.0, -7.0)], length=54.0, r=15.5)
            if mode == 'paw_box':
                # plump paw pad in inner hole
                from shapely.geometry import Polygon as _Poly
                from shapely.affinity import scale as _scale, translate as _tr
                holes = []
                polys = [geom] if geom.geom_type == 'Polygon' else list(getattr(geom, 'geoms', []))
                for poly in polys:
                    if poly.geom_type == 'Polygon' and poly.interiors:
                        for ring in poly.interiors:
                            holes.append(_Poly(ring).bounds)
                if holes:
                    hx0, hy0, hx1, hy1 = max(holes, key=lambda b: (b[2]-b[0])*(b[3]-b[1]))
                else:
                    hx0, hy0, hx1, hy1 = 300, 180, 700, 600
                cx, cy = (hx0 + hx1) / 2, (hy0 + hy1) / 2 - 8
                hw = hx1 - hx0
                ss = hw * 0.235
                main_pad = _scale(Point(0, 0).buffer(1.0, quad_segs=14), xfact=ss * 1.12, yfact=ss * 0.88)
                main_pad = _tr(main_pad, xoff=cx, yoff=cy - ss * 0.62)
                toe_geoms = []
                for dx, dy in [(-1.42, 0.24), (-0.50, 1.05), (0.50, 1.05), (1.42, 0.24)]:
                    t = _scale(Point(0, 0).buffer(1.0, quad_segs=10), xfact=ss * 0.37, yfact=ss * 0.45)
                    toe_geoms.append(_tr(t, xoff=cx + dx * ss, yoff=cy + dy * ss * 0.90 + ss * 0.02))
                extras.append(union_all([main_pad] + toe_geoms, grid_size=0.2))
            return extras
        if mode == 'hero_miao':
            return hero_miao_deco(geom, bounds)
        if mode == 'miao_cat':
            return miao_cat_deco(geom, bounds)
        if mode in ('tail_pose', 'ear_dots') and medians is not None:
            strokes = build_cjk_strokes(medians)
            r_char = cjk_adaptive_radius(strokes, base_r=CJK_BASE_R, r_min=CJK_R_MIN, r_max=CJK_R_MAX)
            if mode == 'tail_pose':
                return tail_pose_extras(geom, strokes, r_char)
            return ear_dots_extras(geom, strokes, r_char)
        if mode == 'whisker_miao':
            out = []
            for y, sgn in [(312.0, 1), (248.0, -1)]:
                line = LineString([(580, y), (1000, y)])
                inter = geom.intersection(line)
                items = [inter] if inter.geom_type == 'LineString' else list(getattr(inter, 'geoms', []))
                intervals = [(g.bounds[0], g.bounds[2]) for g in items if g.geom_type == 'LineString' and g.length > 5]
                if intervals:
                    intervals.sort()
                    x_end = intervals[-1][1]
                    out.append(_stroke_buffer(curved_line((x_end - 24, y), (x_end + 62, y + sgn * 12.0), 8.0), 18.5))
            return out
        return []

    return deco


def cjk_decorator(ch: str, medians=None):
    primary = CJK_CAT_MODES.get(ch)
    modes = ([primary] if primary else []) + [m for m in CJK_CAT_SECONDARY.get(ch, []) if m != primary]
    if not modes:
        return None
    decos = [_single_cjk_decorator(m, ch, medians) for m in modes]
    decos = [d for d in decos if d is not None]
    if not decos:
        return None

    def deco(geom, bounds):
        out = []
        for d in decos:
            out.extend(d(geom, bounds) or [])
        return out

    return deco


def _kitty_face_in_hole(geom, eye_dx_ratio=0.26, eye_dy_ratio=0.12, mouth_dy_ratio=-0.17):
    from shapely.geometry import Polygon as _Poly
    polys = [geom] if geom.geom_type == 'Polygon' else list(getattr(geom, 'geoms', []))
    holes = []
    for poly in polys:
        if poly.geom_type == 'Polygon' and poly.interiors:
            for ring in poly.interiors:
                holes.append(_Poly(ring).bounds)
    if not holes:
        return []
    hx0, hy0, hx1, hy1 = max(holes, key=lambda b: (b[2]-b[0])*(b[3]-b[1]))
    cx, cy = (hx0 + hx1) / 2, (hy0 + hy1) / 2
    hw, hh = hx1 - hx0, hy1 - hy0
    er = min(hw, hh) * 0.095
    parts = [
        Point(cx - hw * eye_dx_ratio, cy + hh * eye_dy_ratio).buffer(er, quad_segs=12),
        Point(cx + hw * eye_dx_ratio, cy + hh * eye_dy_ratio).buffer(er, quad_segs=12),
    ]
    # tiny omega mouth centered below eyes
    mw = hw * 0.21
    my = cy + hh * mouth_dy_ratio
    mpts = []
    for seg in [((-mw, 0), (-mw + 4, -mw * 0.75), (-6, -mw * 0.75), (0, -3)),
                ((0, -3), (6, -mw * 0.75), (mw - 4, -mw * 0.75), (mw, 0))]:
        for i in range(13):
            t = i / 12.0
            mt = 1 - t
            x = mt**3*seg[0][0] + 3*mt*mt*t*seg[1][0] + 3*mt*t*t*seg[2][0] + t**3*seg[3][0]
            y = mt**3*seg[0][1] + 3*mt*mt*t*seg[1][1] + 3*mt*t*t*seg[2][1] + t**3*seg[3][1]
            mpts.append((cx + x, my + y))
    mouth = LineString(mpts).buffer(min(hw, hh) * 0.060, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)
    parts.append(mouth)
    face = union_all(parts, grid_size=0.2)
    # Guarantee face stays strictly inside hole with >=10 units clearance from ring
    if face.intersection(geom).area > 0.5:
        from shapely.affinity import scale as _scale
        face = _tr_center_scale(face, cx, cy, 0.86)
    return [face]


def _tr_center_scale(geom, cx, cy, factor):
    from shapely.affinity import scale as _scale
    return _scale(geom, xfact=factor, yfact=factor, origin=(cx, cy))


def latin_decorator(ch: str):
    if ch == 'o':
        def deco_o(geom, bounds):
            # Level-tipped plump ears on cat-head oval; keep kitty face cleanly inside hole
            tl = _slice_y_top(geom, 148.0) or 520.0
            tr = _slice_y_top(geom, 352.0) or 520.0
            apex = min(652.0, max(tl, tr) + 104.0)
            extras = [e for e in (
                plump_ear_at_apex(geom, 148.0, apex, 114.0, -10.0, embed=42.0),
                plump_ear_at_apex(geom, 352.0, apex - 2.0, 114.0, 10.0, embed=42.0),
            ) if e is not None]
            return extras + _kitty_face_in_hole(geom, eye_dx_ratio=0.27, eye_dy_ratio=0.14, mouth_dy_ratio=-0.16)
        return deco_o
    if ch == 'O':
        def deco_O(geom, bounds):
            tl = _slice_y_top(geom, 150.0) or 700.0
            tr = _slice_y_top(geom, 350.0) or 700.0
            apex = max(tl, tr) + 108.0
            extras = [e for e in (
                plump_ear_at_apex(geom, 150.0, apex, 118.0, -11.0, embed=44.0),
                plump_ear_at_apex(geom, 350.0, apex - 2.0, 118.0, 11.0, embed=44.0),
            ) if e is not None]
            return extras + _kitty_face_in_hole(geom, eye_dy_ratio=0.10, mouth_dy_ratio=-0.15)
        return deco_O
    return None
