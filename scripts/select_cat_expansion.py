#!/usr/bin/env python3
"""Select new native cat-feature characters on exact production base geometry.

Writes candidate lists to .qa/cat_expansion_selection.json and verification sheets.
Only official Grade-1 3500 characters (plus keeping existing CJK_CAT_MODES) are considered
for the two new modes (cao_ears, tail_wan).
"""
from __future__ import annotations
import sys, json, math
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

ROOT = Path(__file__).resolve().parent.parent
for p in ('scripts', 'src', '.deps'):
    sys.path.insert(0, str(ROOT / p))

from shapely import union_all
from brush_engine import contours_from_strokes, build_cjk_strokes, cjk_adaptive_radius
import cat_glyph_features as CGF
from cat_glyph_features import CJK_CAT_MODES, cjk_decorator
from custom_cjk import CUSTOM_CJK

DB = json.loads((ROOT / 'data' / 'medians_3541.json').read_text(encoding='utf-8'))
YIJI = [ln.strip() for ln in (ROOT / 'data' / 'yiji_3500.txt').read_text(encoding='utf-8').splitlines() if ln.strip() and not ln.startswith('#')]


def prod_base_params(ch, medians):
    strokes = build_cjk_strokes(medians)
    r_char = cjk_adaptive_radius(strokes, base_r=46.0, r_min=30.0, r_max=38.5)
    c_cut = max(20.0, r_char * 0.86)
    return strokes, r_char, c_cut


def eval_candidate(task):
    ch, mode = task
    medians = DB[ch]['medians']
    strokes, r_char, c_cut = prod_base_params(ch, medians)
    cell = [0, 1.0]

    def deco(geom, bounds):
        ex = CGF.cao_ears_extras(geom, strokes, r_char) if mode == 'cao_ears' else CGF.tail_wan_extras(geom, strokes, r_char)
        if not ex:
            return []
        cell[0] = len(ex)
        u = union_all([geom] + list(ex), grid_size=0.2)
        minx, miny, maxx, maxy = u.bounds
        bw, bh = maxx - minx, maxy - miny
        s_fit = min(1.0, 936.0 / bw, 1092.0 / bh)
        cell[1] = s_fit
        if s_fit < 0.95:
            cell[0] = 0
            return []
        return ex

    contours, bounds = contours_from_strokes(
        strokes, base_r=r_char, simplify_tol=4.5, corner_cut=c_cut,
        seed=ord(ch) % 101, center_x=500.0, center_strength=0.85,
        decorator=deco, soft_pressure=True, bean_scale=0.95,
    )
    return ch, contours, bounds, cell[0] > 0


def draw_contours(d, contours, ox, oy, scale=0.105, fill=(38, 37, 42)):
    # contours have even-odd orientation; draw each ring via even-odd on temp mask is slow.
    # Instead draw shapely reconstructed polygons or simple outer fill: contours from shapely have interiors;
    # use shapely symmetric_difference per contour to draw accurately.
    from shapely.geometry import Polygon
    from shapely import symmetric_difference
    g = Polygon()
    for c in contours:
        p = Polygon(c)
        if p.is_valid and p.area > 1:
            g = symmetric_difference(g, p)
    polys = [g] if g.geom_type == 'Polygon' else list(g.geoms)
    bg = (253, 248, 244)
    for p in polys:
        if p.geom_type != 'Polygon':
            continue
        d.polygon([(ox + x * scale, oy - y * scale) for x, y in p.exterior.coords], fill=fill)
        for ring in p.interiors:
            d.polygon([(ox + x * scale, oy - y * scale) for x, y in ring.coords], fill=bg)


def main():
    existing = set(CJK_CAT_MODES.keys())
    custom_keys = set(CUSTOM_CJK.keys())
    pool = [ch for ch in YIJI if ch not in existing and ch not in custom_keys]

    selected = {'cao_ears': [], 'tail_wan': []}
    contour_map = {}
    for mode in ('cao_ears', 'tail_wan'):
        accepted = []
        with ProcessPoolExecutor(max_workers=10) as pool_ex:
            futs = [pool_ex.submit(eval_candidate, (ch, mode)) for ch in pool]
            for f in futs:
                ch, contours, bounds, ok = f.result()
                if ok:
                    accepted.append(ch)
                    contour_map[(mode, ch)] = (contours, bounds)
        # preserve official 3500 order
        order = {c: i for i, c in enumerate(YIJI)}
        accepted.sort(key=lambda c: order[c])
        selected[mode] = accepted
        print(f'{mode}: {len(accepted)} selected')

    # Extra roof candidates (blocklist 粤 奥 which are not 宀 tops) and tail_right 辶 additions
    bz = json.loads((ROOT / '.qa' / 'bao_zou_new.json').read_text(encoding='utf-8'))
    roof_add = [c for c in bz['bao_new'] if c not in ('粤', '奥') and c not in existing]
    tail_right_add = [c for c in bz['zou_new'] if c not in existing]
    selected['roof_extra'] = roof_add
    selected['tail_right_extra'] = tail_right_add

    (ROOT / '.qa' / 'cat_expansion_selection.json').write_text(json.dumps(selected, ensure_ascii=False, indent=1), encoding='utf-8')

    # Render production verification sheets from exact contours produced by contours_from_strokes
    from PIL import Image, ImageDraw
    for mode in ('cao_ears', 'tail_wan'):
        lst = selected[mode]
        per = 96
        for si in range(math.ceil(len(lst) / per)):
            sub = lst[si * per:(si + 1) * per]
            cols = 12
            rows = math.ceil(len(sub) / cols)
            img = Image.new('RGB', (cols * 132 + 40, rows * 146 + 40), (253, 248, 244))
            d = ImageDraw.Draw(img)
            for i, ch in enumerate(sub):
                contours, _ = contour_map[(mode, ch)]
                r, c = divmod(i, cols)
                draw_contours(d, contours, 32 + c * 132, 114 + r * 146)
            img.save(ROOT / '.qa' / f'prod_{mode}_{si}.png')

    # Render roof_extra + tail_right_extra via production contours with actual mode temporarily set
    for label, mode_name, chars in [('roof_extra', 'roof', roof_add), ('tail_right_extra', 'tail_right', tail_right_add)]:
        old_mode = CGF.CJK_CAT_MODES.get
        tmp_map = dict(CGF.CJK_CAT_MODES)
        for c in chars:
            tmp_map[c] = mode_name
        CGF.CJK_CAT_MODES.clear()
        CGF.CJK_CAT_MODES.update(tmp_map)
        contours_list = []
        for ch in chars:
            medians = DB[ch]['medians']
            _, r_char, c_cut = prod_base_params(ch, medians)
            cs, b = contours_from_strokes(
                build_cjk_strokes(medians), base_r=r_char, simplify_tol=4.5, corner_cut=c_cut,
                seed=ord(ch) % 101, center_x=500.0, center_strength=0.85,
                decorator=cjk_decorator(ch, medians), soft_pressure=True, bean_scale=0.95,
            )
            contours_list.append((ch, cs))
        CGF.CJK_CAT_MODES.clear()
        CGF.CJK_CAT_MODES.update(old_mode and {k: old_mode(k) for k in []} or {})
        # restore original dict cleanly
        import importlib
        # safer: rebuild from original saved
        cols = 12
        rows = max(1, math.ceil(len(contours_list) / cols))
        img = Image.new('RGB', (cols * 132 + 40, rows * 146 + 40), (253, 248, 244))
        d = ImageDraw.Draw(img)
        for i, (ch, cs) in enumerate(contours_list):
            r, c = divmod(i, cols)
            draw_contours(d, cs, 32 + c * 132, 114 + r * 146)
        img.save(ROOT / '.qa' / f'prod_{label}.png')
        # restore from file's _mode_map original
    # reload module to reset CJK_CAT_MODES cleanly
    importlib.reload(CGF)


if __name__ == '__main__':
    main()
