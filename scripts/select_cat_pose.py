#!/usr/bin/env python3
"""Select v0.8 cat-pose characters on exact production geometry.

Writes data/cat_pose_v08.json (ear_dots + tail_pose). Both modes are validated
with the same brush/corner/adaptive-radius parameters as build_cat_mono.py,
rejecting collisions and any auto-fit shrink > 4%.
"""
from __future__ import annotations
import sys, json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

ROOT = Path(__file__).resolve().parent.parent
for p in ('scripts', 'src', '.deps'):
    sys.path.insert(0, str(ROOT / p))

from shapely import union_all
from brush_engine import (contours_from_strokes, build_cjk_strokes, cjk_adaptive_radius,
                          CJK_BASE_R, CJK_R_MIN, CJK_R_MAX)
import cat_glyph_features as CGF
from cat_glyph_features import CJK_CAT_MODES, QUAN_TRANSFORM_CHARS
from custom_cjk import CUSTOM_CJK

DB = json.loads((ROOT / 'data' / 'medians_3541.json').read_text(encoding='utf-8'))
CHARS = (ROOT / 'src' / 'charlist.txt').read_text(encoding='utf-8').strip()


def eval_candidate(task):
    ch, mode = task
    med = DB[ch]['medians']
    strokes = build_cjk_strokes(med)
    r_char = cjk_adaptive_radius(strokes, base_r=CJK_BASE_R, r_min=CJK_R_MIN, r_max=CJK_R_MAX)
    c_cut = max(20.0, r_char * 1.20)
    cell = [0, 1.0]
    fn = CGF.ear_dots_extras if mode == 'ear_dots' else CGF.tail_pose_extras

    def deco(geom, bounds):
        ex = fn(geom, strokes, r_char)
        if not ex:
            return []
        cell[0] = len(ex)
        u = union_all([geom] + ex, grid_size=0.2)
        bw, bh = u.bounds[2] - u.bounds[0], u.bounds[3] - u.bounds[1]
        cell[1] = min(1.0, 936.0 / bw, 1092.0 / bh)
        if cell[1] < 0.96:
            cell[0] = 0
            return []
        return ex

    contours, bounds = contours_from_strokes(
        strokes, base_r=r_char, simplify_tol=4.5, corner_cut=c_cut,
        seed=ord(ch) % 101, center_x=500.0, center_strength=0.85,
        decorator=deco, soft_pressure=True, bean_scale=0.95,
    )
    return ch, mode, cell[0] > 0


def main():
    existing = ({c for c, m in CJK_CAT_MODES.items() if m not in ('ear_dots', 'tail_pose')}
                | set(CUSTOM_CJK.keys()) | QUAN_TRANSFORM_CHARS)
    pool = [c for c in CHARS if c not in existing]
    selected = {'ear_dots': [], 'tail_pose': []}
    tasks = [(ch, mode) for mode in selected for ch in pool]
    with ProcessPoolExecutor(max_workers=10) as executor:
        for ch, mode, ok in executor.map(eval_candidate, tasks, chunksize=8):
            if ok:
                selected[mode].append(ch)
    order = {c: i for i, c in enumerate(CHARS)}
    for mode in selected:
        selected[mode].sort(key=lambda c: order[c])
    # Ears take priority over tail on overlapping chars (single primary mode per glyph)
    ear_set = set(selected['ear_dots'])
    selected['tail_pose'] = [c for c in selected['tail_pose'] if c not in ear_set]
    out = ROOT / 'data' / 'cat_pose_v08.json'
    out.write_text(json.dumps(selected, ensure_ascii=False, indent=1), encoding='utf-8')
    total = len(existing) + len(ear_set) + len(selected['tail_pose'])
    print(f'ear_dots={len(ear_set)}, tail_pose={len(selected["tail_pose"])}')
    print(f'cat-feature glyphs total={total}/{len(CHARS)} ({total/len(CHARS)*100:.1f}%)')
    print('wrote', out)


if __name__ == '__main__':
    main()
