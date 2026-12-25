#!/usr/bin/env python3
"""Build Cat Mono Regular (300 original rounded CJK glyphs + Latin/digits/punctuation).

Writes ONLY inside CatMono/; never touches other font families or ~/Library/Fonts.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / '.deps'))

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.agl import UV2AGL

from brush_engine import (contours_from_strokes, contours_from_geom, build_cjk_strokes,
                          make_notdef_contours, cjk_adaptive_radius,
                          CJK_BASE_R, CJK_R_MIN, CJK_R_MAX)
from latin_defs import all_latin
from symbol_defs import all_extra_chars, FULLWIDTH_ASCII_SET, SYMBOL_ONLY_SET, PINYIN_SET, circled_number_geoms
from cat_icons import build_icons, ICON_NAMES, LIGATURES
from cat_glyph_features import (cjk_decorator, latin_decorator, CJK_CAT_MODES,
                                QUAN_TRANSFORM_CHARS, transform_quan_strokes)
from custom_cjk import CUSTOM_CJK
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

UPM = 1000
CJK_ADV = 1000
LATIN_ADV = 500

# Brush parameters for the signature Cat Mono look (v0.8.1 plumper sparse/medium glyphs)
CJK_R = CJK_BASE_R
LATIN_R = 44.5


def glyph_name_for(cp: int) -> str:
    if cp in UV2AGL:
        return UV2AGL[cp]
    return f'uni{cp:04X}'


def contours_to_ttglyph(contours):
    pen = TTGlyphPen(None)
    min_x = 0
    for contour in contours:
        if len(contour) < 3:
            continue
        pen.moveTo(contour[0])
        for pt in contour[1:]:
            pen.lineTo(pt)
        pen.closePath()
        min_x = min(min_x, min(p[0] for p in contour))
    g = pen.glyph()
    return g, int(min_x)


def worker(task):
    kind, key, payload, adv, seed = task
    if kind == 'cjk':
        if key in CUSTOM_CJK:
            strokes = CUSTOM_CJK[key]
            r_char = cjk_adaptive_radius(strokes, base_r=CJK_BASE_R, r_min=34.0, r_max=39.5)
            sim_tol = 5.0
            c_cut = max(30.0, min(100.0, r_char * 2.3))
            c_strength = 0.55
        else:
            strokes = build_cjk_strokes(payload['medians'])
            if key in QUAN_TRANSFORM_CHARS:
                strokes = transform_quan_strokes(strokes)
            r_char = cjk_adaptive_radius(strokes, base_r=CJK_BASE_R, r_min=CJK_R_MIN, r_max=CJK_R_MAX)
            sim_tol = 4.5
            c_cut = max(20.0, r_char * 1.20)
            c_strength = 0.85
        contours, bounds = contours_from_strokes(
            strokes, base_r=r_char, simplify_tol=sim_tol, corner_cut=c_cut,
            seed=seed, center_x=500.0, center_strength=c_strength,
            decorator=cjk_decorator(key, payload['medians']), soft_pressure=True,
            bean_scale=0.95,
        )
    elif kind == 'brackets':
        contours, bounds = contours_from_strokes(
            payload, base_r=44.0, simplify_tol=2.5, corner_cut=26.0,
            seed=seed, center_x=500.0, center_strength=0.5,
        )
    elif kind == 'sym_full':
        contours, bounds = contours_from_strokes(
            payload, base_r=50.0 if key == 'ω' else 44.0,
            simplify_tol=2.5, corner_cut=26.0,
            seed=seed, center_x=None,
        )
    elif kind == 'full_ascii':
        contours, bounds = contours_from_strokes(
            payload, base_r=LATIN_R, simplify_tol=2.6, corner_cut=34.0,
            seed=seed, center_x=500.0, center_strength=0.4,
        )
    elif kind == 'sym_half':
        contours, bounds = contours_from_strokes(
            payload, base_r=LATIN_R, simplify_tol=2.6, corner_cut=34.0,
            seed=seed, center_x=None,
        )
    elif kind == 'geom':
        contours = contours_from_geom(payload)
        bounds = tuple(round(v) for v in payload.bounds)
        return key, adv, contours, bounds
    else:
        contours, bounds = contours_from_strokes(
            payload, base_r=LATIN_R, simplify_tol=2.6, corner_cut=34.0,
            seed=seed, center_x=None, decorator=latin_decorator(key),
        )
    return key, adv, contours, bounds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', type=int, default=8)
    ap.add_argument('--out-dir', type=str, default=None, help='Override output directory (default: dist/)')
    args = ap.parse_args()

    t0 = time.time()
    chars = (ROOT / 'src' / 'charlist.txt').read_text(encoding='utf-8').strip()
    assert len(chars) == len(set(chars)), 'Duplicate characters in charlist.txt'
    med_file = ROOT / 'data' / f'medians_{len(chars)}.json'
    medians_db = json.loads(med_file.read_text(encoding='utf-8'))
    latin = all_latin()
    extra_chars = {k: v for k, v in all_extra_chars().items() if k not in latin}

    tasks = []
    cmap = {}

    nd_contours = make_notdef_contours()
    glyph_map = {}
    glyphs_tt = {}
    metrics = {}

    g, lsb = contours_to_ttglyph(nd_contours)
    glyphs_tt['.notdef'] = g
    metrics['.notdef'] = (LATIN_ADV, lsb)

    # Latin & punctuation
    used_names = {'.notdef'}
    for ch in sorted(latin.keys(), key=lambda c: ord(c)):
        cp = ord(ch)
        adv, strokes = latin[ch]
        kind = 'brackets' if ch in ('【', '】') else 'latin'
        tasks.append((kind, ch, strokes, adv, cp % 97))

    # Expanded symbols, kaomoji glyphs and remaining fullwidth ASCII
    for ch in sorted(extra_chars.keys(), key=lambda c: ord(c)):
        cp = ord(ch)
        adv, strokes = extra_chars[ch]
        if ch in SYMBOL_ONLY_SET:
            kind = 'sym_full' if adv == 1000 else 'sym_half'
        elif ch in PINYIN_SET:
            kind = 'sym_half'
        elif ch in FULLWIDTH_ASCII_SET or ch == '　':
            kind = 'full_ascii'
        else:
            kind = 'sym_half' if adv == 500 else 'sym_full'
        tasks.append((kind, ch, strokes, adv, cp % 97))

    # Circled numbers ①..⑳ pre-composed with two brush radii (advance 1000)
    for ch, geom in sorted(circled_number_geoms().items(), key=lambda kv: ord(kv[0])):
        tasks.append(('geom', ch, geom, CJK_ADV, ord(ch) % 97))

    for ch in chars:
        cp = ord(ch)
        tasks.append(('cjk', ch, medians_db[ch], CJK_ADV, cp % 101))

    results = {}
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for key, adv, contours, bounds in pool.map(worker, tasks, chunksize=8):
            results[key] = (adv, contours, bounds)
            cp = ord(key)
            gname = glyph_name_for(cp)
            base_name = gname
            n = 1
            while gname in used_names:
                n += 1
                gname = f'{base_name}.{n}'
            used_names.add(gname)
            cmap[cp] = gname
            g, lsb = contours_to_ttglyph(contours)
            glyphs_tt[gname] = g
            metrics[gname] = (adv, lsb)

    # Add original cat-themed icons (including 米粒 / 饭团 bespoke icons) at U+E000.. (advance = 1000)
    icon_geoms = build_icons()
    n_icons = len(icon_geoms)
    icon_cps = sorted(icon_geoms.keys())
    icon_range_str = f'U+{icon_cps[0]:04X}..U+{icon_cps[-1]:04X}'
    for cp, geom in sorted(icon_geoms.items()):
        gname = ICON_NAMES[cp]
        if gname in used_names:
            raise RuntimeError(f'Glyph name collision: {gname}')
        used_names.add(gname)
        contours = contours_from_geom(geom)
        g, lsb = contours_to_ttglyph(contours)
        glyphs_tt[gname] = g
        metrics[gname] = (1000, lsb)
        cmap[cp] = gname

    # Compose final ordered glyph list
    ordered_glyphs = {'.notdef': glyphs_tt['.notdef']}
    ordered_metrics = {'.notdef': metrics['.notdef']}
    # keep glyph order aligned with cmap insertion
    ordered_glyphs.update(glyphs_tt)
    ordered_metrics.update(metrics)

    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(list(ordered_glyphs.keys()))
    fb.setupGlyf(ordered_glyphs)
    fb.setupHorizontalMetrics(ordered_metrics)
    fb.setupHorizontalHeader(ascent=880, descent=-235, lineGap=0)
    fb.setupCharacterMap(cmap)

    copyright_str = (
        'MiLi-FanTuanFonts (Cat Mono): Copyright (C) 2026 MiLi-FanTuanFonts Project. '
        'Stroke skeleton data derived from Make Me a Hanzi / hanzi-writer-data, '
        'Copyright (C) 1999 Arphic Technology Co., Ltd., under Arphic Public License. '
        'Prominent modification notice (2026-12-24 to 2026-12-25): All glyph outlines are original procedural '
        'syntheses from centerline skeletons with custom rounded-monoline brush, bean dots, '
        'new Latin/digit/punctuation/symbol shapes and 1:2 monospaced metrics; no source outlines retained. '
        f'Expanded 2026-12-25 to {len(chars)} CJK characters (full official Grade-1 3500 list plus curated extras), '
        f'fullwidth ASCII, extra symbols, pinyin tone vowels, circled numbers and {n_icons} original icons. '
        'v0.6 refinement 2026-12-25: gentle pressure-modulated brush for expressive strokes, plump rounded solid cat ears, '
        f'{len(CJK_CAT_MODES)} native cat-feature CJK glyphs (596 of official Grade-1 3500; grass-radical cat ears, 乚 hook tail curls, roof/frame ears & tails), '
        'plus bespoke Mili (U+E020) and Fantuan (U+E021) cat icons for two golden shaded cats. '
        'v0.6.1 legibility pass: crowding-aware per-glyph stroke weight and counter-preserving corner fillets; v0.7 cat-element expansion across Grade-1 3500; '
        'v0.8 cat-pose upgrade: hero 「猫」 glyph with sitting-cat curled 犭 tail, plump 艹 ears and whiskers as the design master, '
        'generalized to a majority of characters via unified upturned cat-tail tips, paired-dot/竹字头 cat ears and 犭 radical curled-tail skeletons; '
        'v0.8.1 polish: plumper round terminals on sparse/medium glyphs, rounder corner fillets, and more prominent cat ears/tails while dense counters stay open. '
        'MiLi-FanTuanFonts is an original family name and not an Arphic reserved font name.'
    )
    license_str = (
        'Distributed as a whole under the ARPHIC PUBLIC LICENSE (see ARPHICPL.TXT, unaltered). '
        'Modifications made 2026-12-24 and 2026-12-25: rounded-monoline outline synthesis from skeleton medians, '
        f'custom brush terminals, original Latin/digits/punctuation/symbols/pinyin/circled numbers, {len(chars)} CJK coverage and monospace metrics; '
        'v0.6 soft-pressure brush synthesis, v0.6.1 adaptive CJK stroke weight, v0.7 expanded native cat features, v0.8 majority cat-pose upgrade and v0.8.1 roundness polish. '
        'NO WARRANTY. Freely redistributable and modifiable under ARPHICPL.TXT terms.'
    )
    fb.setupNameTable({
        'familyName': 'MiLi-FanTuanFonts',
        'styleName': 'Regular',
        'fullName': 'MiLi-FanTuanFonts Regular',
        'psName': 'MiLi-FanTuanFonts-Regular',
        'version': 'Version 0.8.1',
        'manufacturer': 'MiLi-FanTuanFonts Project',
        'copyright': copyright_str + f' Includes {n_icons} original Cat Mono icons at {icon_range_str}.',
        'licenseDescription': license_str,
        'uniqueFontIdentifier': '1.000;MLFT;MiLi-FanTuanFonts-Regular;0.8.1',
    })
    fb.setupOS2(
        sTypoAscender=880, sTypoDescender=-235, sTypoLineGap=0,
        usWinAscent=900, usWinDescent=260,
        usWeightClass=400, usWidthClass=5,
        version=4,
        fsSelection=0xC0,  # REGULAR | USE_TYPO_METRICS
    )
    fb.setupPost(isFixedPitch=True, keepGlyphNames=True)
    fb.setupMaxp()

    dist = Path(args.out_dir) if args.out_dir else ROOT / 'dist'
    dist.mkdir(parents=True, exist_ok=True)
    ttf_path = dist / 'MiLi-FanTuanFonts-Regular.ttf'
    woff2_path = dist / 'MiLi-FanTuanFonts-Regular.woff2'
    fb.save(str(ttf_path))

    # Build discretionary ligatures (dlig): off by default, never affect plain text/code
    fea_lines = [
        '# Cat Mono original cat-icon ligatures (dlig)',
        'feature dlig {',
    ]
    glyph_lookup = {cp: name for cp, name in cmap.items()}
    for trig, target_cp in sorted(LIGATURES, key=lambda item: -len(item[0])):
        seq = [glyph_lookup.get(ord(c)) for c in trig]
        if all(seq) and target_cp in glyph_lookup:
            fea_lines.append(f'  sub {" ".join(seq)} by {glyph_lookup[target_cp]};')
    fea_lines.append('} dlig;')
    fea_text = '\n'.join(fea_lines) + '\n'
    (ROOT / 'src' / 'cat_features.fea').write_text(fea_text, encoding='utf-8')

    f_feat = TTFont(str(ttf_path))
    addOpenTypeFeaturesFromString(f_feat, fea_text)
    f_feat.save(str(ttf_path))

    f2 = TTFont(str(ttf_path))
    f2.flavor = 'woff2'
    f2.save(str(woff2_path))

    # QA stats
    f = TTFont(str(ttf_path))
    cm = f.getBestCmap()
    missing = [ch for ch in chars if ord(ch) not in cm]
    print(f'Built {ttf_path.name} ({ttf_path.stat().st_size/1024:.0f} KB), '
          f'WOFF2 ({woff2_path.stat().st_size/1024:.0f} KB) in {time.time()-t0:.1f}s')
    print(f'cmap entries: {len(cm)}, CJK {len(chars)} present: {len(chars)-len(missing)}/{len(chars)}')
    print(f'advance checks: 萌={f["hmtx"][cm[ord("萌")]][0] if "萌" in "".join(chr(c) for c in cm) else f["hmtx"][cm[ord(chars[0])]][0]}, '
          f'A={f["hmtx"][cm[ord("A")]][0]}')
    print(f'global maxp.numGlyphs={f["maxp"].numGlyphs}')


if __name__ == '__main__':
    main()
