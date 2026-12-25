"""Cat Mono original rounded-monoline brush engine.

Takes centerline polylines, applies noise cleanup, soft corner rounding,
rounded-cap / round-join stroke expansion and geometric union. No source font
outlines are copied — all contours are newly synthesized from skeleton paths.
"""
from __future__ import annotations

import math

from pathlib import Path
sys_deps = str(Path(__file__).resolve().parent.parent / '.deps')
import sys
if sys_deps not in sys.path:
    sys.path.insert(0, sys_deps)

from shapely import BufferCapStyle, BufferJoinStyle, Polygon, MultiPolygon, union_all
from shapely.geometry import LineString, Point
from shapely.geometry.polygon import orient


def dedupe(pts, min_dist=7.0):
    out = []
    for p in pts:
        x, y = float(p[0]), float(p[1])
        if not out or math.hypot(x - out[-1][0], y - out[-1][1]) >= min_dist:
            out.append((x, y))
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < min_dist:
        out[-1] = out[0]
    return out


def resample(pts, step=7.0, closed=False):
    if len(pts) < 2:
        return pts
    work = list(pts)
    if closed and math.hypot(work[0][0] - work[-1][0], work[0][1] - work[-1][1]) > 0.1:
        work.append(work[0])
    cum = [0.0]
    for i in range(1, len(work)):
        seg = math.hypot(work[i][0] - work[i - 1][0], work[i][1] - work[i - 1][1])
        cum.append(cum[-1] + seg)
    total = cum[-1]
    if total < 1e-3:
        return [work[0]]
    n = max(2, int(round(total / step)))
    out = []
    j = 0
    for k in range(n + (0 if closed else 1)):
        target = total * k / n
        while j < len(cum) - 2 and cum[j + 1] < target:
            j += 1
        span = max(1e-6, cum[j + 1] - cum[j])
        t = (target - cum[j]) / span
        t = max(0.0, min(1.0, t))
        x = work[j][0] + (work[j + 1][0] - work[j][0]) * t
        y = work[j][1] + (work[j + 1][1] - work[j][1]) * t
        out.append((x, y))
    if closed:
        out.append(out[0])
    return out


def smooth_polyline(pts, simplify_tol=8.0, corner_cut=38.0, closed=False):
    pts = dedupe(pts, min_dist=6.5)
    # Strip duplicate closing vertex so modular neighbors (idx-1)%n / (idx+1)%n are distinct
    is_closed_input = closed or (len(pts) >= 4 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 9.0)
    if is_closed_input and len(pts) >= 4 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 9.0:
        pts = pts[:-1]
    if len(pts) < 3:
        return pts
    is_closed = closed or math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 9.0
    try:
        ls = LineString(pts).simplify(simplify_tol, preserve_topology=False)
        coords = [(float(x), float(y)) for x, y in ls.coords]
        if len(coords) >= 3:
            pts = dedupe(coords, min_dist=5.0)
    except Exception:
        pass

    # Re-dedupe after Douglas-Peucker simplification; keep closed ring without duplicate tail
    pts = dedupe(pts, min_dist=5.0)
    if is_closed and len(pts) > 3 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 9.0:
        pts = pts[:-1]
    n = len(pts)
    if n < 3:
        return pts

    out = []
    count = n if is_closed else n - 1
    if not is_closed:
        out.append(pts[0])
    for i in range(count):
        idx = i % n
        B = pts[idx]
        A = pts[(idx - 1) % n] if (is_closed or i > 0) else pts[0]
        C = pts[(idx + 1) % n] if (is_closed or i + 1 < n) else pts[-1]
        ux, uy = A[0] - B[0], A[1] - B[1]
        vx, vy = C[0] - B[0], C[1] - B[1]
        la = math.hypot(ux, uy)
        lb = math.hypot(vx, vy)
        if la < 1e-3 or lb < 1e-3:
            continue
        ux, uy = ux / la, uy / la
        vx, vy = vx / lb, vy / lb
        cosang = max(-1.0, min(1.0, ux * vx + uy * vy))
        # u and v point from B back to A and C; straight line => cosang ≈ -1
        if cosang <= -0.985 and not is_closed:
            out.append(B)
            continue
        cut_limit = corner_cut
        if cosang > 0.45:
            # acute hook / sharp turn: keep cute compact rounded hook
            cut_limit = min(corner_cut * 0.34, 14.0)
        d = min(cut_limit, la * 0.38, lb * 0.38)
        p1 = (B[0] + ux * d, B[1] + uy * d)
        p2 = (B[0] + vx * d, B[1] + vy * d)
        steps = 10
        for s in range(steps + 1):
            t = s / steps
            mt = 1 - t
            x = mt * mt * p1[0] + 2 * mt * t * B[0] + t * t * p2[0]
            y = mt * mt * p1[1] + 2 * mt * t * B[1] + t * t * p2[1]
            out.append((x, y))
    if not is_closed:
        if math.hypot(out[-1][0] - pts[-1][0], out[-1][1] - pts[-1][1]) > 0.1:
            out.append(pts[-1])
    else:
        out.append(out[0])
    pts_r = resample(dedupe(out, min_dist=1.2), step=5.0, closed=is_closed)
    # Gentle smoothing of curve samples for buttery rounded arcs
    for _ in range(3):
        npts = len(pts_r)
        if npts < 5:
            break
        new_pts = list(pts_r)
        rng = range(1, npts - 1) if not is_closed else range(npts - 1)
        for i in rng:
            a = pts_r[(i - 1) % (npts - 1)] if is_closed else pts_r[i - 1]
            b = pts_r[i]
            c = pts_r[(i + 1) % (npts - 1)] if is_closed else pts_r[i + 1]
            new_pts[i] = (0.22 * a[0] + 0.56 * b[0] + 0.22 * c[0], 0.22 * a[1] + 0.56 * b[1] + 0.22 * c[1])
        pts_r = new_pts
    if is_closed and pts_r:
        pts_r[-1] = pts_r[0]
    return pts_r


def bean_dot(x1, y1, x2, y2, radius):
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    length = math.hypot(x2 - x1, y2 - y1)
    ang = math.atan2(y2 - y1, x2 - x1) if length > 4 else math.radians(45)
    a = length / 2 + radius * 0.90
    b = radius * 1.09
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    n_exp = 2.18
    for i in range(56):
        t = 2 * math.pi * i / 56
        ct, st = math.cos(t), math.sin(t)
        ex = math.copysign(abs(ct) ** (2 / n_exp), ct) * a
        ey = math.copysign(abs(st) ** (2 / n_exp), st) * b
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    return Polygon(pts).buffer(0)


def poly_to_clean_contours(geom, min_area=10.0):
    polys = []
    if geom.is_empty:
        return polys
    if isinstance(geom, Polygon):
        candidates = [geom]
    elif isinstance(geom, MultiPolygon):
        candidates = list(geom.geoms)
    else:
        candidates = [g for g in getattr(geom, 'geoms', []) if isinstance(g, Polygon)]
    for p in sorted(candidates, key=lambda q: q.area, reverse=True):
        if p.area < min_area:
            continue
        # Topology-preserving simplify removes hairpin scallops without self-intersection,
        # unlike naive collinear-point pruning which can bridge narrow channels.
        op = orient(p.simplify(1.6, preserve_topology=True), sign=-1.0)
        for ring in [op.exterior] + list(op.interiors):
            # Dedupe in float space with >=1.6 spacing BEFORE integer rounding so two
            # vertices can never round onto the same coordinate and create bowties.
            fclean = []
            for x, y in list(ring.coords)[:-1]:
                if not fclean or math.hypot(x - fclean[-1][0], y - fclean[-1][1]) >= 1.6:
                    fclean.append((x, y))
            if len(fclean) > 2 and math.hypot(fclean[0][0] - fclean[-1][0], fclean[0][1] - fclean[-1][1]) < 1.6:
                fclean.pop()
            clean = [(round(x), round(y)) for x, y in fclean]
            if len(clean) >= 3 and Polygon(clean).is_valid:
                polys.append(clean)
            else:
                # Repair rare self-crossing ring via GEOS polygonization at integer grid.
                rp = Polygon(clean) if len(clean) >= 3 else Polygon()
                fixed = rp.buffer(0) if not rp.is_empty else rp
                fpolys = [fixed] if isinstance(fixed, Polygon) else [g for g in getattr(fixed, 'geoms', []) if isinstance(g, Polygon)]
                for fp in fpolys:
                    fop = orient(fp.simplify(1.2, preserve_topology=True), sign=-1.0)
                    for sring in [fop.exterior] + list(fop.interiors):
                        sc = []
                        for x, y in list(sring.coords)[:-1]:
                            if not sc or math.hypot(x - sc[-1][0], y - sc[-1][1]) >= 1.6:
                                sc.append((x, y))
                        if len(sc) > 2 and math.hypot(sc[0][0] - sc[-1][0], sc[0][1] - sc[-1][1]) < 1.6:
                            sc.pop()
                        ic = [(round(x), round(y)) for x, y in sc]
                        if len(ic) >= 3 and Polygon(ic).is_valid and Polygon(ic).area >= min_area * 0.5:
                            polys.append(ic)
    return polys


def soft_stroke_buffer(ls, base_r, kind):
    """Variable-pressure monoline stroke sweep along a smoothed centerline.

    Widths stay gentle so small-size counters remain open (measured 28px QA).
    """
    L = ls.length
    if L < 1.0:
        return Point(ls.coords[0][0], ls.coords[0][1]).buffer(base_r, quad_segs=12)

    def rf(t):
        if kind == 'heng':
            return 0.97 + 0.04 * math.sin(math.pi * t) + 0.03 * t
        if kind == 'pie':
            return 1.05 - 0.19 * (t ** 1.5)
        if kind == 'na':
            return 0.91 + 0.17 * math.sin(math.pi * min(1.0, t * 1.12))
        return 1.0 + 0.022 * math.sin(2 * math.pi * t)

    n = max(6, int(L / 6.5))
    circles = []
    for i in range(n + 1):
        t = i / n
        p = ls.interpolate(t * L)
        circles.append(Point(p.x, p.y).buffer(base_r * rf(t), quad_segs=10))
    return union_all(circles, grid_size=0.2)


# v0.8.1 shared CJK brush parameters: plumper sparse/medium glyphs, dense stays crowding-limited.
CJK_BASE_R = 52.0
CJK_R_MIN = 30.0
CJK_R_MAX = 46.0


def cjk_adaptive_radius(strokes, base_r=40.0, r_min=30.0, r_max=39.0):
    """Choose one harmonious stroke radius for a whole CJK glyph from its crowding.

    Monoline rounded type stays legible in dense glyphs when adjacent parallel
    strokes keep an open white channel and box corners are not over-rounded.
    Uniform per-glyph radius avoids mismatched walls inside small boxes (口, 日).
    """
    n = len(strokes)
    segs_per, tans_per, endpoints = [], [], []
    total_len = 0.0
    for st in strokes:
        pts = st[2] if (isinstance(st[0], str) and st[0] == 'line_r') else st
        pts = [(float(p[0]), float(p[1])) for p in pts]
        if len(pts) < 2:
            segs_per.append([]); tans_per.append([]); endpoints.append(None)
            continue
        total_len += sum(math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1])
                         for k in range(1, len(pts)))
        endpoints.append((pts[0], pts[-1]))
        sg, tg = [], []
        for k in range(len(pts) - 1):
            dx, dy = pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]
            L = math.hypot(dx, dy)
            if L > 4:
                sg.append(LineString([pts[k], pts[k + 1]]))
                tg.append((dx / L, dy / L))
        segs_per.append(sg); tans_per.append(tg)

    # Junctions where different strokes share an endpoint are natural crossings;
    # exclude a small neighborhood around them so joints do not count as crowding.
    junc = {}
    for i in range(n):
        if not endpoints[i]:
            continue
        for j in range(i + 1, n):
            if not endpoints[j]:
                continue
            for a in endpoints[i]:
                for b in endpoints[j]:
                    if math.hypot(a[0] - b[0], a[1] - b[1]) < 55:
                        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                        junc.setdefault(i, []).append(mid)
                        junc.setdefault(j, []).append(mid)

    dists = []
    for i, st in enumerate(strokes):
        pts = st[2] if (isinstance(st[0], str) and st[0] == 'line_r') else st
        if len(pts) < 2 or not segs_per[i]:
            continue
        ls = LineString(pts)
        L = ls.length
        ns = max(4, int(L / 22))
        jp = junc.get(i, [])
        for k in range(ns + 1):
            s = L * k / ns
            p = ls.interpolate(s)
            if jp and any(math.hypot(p.x - jx, p.y - jy) < 82 for jx, jy in jp):
                continue
            p2 = ls.interpolate(min(L, s + 4))
            p1 = ls.interpolate(max(0.0, s - 4))
            tx, ty = p2.x - p1.x, p2.y - p1.y
            tl = math.hypot(tx, ty) or 1.0
            tx, ty = tx / tl, ty / tl
            best = 320.0
            for j in range(n):
                if j == i:
                    continue
                for seg, (ux, uy) in zip(segs_per[j], tans_per[j]):
                    if abs(tx * ux + ty * uy) < 0.80:
                        continue
                    d = p.distance(seg)
                    if d < best:
                        best = d
            dists.append(best)
    dists.sort()
    p18 = dists[int(len(dists) * 0.18)] if dists else 320.0
    p35 = dists[int(len(dists) * 0.35)] if dists else 320.0
    p_eff = 0.5 * p18 + 0.5 * p35
    r_sp = p_eff / 3.05
    # Length of centerlines acts as a stable global ink-load proxy.
    r_len = 45.5 - max(0.0, total_len - 2100.0) * (13.5 / 4700.0)
    r = min(base_r, r_max, r_len, max(r_sp, r_min + 0.4))
    if n >= 13:
        r -= min(1.8, (n - 12) * 0.22)
    return round(max(r_min, min(min(base_r, r_max), r)), 2)


def contours_from_strokes(strokes, base_r=36.0, simplify_tol=8.0, corner_cut=38.0,
                          seed=1, center_x=None, center_strength=0.85, decorator=None,
                          soft_pressure=False, bean_scale=1.02, return_geom=False):
    geoms = []
    for i, st in enumerate(strokes):
        if not st:
            continue
        r_var = base_r * (1.0 + 0.024 * math.sin(seed * 1.71 + i * 2.37))
        custom_r = None
        if isinstance(st[0], str) and st[0] == 'line_r':
            # ('line_r', radius, [(x, y), ...]) custom per-stroke radius (tone marks, rings)
            custom_r = float(st[1])
            pts = [(float(p[0]), float(p[1])) for p in st[2]]
        elif isinstance(st[0], str) and st[0] == 'dot':
            _, cx, cy, cr = st
            geoms.append(Point(cx, cy).buffer(cr, quad_segs=12))
            continue
        elif isinstance(st[0], str) and st[0] == 'fillpoly':
            # Solid polygon with softly rounded corners (stars, hearts, note heads)
            _, poly_pts = st
            r_pad = base_r * 0.42
            geoms.append(Polygon(poly_pts).buffer(0).buffer(
                r_pad, join_style=BufferJoinStyle.round, quad_segs=10))
            continue
        else:
            pts = [(float(p[0]), float(p[1])) for p in st]
        r_use = custom_r if custom_r is not None else r_var
        if len(pts) == 1:
            geoms.append(Point(pts[0][0], pts[0][1]).buffer(r_use, quad_segs=12))
            continue
        length = sum(math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]) for k in range(1, len(pts)))
        is_closed = math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 9.0
        if not is_closed and length < r_use * 2.2:
            geoms.append(bean_dot(pts[0][0], pts[0][1], pts[-1][0], pts[-1][1], r_use * bean_scale))
            continue
        sim_tol = min(simplify_tol, 5.5) if soft_pressure else simplify_tol
        sm = smooth_polyline(pts, simplify_tol=sim_tol, corner_cut=corner_cut, closed=is_closed)
        if len(sm) < 2:
            geoms.append(Point(pts[0][0], pts[0][1]).buffer(r_use, quad_segs=12))
            continue
        if soft_pressure and not is_closed and custom_r is None:
            for _ in range(2):
                sm = [sm[0]] + [(0.24 * sm[j - 1][0] + 0.52 * sm[j][0] + 0.24 * sm[j + 1][0],
                                 0.24 * sm[j - 1][1] + 0.52 * sm[j][1] + 0.24 * sm[j + 1][1])
                                for j in range(1, len(sm) - 1)] + [sm[-1]]
        ls = LineString(sm)
        if soft_pressure and not is_closed and custom_r is None:
            x0, y0 = sm[0]
            x1, y1 = sm[-1]
            dx, dy = x1 - x0, y1 - y0
            kind = 'generic'
            if abs(dy) < 0.30 * abs(dx):
                kind = 'heng'
            elif dx < -0.42 * ls.length and dy < -0.35 * ls.length:
                kind = 'pie'
            elif dx > 0.42 * ls.length and dy < -0.35 * ls.length:
                kind = 'na'
            g = soft_stroke_buffer(ls, r_use, kind)
        else:
            g = ls.buffer(r_use, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=8)
        geoms.append(g)

    if not geoms:
        return [], (0, 0, 0, 0)
    merged = union_all(geoms, grid_size=0.2)
    if decorator is not None:
        extras = decorator(merged, merged.bounds)
        if extras:
            merged = union_all([merged] + list(extras), grid_size=0.2)
    merged = merged.simplify(0.38, preserve_topology=True)

    minx, miny, maxx, maxy = merged.bounds
    dx = 0.0
    if center_x is not None:
        dx = (center_x - (minx + maxx) / 2.0) * center_strength
        # keep generous outer margins so no stroke touches cell edge
        dx = max(26.0 - minx, min(1000.0 - 26.0 - maxx, dx)) if center_x == 500 else dx

    from shapely.affinity import translate, scale as shp_scale
    # Auto-fit safety: keep every glyph strictly inside its advance cell with margins
    minx, miny, maxx, maxy = merged.bounds
    bw, bh = max(1.0, maxx - minx), max(1.0, maxy - miny)
    max_w = 936.0 if center_x is not None else 10e6
    min_y_lim, max_y_lim = -222.0, 870.0
    s_fit = min(1.0, max_w / bw, (max_y_lim - min_y_lim) / bh)
    if s_fit < 0.999:
        merged = shp_scale(merged, xfact=s_fit, yfact=s_fit, origin=((minx + maxx) / 2, (miny + maxy) / 2))
    # also clamp vertical extremes cleanly via uniform scale around optical center
    minx, miny, maxx, maxy = merged.bounds
    if miny < min_y_lim or maxy > max_y_lim:
        sy = min((maxy - min_y_lim) / max(1.0, (maxy - miny)) if miny < min_y_lim else 1.0,
                 (max_y_lim - miny) / max(1.0, (maxy - miny)) if maxy > max_y_lim else 1.0)
        merged = shp_scale(merged, xfact=1.0, yfact=min(1.0, sy), origin=(500.0, 420.0))
        minx, miny, maxx, maxy = merged.bounds
    if center_x is not None:
        dx = (center_x - (minx + maxx) / 2.0) * center_strength
        dx = max(28.0 - minx, min(1000.0 - 28.0 - maxx, dx))
    if abs(dx) > 0.05:
        merged = translate(merged, xoff=dx, yoff=0.0)
        minx, miny, maxx, maxy = merged.bounds

    contours = poly_to_clean_contours(merged)
    bounds_out = (round(minx), round(miny), round(maxx), round(maxy))
    if return_geom:
        return contours, bounds_out, merged
    return contours, bounds_out


def straighten_simple_axis(pts):
    """Reduce Kaiti calligraphic slant/wobble on simple horizontal or vertical strokes."""
    x0, y0 = pts[0]
    x1, y1 = pts[-1]
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    if L < 120:
        return pts
    max_dev = max(abs((x - x0) * dy - (y - y0) * dx) / L for x, y in pts)
    if max_dev > 0.13 * L:
        return pts
    if abs(dy) <= 0.34 * abs(dx):
        new_dy = dy * 0.14
        out = []
        for x, y in pts:
            t = ((x - x0) * dx + (y - y0) * dy) / (L * L)
            nx = x0 + t * dx
            ny = y0 + t * new_dy + (y - (y0 + t * dy)) * 0.15
            out.append((nx, ny))
        return out
    if abs(dx) <= 0.26 * abs(dy):
        new_dx = dx * 0.14
        out = []
        for x, y in pts:
            t = ((x - x0) * dx + (y - y0) * dy) / (L * L)
            ny = y0 + t * dy
            nx = x0 + t * new_dx + (x - (x0 + t * dx)) * 0.15
            out.append((nx, ny))
        return out
    return pts


def build_cjk_strokes(medians, scale_x=0.925, scale_y=0.875, y_off=18.0, cx_shift=0.0):
    out = []
    for med in medians:
        pts = [((x - 512.0) * scale_x + 500.0 + cx_shift, y * scale_y + y_off) for x, y in med]
        out.append(straighten_simple_axis(pts))
    return out


def make_notdef_contours():
    """Cute cat-face missing glyph ('cat tofu') drawn with the same brush."""
    strokes = [
        oval_list(250, 335, 165, 145),
        [(120, 425), (105, 565), (212, 465)],
        [(288, 465), (395, 565), (380, 425)],
        ('dot', 190, 355, 22),
        ('dot', 310, 355, 22),
        [('cat_nose', 0, 0)],
    ]
    # replace nose placeholder with small inverted rounded triangle line
    strokes[-1] = [(235, 290), (250, 272), (265, 290), (235, 290)]
    contours, _ = contours_from_strokes(strokes, base_r=16.5, simplify_tol=2.0, corner_cut=14.0, seed=99)
    return contours


def oval_list(cx, cy, rx, ry, n=56):
    pts = [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]
    pts.append(pts[0])
    return pts


def contours_from_geom(geom):
    """Convert a shapely geometry into clean TTF contour point lists."""
    return poly_to_clean_contours(geom.simplify(0.35, preserve_topology=True))
