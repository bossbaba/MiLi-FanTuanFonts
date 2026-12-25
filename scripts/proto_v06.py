#!/usr/bin/env python3
"""Standalone v0.6 experiments: soft-pressure brush, plump solid cat ears, expanded modes.

Renders comparison sheets into .qa/ without touching dist/.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / '.deps'))

from shapely import BufferCapStyle, BufferJoinStyle, union_all
from shapely.geometry import LineString, Point, Polygon
from shapely.affinity import scale as shp_scale, translate as shp_tr
from PIL import Image, ImageDraw, ImageFont

from brush_engine import smooth_polyline, bean_dot, poly_to_clean_contours, build_cjk_strokes
import proto_spirit as ps
from proto_spirit import curved_ear, soft_whiskers, quad
from cat_glyph_features import tail_curl_bottom_right, _stroke_buffer, _slice_y_top
from custom_cjk import CUSTOM_CJK

CJK_R = 46.0
DEPS_TTF = str(ROOT / '.qa' / 'v05_backup' / 'CatMono-Regular.ttf')


def soft_stroke_geom(st, base_r, mode='auto'):
    if isinstance(st[0], str) and st[0] == 'dot':
        _, cx, cy, cr = st
        return Point(cx, cy).buffer(cr, quad_segs=12)
    if isinstance(st[0], str) and st[0] == 'fillpoly':
        _, poly_pts = st
        return Polygon(poly_pts).buffer(0).buffer(base_r * 0.42, join_style=BufferJoinStyle.round, quad_segs=10)
    pts = [(float(p[0]), float(p[1])) for p in st]
    if len(pts) == 1:
        return Point(pts[0][0], pts[0][1]).buffer(base_r, quad_segs=12)
    raw_len = sum(math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]) for k in range(1, len(pts)))
    is_closed = math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 9.0
    if not is_closed and raw_len < base_r * 2.2:
        return bean_dot(pts[0][0], pts[0][1], pts[-1][0], pts[-1][1], base_r * 1.02)
    sm = smooth_polyline(pts, simplify_tol=5.5 if mode != 'uniform' else 4.0,
                         corner_cut=102.0 if mode != 'uniform' else 60.0, closed=is_closed)
    if len(sm) < 2:
        return Point(pts[0][0], pts[0][1]).buffer(base_r, quad_segs=12)
    if not is_closed and mode != 'uniform':
        for _ in range(2):
            sm = [sm[0]] + [(0.24 * sm[i - 1][0] + 0.52 * sm[i][0] + 0.24 * sm[i + 1][0],
                             0.24 * sm[i - 1][1] + 0.52 * sm[i][1] + 0.24 * sm[i + 1][1])
                            for i in range(1, len(sm) - 1)] + [sm[-1]]
    ls = LineString(sm)
    L = ls.length
    if L < 1.0 or is_closed or mode == 'uniform':
        return ls.buffer(base_r, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10)

    x0, y0 = sm[0]
    x1, y1 = sm[-1]
    dx, dy = x1 - x0, y1 - y0
    kind = 'generic'
    if abs(dy) < 0.30 * abs(dx):
        kind = 'heng'
    elif dx < -0.42 * L and dy < -0.35 * L:
        kind = 'pie'
    elif dx > 0.42 * L and dy < -0.35 * L:
        kind = 'na'

    def rf(t):
        if kind == 'heng':
            return 0.97 + 0.04 * math.sin(math.pi * t) + 0.03 * t
        if kind == 'pie':
            return 1.05 - 0.19 * (t ** 1.5)
        if kind == 'na':
            return 0.91 + 0.17 * math.sin(math.pi * min(1.0, t * 1.12))
        return 1.0 + 0.022 * math.sin(2 * math.pi * t)

    n = max(6, int(L / 6.0))
    circles = [Point(ls.interpolate((i / n) * L).x, ls.interpolate((i / n) * L).y).buffer(base_r * rf(i / n), quad_segs=10)
               for i in range(n + 1)]
    return union_all(circles, grid_size=0.2)


def render_from_geom(geom, max_w=916.0, min_y_lim=-218.0, max_y_lim=866.0, center_x=500.0, center_strength=0.85):
    merged = geom.simplify(0.38, preserve_topology=True)
    minx, miny, maxx, maxy = merged.bounds
    bw, bh = max(1.0, maxx - minx), max(1.0, maxy - miny)
    s_fit = min(1.0, max_w / bw, (max_y_lim - min_y_lim) / bh)
    if s_fit < 0.999:
        merged = shp_scale(merged, xfact=s_fit, yfact=s_fit, origin=((minx + maxx) / 2, (miny + maxy) / 2))
    minx, miny, maxx, maxy = merged.bounds
    if center_x is not None:
        dx = (center_x - (minx + maxx) / 2.0) * center_strength
        dx = max(26.0 - minx, min(1000.0 - 26.0 - maxx, dx))
        if abs(dx) > 0.05:
            merged = shp_tr(merged, xoff=dx, yoff=0.0)
    return merged


def build_test_char(ch, medians_db, mode=None, use_soft=True, use_plump_ear=True):
    if ch in ps.SPIRIT_BASE:
        strokes = ps.get_strokes_for(ch, 'A')
        c_cut_base = True
    elif ch in CUSTOM_CJK:
        strokes = CUSTOM_CJK[ch]
    else:
        strokes = build_cjk_strokes(medians_db[ch]['medians'])

    geoms = []
    for st in strokes:
        if use_soft and ch not in CUSTOM_CJK or (use_soft and ch in ps.SPIRIT_BASE):
            geoms.append(soft_stroke_geom(st, CJK_R, mode='uniform' if ch in CUSTOM_CJK and ch not in ps.SPIRIT_BASE else 'auto'))
        else:
            from brush_engine import contours_from_strokes  # not used directly; keep uniform via soft geom uniform
            geoms.append(soft_stroke_geom(st, CJK_R, mode='uniform'))
    base = union_all(geoms, grid_size=0.2)

    extras = []
    if mode == 'frame':
        bx0, _, bx1, _ = base.bounds
        beam_top = _slice_y_top(base, 500.0) or 760.0
        for cx, sgn, dy in [(bx0 + 122, -1, 6.0), (bx1 - 122, 1, -4.0)]:
            extras.append(curved_ear(base, cx, apex_y=beam_top + 138 + dy, width=158, side_sign=sgn, lean=10, embed=34, round_r=26))
        extras += soft_whiskers(base, [(436, 14, 8), (378, -12, -7)], length=56, r=16.5)
    elif mode == 'roof':
        beam_top = max(_slice_y_top(base, 340.0) or 730.0, _slice_y_top(base, 660.0) or 730.0)
        apex = min(beam_top + 132, 858.0)
        extras += [
            curved_ear(base, 308, apex_y=apex, width=128, side_sign=-1, lean=10, embed=30, round_r=26),
            curved_ear(base, 692, apex_y=apex - 4, width=128, side_sign=1, lean=14, embed=30, round_r=26),
        ]
    elif mode == 'tail_right':
        extras += tail_curl_bottom_right(base, height=102.0, reach=56.0, r=30.0, y_band=175.0)
    elif mode == 'kou':
        bx0, _, bx1, _ = base.bounds
        beam_top = _slice_y_top(base, 500.0) or 640.0
        w = bx1 - bx0
        extras += [
            curved_ear(base, bx0 + w * 0.30, apex_y=min(beam_top + 116, 858), width=146, side_sign=-1, lean=12, embed=30, round_r=24),
            curved_ear(base, bx1 - w * 0.30, apex_y=min(beam_top + 110, 858), width=146, side_sign=1, lean=16, embed=30, round_r=24),
        ]
        from proto_spirit import paw_pad_in_hole
        extras += paw_pad_in_hole(base)
    elif mode == 'ri':
        bx0, _, bx1, _ = base.bounds
        beam_top = _slice_y_top(base, 500.0) or 730.0
        w = bx1 - bx0
        extras += [
            curved_ear(base, bx0 + w * 0.30, apex_y=min(beam_top + 114, 858), width=142, side_sign=-1, lean=12, embed=30, round_r=24),
            curved_ear(base, bx1 - w * 0.30, apex_y=min(beam_top + 108, 858), width=142, side_sign=1, lean=16, embed=30, round_r=24),
        ]
        extras += soft_whiskers(base, [(416, 13, 7), (352, -11, -6)], length=52, r=15.5)
    elif mode == 'radical_mouth':
        # tiny cat ears on left 口 radical (measure slice y=380 to find left box interval)
        line = LineString([(0, 380), (450, 380)])
        inter = base.intersection(line)
        items = [inter] if inter.geom_type == 'LineString' else list(getattr(inter, 'geoms', []))
        ivs = sorted([(g.bounds[0], g.bounds[2]) for g in items if g.geom_type == 'LineString' and g.length > 20])
        if ivs:
            x0, x1 = ivs[0]
            w = x1 - x0
            top = max(_slice_y_top(base, x0 + w * 0.35) or 520, _slice_y_top(base, x1 - w * 0.35) or 520)
            # avoid center vertical stroke of 口? 口 has no center stroke, only top horizontal beam
            extras.append(curved_ear(base, x0 + w * 0.32, apex_y=top + 76, width=w * 0.46, side_sign=-1, lean=8, embed=22, round_r=18))
            extras.append(curved_ear(base, x1 - w * 0.32, apex_y=top + 72, width=w * 0.46, side_sign=1, lean=10, embed=22, round_r=18))
    if extras:
        base = union_all([base] + extras, grid_size=0.2)
    return render_from_geom(base)


def geom_to_pil(draw, geom, ox, oy, scale, fill):
    polys = [geom] if geom.geom_type == 'Polygon' else list(getattr(geom, 'geoms', []))
    for p in sorted(polys, key=lambda q: q.area, reverse=True):
        if p.geom_type != 'Polygon':
            continue
        ext = [(ox + x * scale, oy - y * scale) for x, y in p.exterior.coords]
        draw.polygon(ext, fill=fill)
        for ring in p.interiors:
            inn = [(ox + x * scale, oy - y * scale) for x, y in ring.coords]
            draw.polygon(inn, fill=(255, 253, 250))


def main():
    medians_db = json.loads((ROOT / 'data' / 'medians_3541.json').read_text(encoding='utf-8'))
    ink = (38, 40, 44)

    # Sheet 1: old v0.5 vs soft-pressure brush + plump ears
    im = Image.new('RGB', (2100, 1850), (252, 250, 247))
    d = ImageDraw.Draw(im)
    f_old = ImageFont.truetype(DEPS_TTF, 110)
    f_old_sm = ImageFont.truetype(DEPS_TTF, 30)
    f_lbl = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 28)
    d.text((40, 20), '左：v0.5 现状（均匀笔宽 + V形空心耳）  |  右：v0.6 方案（肉感笔压 + 圆润实心耳 + 灵动骨架）', font=f_lbl, fill=ink)
    sample_a = '萌喵酱猫咪爱可软圆方寸之间字有天国安定家口日'
    d.text((50, 80), 'v0.5 大字', font=f_lbl, fill=(130, 110, 100))
    d.text((50, 125), sample_a, font=f_old, fill=ink)
    sample_b = '这过还道起通远近家定安宝字空国圆回因团口日'
    d.text((50, 290), 'v0.5 猫字', font=f_lbl, fill=(130, 110, 100))
    d.text((50, 335), sample_b, font=f_old, fill=ink)
    d.text((50, 500), 'v0.5 小字 30px', font=f_lbl, fill=(130, 110, 100))
    d.text((50, 545), sample_a + sample_b, font=f_old_sm, fill=ink)

    d.line([(40, 650), (2060, 650)], fill=(220, 205, 195), width=3)

    mode_map = {}
    for c in '国圆回因团':
        mode_map[c] = 'frame'
    for c in '家定安宝字空':
        mode_map[c] = 'roof'
    for c in '这过还道起通远近':
        mode_map[c] = 'tail_right'
    mode_map['口'] = 'kou'
    mode_map['日'] = 'ri'

    def draw_geo_row(cs, y_top, scale=0.112, step=122):
        for i, ch in enumerate(cs):
            g = build_test_char(ch, medians_db, mode=mode_map.get(ch))
            geom_to_pil(d, g, 50 + i * step + 8, y_top + 115 * (scale / 0.112), scale, ink)

    d.text((50, 680), 'v0.6 大字', font=f_lbl, fill=(130, 110, 100))
    draw_geo_row(sample_a, 725)
    d.text((50, 925), 'v0.6 猫字', font=f_lbl, fill=(130, 110, 100))
    draw_geo_row(sample_b, 970)
    d.text((50, 1170), 'v0.6 小字 30px（验证清晰度）', font=f_lbl, fill=(130, 110, 100))
    # render small via temporary high-res canvas? Direct polygon draw at scale 30/1000 = 0.03
    for i, ch in enumerate(sample_a + sample_b):
        g = build_test_char(ch, medians_db, mode=mode_map.get(ch))
        geom_to_pil(d, g, 50 + (i % 22) * 42, 1260 + (i // 22) * 42 + 34, 0.032, ink)

    # Dense CJK check for soft pressure brush (counter clarity)
    dense = '馨耀疆魔赢餐繁藏糯薇瓣镶麟鹤鹰鼎龘鳳靈鬱黼鼙鼾齉'
    d.text((50, 1360), '复杂字肉感测试（小孔洞不能糊）：', font=f_lbl, fill=(130, 110, 100))
    for i, ch in enumerate(dense):
        if ch in medians_db:
            g = build_test_char(ch, medians_db)
            geom_to_pil(d, g, 50 + (i % 10) * 190, 1470 + (i // 10) * 175 + 150, 0.16, ink)

    im.save(ROOT / '.qa' / 'v06_brush_ears.png')

    # Sheet 2: candidate expanded cat modes
    cands_roof = [c for c in '宇宵宴宾寂寄宿宠宏宗宣客察寡寥寨寰穴究穹穿突窃窄窍窑窗窘窜窝窟帘冠冤' if c in medians_db]
    cands_tail = [c for c in '遍遭遵避邀遛逛逢逮遥逍遂逸逻逼逾遁儿几九也他她池驰托晚元光先兄克免兔见现视规吧把爸色包泡抱跑饱' if c in medians_db]
    cands_mouth = [c for c in '吧呢吗哈啦呀哦喂哪唱喝呼吃听告员品器' if c in medians_db]

    rows = [('roof 候选（宀/穴/冖）', cands_roof, 'roof'),
            ('tail_right 候选（辶/乚/钩）', cands_tail, 'tail_right'),
            ('radical_mouth 候选（口字旁小圆耳）', cands_mouth, 'radical_mouth')]
    H = 140 + sum(100 + math.ceil(len(cs) / 8) * 250 for _, cs, _ in rows)
    im2 = Image.new('RGB', (2100, H), (252, 250, 247))
    d2 = ImageDraw.Draw(im2)
    y = 30
    for title, cs, m in rows:
        d2.text((50, y), f'{title}（{len(cs)} 字）', font=f_lbl, fill=ink)
        y0 = y + 50
        for i, ch in enumerate(cs):
            r, c = divmod(i, 8)
            x, yy = 50 + c * 252, y0 + r * 250
            d2.rounded_rectangle([x, yy, x + 232, yy + 230], radius=18, fill=(255, 253, 250), outline=(232, 220, 212), width=2)
            g = build_test_char(ch, medians_db, mode=m)
            geom_to_pil(d2, g, x + 20, yy + 205, 0.192, ink)
            d2.text((x + 116, yy + 12), f'{ch} {i+1}', font=f_lbl, fill=(160, 120, 110), anchor='ma')
        y += 100 + math.ceil(len(cs) / 8) * 250
    im2.save(ROOT / '.qa' / 'v06_candidates.png')
    print('Saved .qa/v06_brush_ears.png and .qa/v06_candidates.png')


if __name__ == '__main__':
    main()
