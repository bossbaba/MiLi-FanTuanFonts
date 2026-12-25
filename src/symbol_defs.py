"""Original centerline skeletons for Cat Mono's expanded symbol coverage (v0.4).

Two strict advance classes only, preserving the 1:2 monospaced grid:
  - Halfwidth (500): currency / math / coding / check symbols.
  - Fullwidth (1000): fullwidth ASCII, CJK-friendly stars/hearts/arrows/music,
    and kaomoji essentials (ω, ・, ≧, ≦, ▽, △, ノ) so users can type real
    kaomoji such as (=^・ω・^=), (≧▽≦), (>ω<), (×ω×) directly.
"""
from __future__ import annotations

import math

from latin_defs import all_latin, bez, qbez, join, oval, dot

PT = tuple[float, float]


def _scale_strokes(strokes: list, fx: float = 1.28, cx_from: float = 250.0, cx_to: float = 500.0) -> list:
    out = []
    for st in strokes:
        if isinstance(st[0], str) and st[0] == 'dot':
            _, x, y, r = st
            out.append(('dot', cx_to + (x - cx_from) * fx, y, r * 1.12))
        else:
            out.append([(cx_to + (x - cx_from) * fx, y) for x, y in st])
    return out


def fullwidth_ascii(latin: dict[str, tuple[int, list]]) -> dict[str, tuple[int, list]]:
    """Fill U+FF01..U+FF5E not already present in latin_defs, plus U+3000 space."""
    out: dict[str, tuple[int, list]] = {'　': (1000, [])}
    for cp in range(0xFF01, 0xFF5F):
        ch = chr(cp)
        if ch in latin or ch in out:
            continue
        ascii_ch = chr(cp - 0xFEE0)
        adv, strokes = latin[ascii_ch]
        out[ch] = (1000, _scale_strokes(strokes, fx=1.28))
    return out


def _heart_pts(cx: float, cy: float, sx: float, sy: float, n: int = 120) -> list[PT]:
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * (math.sin(t) ** 3)
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * sx, cy + y * sy))
    return pts


def _star_pts(cx: float, cy: float, r_out: float, r_in: float) -> list[PT]:
    pts = []
    for i in range(10):
        ang = math.pi / 2 + i * math.pi / 5  # start pointing up
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def _arrow_h(x0: float, x1: float, y: float, head=105.0, half_up=95.0) -> list[list[PT]]:
    return [
        [(x0, y), (x1, y)],
        [(x1 - head, y + half_up), (x1, y), (x1 - head, y - half_up)],
    ]


def symbol_defs() -> dict[str, tuple[int, list]]:
    out: dict[str, tuple[int, list]] = {}

    # ---------- Halfwidth symbols: advance = 500 ----------
    # ¥ U+00A5
    out['¥'] = (500, [
        [(130, 705), (250, 435), (370, 705)],
        [(250, 435), (250, 45)],
        [(128, 350), (372, 350)],
        [(128, 205), (372, 205)],
    ])
    # ° U+00B0 degree
    out['°'] = (500, [oval(250, 625, 68, 68, 48)])
    # ± U+00B1 plus-minus
    out['±'] = (500, [
        [(250, 565), (250, 205)],
        [(95, 385), (405, 385)],
        [(95, 65), (405, 65)],
    ])
    # × U+00D7 multiplication cross
    out['×'] = (500, [
        [(122, 502), (378, 208)],
        [(378, 502), (122, 208)],
    ])
    # ÷ U+00F7 division
    out['÷'] = (500, [
        [(95, 355), (405, 355)],
        dot(250, 522, 36),
        dot(250, 188, 36),
    ])
    # ≠ U+2260 not equal
    out['≠'] = (500, [
        [(95, 465), (405, 465)],
        [(95, 255), (405, 255)],
        [(320, 595), (180, 125)],
    ])
    # ≤ U+2264 less-than or equal
    out['≤'] = (500, [
        [(378, 585), (122, 408), (378, 231)],
        [(112, 82), (388, 82)],
    ])
    # ≥ U+2265 greater-than or equal
    out['≥'] = (500, [
        [(122, 585), (378, 408), (122, 231)],
        [(112, 82), (388, 82)],
    ])
    # ≈ U+2248 almost equal (two soft waves)
    out['≈'] = (500, [
        join(bez((88, 442), (160, 548), (212, 536), (250, 442)), bez((250, 442), (288, 348), (340, 336), (412, 442))),
        join(bez((88, 252), (160, 358), (212, 346), (250, 252)), bez((250, 252), (288, 158), (340, 146), (412, 252))),
    ])
    # ∞ U+221E infinity (lemniscate of Gerono)
    inf = []
    for i in range(97):
        t = 2 * math.pi * i / 96
        inf.append((250 + 178 * math.cos(t), 355 + 118 * math.sin(t) * math.cos(t) * 1.75))
    out['∞'] = (500, [inf])
    # ✓ U+2713 check mark (soft rounded tick)
    out['✓'] = (500, [join([(118, 330), (205, 212)], bez((205, 212), (218, 200), (232, 212), (248, 236), 8), [(396, 552)])])
    # ✕ U+2715 clean cross (rounder and larger than letter x)
    out['✕'] = (500, [
        [(112, 522), (388, 188)],
        [(388, 522), (112, 188)],
    ])
    # € U+20AC euro (rounded C arc + two crossbars)
    out['€'] = (500, [
        join(bez((398, 592), (330, 728), (112, 722), (105, 510)), bez((105, 510), (98, 298), (330, 288), (398, 418))),
        [(68, 430), (322, 430)],
        [(72, 292), (310, 292)],
    ])

    # ---------- Fullwidth symbols: advance = 1000 ----------
    # ω U+03C9 omega — plump cat-mouth friendly ω centered in 1000 box
    out['ω'] = (1000, [
        join(
            bez((270, 465), (232, 270), (352, 248), (442, 325)),
            bez((442, 325), (475, 355), (478, 365), (500, 378)),
        ),
        join(
            bez((500, 378), (522, 365), (525, 355), (558, 325)),
            bez((558, 325), (648, 248), (768, 270), (730, 465)),
        ),
    ])
    # ・ U+30FB katakana middle dot (for kaomoji (=^・ω・^=))
    out['・'] = (1000, [dot(500, 410, 50)])
    # ≧ U+2267 / ≦ U+2266 (kaomoji eyes for (≧▽≦))
    out['≧'] = (1000, [
        [(325, 655), (675, 455), (325, 255)],
        [(290, 135), (710, 135)],
    ])
    out['≦'] = (1000, [
        [(675, 655), (325, 455), (675, 255)],
        [(290, 135), (710, 135)],
    ])
    # ▽ U+25BD / △ U+25B3 soft rounded triangle outlines
    out['▽'] = (1000, [[(245, 610), (755, 610), (500, 205), (245, 610)]])
    out['△'] = (1000, [[(500, 615), (755, 210), (245, 210), (500, 615)]])
    # ○ U+25CB circle outline / ● U+25CF solid circle / ◎ U+25CE bullseye
    out['○'] = (1000, [oval(500, 415, 218, 208)])
    out['●'] = (1000, [dot(500, 415, 192)])
    out['◎'] = (1000, [oval(500, 415, 235, 225), dot(500, 415, 72)])
    # ★ U+2605 filled rounded star (fillpoly) & ☆ U+2606 outline star
    out['★'] = (1000, [('fillpoly', _star_pts(500, 400, 258, 124))])
    out['☆'] = (1000, [[(x, y) for x, y in _star_pts(500, 400, 252, 122)] + [_star_pts(500, 400, 252, 122)[0]]])
    # ♥ U+2665 filled heart & ♡ U+2661 outline heart
    hp_fill = _heart_pts(500, 425, 14.2, 15.2)
    out['♥'] = (1000, [('fillpoly', hp_fill)])
    hp_line = _heart_pts(500, 420, 13.4, 14.4)
    out['♡'] = (1000, [hp_line + [hp_line[0]]])
    # ♪ U+266A eighth note & ♫ U+266B beamed notes
    head1 = [(365 + 72 * math.cos(2 * math.pi * i / 48), 195 + 52 * math.sin(2 * math.pi * i / 48)) for i in range(48)]
    out['♪'] = (1000, [
        ('fillpoly', head1),
        join([(422, 215), (422, 650)], bez((422, 650), (465, 642), (590, 610), (592, 475))),
    ])
    head_a = [(312 + 66 * math.cos(2 * math.pi * i / 48), 192 + 48 * math.sin(2 * math.pi * i / 48)) for i in range(48)]
    head_b = [(598 + 66 * math.cos(2 * math.pi * i / 48), 222 + 48 * math.sin(2 * math.pi * i / 48)) for i in range(48)]
    out['♫'] = (1000, [
        ('fillpoly', head_a),
        ('fillpoly', head_b),
        [(366, 205), (366, 650), (652, 680), (652, 232)],
        [(366, 555), (652, 585)],
    ])
    # Arrows ← → ↑ ↓ ↔ (fullwidth, optically centered at y≈415 or x=500)
    out['←'] = (1000, _arrow_h(175, 825, 415, head=130, half_up=115)[:1] + [
        [(305, 530), (175, 415), (305, 300)]
    ])
    out['→'] = (1000, [
        [(175, 415), (825, 415)],
        [(695, 530), (825, 415), (695, 300)],
    ])
    out['↑'] = (1000, [
        [(500, 115), (500, 715)],
        [(385, 585), (500, 715), (615, 585)],
    ])
    out['↓'] = (1000, [
        [(500, 715), (500, 115)],
        [(385, 245), (500, 115), (615, 245)],
    ])
    out['↔'] = (1000, [
        [(165, 415), (835, 415)],
        [(295, 530), (165, 415), (295, 300)],
        [(705, 530), (835, 415), (705, 300)],
    ])
    # 〔 U+3014 / 〕 U+3015 tortoise-shell brackets (common in CJK annotations)
    out['〔'] = (1000, [join(bez((635, 810), (415, 675), (415, 325), (635, 190)))])
    out['〕'] = (1000, [join(bez((365, 810), (585, 675), (585, 325), (365, 190)))])
    # ノ U+30CE katakana no (classic kaomoji waving arm / cheek slash)
    out['ノ'] = (1000, [join(bez((665, 760), (610, 505), (455, 295), (265, 155)))])

    out.update(kaomoji_defs())
    return out


def kaomoji_defs() -> dict[str, tuple[int, list]]:
    """v0.6 expanded spacing characters for real kaomoji & cute text decorations.

    Every character is original monoline centerline geometry with strict 500/1000 advance.
    """
    import sys
    from pathlib import Path
    _scripts = str(Path(__file__).resolve().parent.parent / 'scripts')
    if _scripts not in sys.path:
        sys.path.insert(0, _scripts)
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / '.deps'))
    from shapely.geometry import Point as _Point
    from shapely import union_all as _union_all

    out: dict[str, tuple[int, list]] = {}

    # ---- Halfwidth (advance = 500) ----
    out['´'] = (500, [[(196, 596), (304, 704)]])               # U+00B4 acute accent (for (´・ω・`))
    out['•'] = (500, [dot(250, 355, 56)])                      # U+2022 bullet
    out['¨'] = (500, [dot(172, 618, 35), dot(328, 618, 35)])   # U+00A8 diaeresis
    out['¯'] = (500, [[(112, 630), (388, 630)]])               # U+00AF macron
    out['¬'] = (500, [[(85, 425), (415, 425), (415, 255)]])    # U+00AC (for (¬‿¬))
    out['ε'] = (500, [join(
        bez((352, 602), (292, 708), (92, 700), (105, 548), 24),
        qbez((105, 548), (112, 452), (232, 428), 14),
        qbez((232, 428), (112, 404), (105, 308), 14),
        bez((105, 308), (95, 148), (275, 138), (350, 248), 24),
    )])
    out['φ'] = (500, [oval(250, 345, 132, 205, 56), [(250, 655), (250, 5)]])
    out['π'] = (500, [[(85, 585), (415, 585)], [(155, 585), (155, 35)], [(345, 585), (345, 115), (375, 70)]])
    out['∇'] = (500, [[(92, 648), (408, 648), (250, 72), (92, 648)]])
    out['√'] = (500, [[(78, 370), (172, 95), (414, 685)]])
    out['∀'] = (500, [[(95, 18), (250, 665), (405, 18)], [(152, 335), (348, 335)]])  # U+2200 inverted A (for ヽ(・∀・)ノ)
    out['ﾉ'] = (500, [join(bez((335, 680), (305, 485), (228, 315), (132, 185), 22))])   # U+FF89 halfwidth katakana no
    out['｡'] = (500, [('line_r', 26.0, oval(250, 130, 52, 52, 36))])  # U+FF61 halfwidth circle (hollow!)
    out['･'] = (500, [dot(250, 390, 44)])                               # U+FF65 halfwidth middle dot
    out['ﾟ'] = (500, [('line_r', 24.0, oval(320, 635, 44, 44, 32))])  # U+FF9F dakuten circle
    out['ฅ'] = (500, [                                                # U+0E05 Thai cho chan (iconic cat paw!)
        oval(205, 568, 80, 76, 44),
        join([(208, 495), (208, 305)], bez((208, 305), (208, 118), (282, 102), (358, 122), 20),
             bez((358, 122), (420, 138), (430, 200), (424, 268), 16)),
        [(260, 638), (340, 666)],
    ])
    out['๑'] = (500, [                                                # U+0E51 Thai digit one (cat paw pad face)
        oval(215, 345, 102, 170, 48),
        join([(282, 468)], bez((282, 468), (315, 545), (306, 635), (250, 662), 20)),
    ])
    out['و'] = (500, [join(bez((140, 560), (125, 420), (260, 405), (305, 295)),          # U+0648 Arabic waw (raised arm!)
                              bez((305, 295), (335, 195), (255, 120), (165, 125)))])
    out['ʃ'] = (500, [join(bez((348, 645), (312, 742), (168, 722), (170, 568), 20),
                              [(170, 568), (170, 138)],
                              bez((170, 138), (170, -20), (58, -22), (46, 68)))])
    out['ƪ'] = (500, [join(bez((152, 645), (188, 742), (332, 722), (330, 568), 20),
                              [(330, 568), (330, 138)],
                              bez((330, 138), (330, -20), (442, -22), (454, 68)))])

    # ---- Fullwidth (advance = 1000) ----
    def star4(r_out=240.0, r_in=82.0, cx=500.0, cy=405.0):
        pts = []
        for i in range(8):
            ang = math.pi / 2 + i * math.pi / 4
            r = r_out if i % 2 == 0 else r_in
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        return pts

    s4 = star4()
    out['✧'] = (1000, [('line_r', 25.0, s4 + [s4[0]])])       # U+2727 white four-pointed star
    out['✦'] = (1000, [('fillpoly', star4(248, 86))])          # U+2726 black four-pointed star
    # ✿ florette (clean uniform 5-petal outline) & ❀ (solid petal flower silhouette)
    petal_ring = []
    for i in range(5):
        a = math.pi / 2 + i * 2 * math.pi / 5
        px, py = 500 + 165 * math.cos(a), 405 + 165 * math.sin(a)
        petal_ring.append(_Point(px, py).buffer(118, quad_segs=20))
    flower_solid = _union_all(petal_ring, grid_size=0.5)
    out['✿'] = (1000, [('line_r', 30.0, list(flower_solid.exterior.coords))])
    out['❀'] = (1000, [('fillpoly', list(flower_solid.exterior.coords))])
    # Weather / sky cute symbols
    sun_strokes = [('line_r', 36.0, oval(500, 390, 162, 162, 56))]
    for i in range(8):
        a = math.pi / 2 + i * math.pi / 4
        sun_strokes.append(('line_r', 28.0, [
            (500 + 242 * math.cos(a), 390 + 242 * math.sin(a)),
            (500 + 318 * math.cos(a), 390 + 318 * math.sin(a)),
        ]))
    out['☀'] = (1000, sun_strokes)
    from shapely.geometry import LineString as _LineString
    from shapely import BufferCapStyle as _Cap, BufferJoinStyle as _Join
    cloud_base = _LineString([(330, 290), (670, 290)]).buffer(62, cap_style=_Cap.round, join_style=_Join.round, quad_segs=12)
    cloud_humps = [
        _Point(355, 355).buffer(100, quad_segs=20),
        _Point(500, 405).buffer(126, quad_segs=24),
        _Point(645, 355).buffer(100, quad_segs=20),
    ]
    cloud_geom = _union_all([cloud_base] + cloud_humps, grid_size=0.5)
    out['☁'] = (1000, [('fillpoly', list(cloud_geom.exterior.coords))])
    # Umbrella: clean canopy outline (not filled) + graceful J-handle stem, so it never reads as an arrow
    canopy_top = join(bez((175, 430), (210, 675), (790, 675), (825, 430), 32))
    canopy_bot = join(qbez((825, 430), (745, 492), (665, 430), 10),
                      qbez((665, 430), (583, 492), (500, 430), 10),
                      qbez((500, 430), (417, 492), (335, 430), 10),
                      qbez((335, 430), (255, 492), (175, 430), 10))
    out['☂'] = (1000, [
        ('line_r', 34.0, canopy_top + canopy_bot[1:]),
        ('line_r', 28.0, join([(500, 575), (500, 172)], bez((500, 172), (500, 62), (372, 62), (372, 155), 16))),
        ('dot', 500, 668, 24),
    ])
    out['☃'] = (1000, [
        ('line_r', 34.0, oval(500, 205, 168, 140, 56)),
        ('line_r', 34.0, oval(500, 495, 110, 105, 48)),
        ('line_r', 24.0, [(338, 345), (210, 435)]),
        ('line_r', 24.0, [(662, 345), (790, 435)]),
        dot(466, 505, 20), dot(534, 505, 20),
    ])
    cres_l = _Point(500, 405).buffer(252, quad_segs=40).difference(_Point(595, 435).buffer(232, quad_segs=40))
    out['☾'] = (1000, [('fillpoly', list(cres_l.exterior.coords))])   # U+263E last quarter moon (left crescent)
    out['☽'] = (1000, [('fillpoly', [(1000 - x, y) for x, y in list(cres_l.exterior.coords)])])  # U+263D

    # Kaomoji eye / mouth / arm building blocks
    out['◕'] = (1000, [('line_r', 38.0, oval(500, 405, 240, 230, 64)), dot(618, 396, 90)])  # U+25D5 shiny crescent-highlight eye
    out['◡'] = (1000, [qbez((155, 525), (500, 205), (845, 525), 28)])                        # U+25E1 lower arc smile
    out['◠'] = (1000, [qbez((165, 305), (500, 585), (835, 305), 28)])                        # U+25E0 upper arc
    out['⌒'] = (1000, [qbez((160, 345), (500, 565), (840, 345), 28)])                        # U+2312 arc
    out['‿'] = (1000, [qbez((205, 515), (500, 272), (795, 515), 28)])                        # U+203F undertie smile
    out['ヽ'] = (1000, [join(bez((305, 665), (405, 465), (535, 285), (675, 175), 22))])      # U+30FD iteration mark
    out['ヾ'] = (1000, [join(bez((255, 640), (355, 445), (475, 280), (605, 175), 22)),         # U+30FE voiced iteration
                        [(675, 705), (725, 635)], [(755, 725), (805, 655)]])
    out['ー'] = (1000, [[(145, 390), (855, 390)]])                                           # U+30FC prolonged sound mark
    out['￣'] = (1000, [[(88, 760), (912, 760)]])                                            # U+FFE3 fullwidth macron
    out['〃'] = (1000, [[(365, 645), (255, 495)], [(755, 645), (645, 495)]])                  # U+3003 ditto mark
    out['〇'] = (1000, [oval(500, 405, 290, 305, 80)])                                       # U+3007 ideographic zero

    # Kana frequently used in kaomoji
    tsu_body = join(bez((260, 640), (560, 700), (800, 570), (775, 360), 24),
                    bez((775, 360), (755, 200), (610, 125), (455, 135), 20))
    out['つ'] = (1000, [tsu_body])                                                           # U+3064
    s_tsu = join(bez((320, 560), (555, 605), (735, 505), (715, 335), 22),
                 bez((715, 335), (698, 210), (575, 155), (455, 165), 18))
    out['っ'] = (1000, [s_tsu])                                                              # U+3063 small tsu
    out['づ'] = (1000, [tsu_body, dot(770, 735, 36), dot(855, 745, 36)])                     # U+3065 zu
    out['ゆ'] = (1000, [join(bez((340, 575), (365, 705), (505, 705), (525, 560), 20),
                             bez((525, 560), (545, 395), (280, 355), (270, 225), 22),
                             bez((270, 225), (265, 105), (425, 85), (505, 195), 20)), [(505, 640), (505, 95)]])
    return out


def pinyin_defs() -> dict[str, tuple[int, list]]:
    """25 rounded pinyin finals with tone marks (advance = 500).

    a/o/e/u keep base skeleton (top ~505); tone marks centered above with generous
    clearance. On i the dot is removed per pinyin typography. On ü the umlaut dots
    stay and the tone mark sits above them.
    """
    latin = all_latin()
    out: dict[str, tuple[int, list]] = {}

    def tone_stroke(cx: float, tone: int, low_y: float, thick: float = 31.0) -> list:
        """Crisp tone ribbon ('line_r' radius 31 instead of fat body brush), explicit low_y."""
        if tone == 1:
            return ('line_r', thick, [(cx - 72, low_y + 32), (cx + 72, low_y + 32)])
        if tone == 2:
            return ('line_r', thick, [(cx - 44, low_y), (cx + 44, low_y + 74)])
        if tone == 3:
            return ('line_r', thick, [(cx - 58, low_y + 70), (cx, low_y), (cx + 58, low_y + 70)])
        return ('line_r', thick, [(cx - 44, low_y + 74), (cx + 44, low_y)])

    specs = [
        ('a', [(0, 'ā'), (1, 'á'), (2, 'ǎ'), (3, 'à')]),
        ('o', [(0, 'ō'), (1, 'ó'), (2, 'ǒ'), (3, 'ò')]),
        ('e', [(0, 'ē'), (1, 'é'), (2, 'ě'), (3, 'è')]),
        ('i', [(0, 'ī'), (1, 'í'), (2, 'ǐ'), (3, 'ì')]),
        ('u', [(0, 'ū'), (1, 'ú'), (2, 'ǔ'), (3, 'ù')]),
    ]
    for base_ch, variants in specs:
        _, b_strokes = latin[base_ch]
        body = []
        for s in b_strokes:
            if not s:
                continue
            if s[0] == 'dot':
                if base_ch == 'i' and s[2] > 560:
                    continue  # drop i's dot per pinyin convention
                body.append(s)
                continue
            if base_ch == 'i':
                ys = [p[1] for p in s]
                if ys and min(ys) > 560:
                    continue
            body.append(s)
        xs = []
        for s in body:
            if s[0] == 'dot':
                xs.extend([s[1] - s[3], s[1] + s[3]])
            else:
                xs.extend(p[0] for p in s)
        cx = (min(xs) + max(xs)) / 2.0
        for tone_idx, ch in variants:
            t = tone_idx + 1
            # base letter outer top ≈ 549; accent lowest bottom ≥ 595 (>=46 units clearance)
            out[ch] = (500, body + [tone_stroke(cx, t, 626.0)])

    # Bare umlaut u (ü U+00FC) and four toned ü variants
    _, u_strokes = latin['u']
    xs_u = []
    for s in u_strokes:
        if s[0] == 'dot':
            xs_u.extend([s[1] - s[3], s[1] + s[3]])
        else:
            xs_u.extend(p[0] for p in s)
    cxu = (min(xs_u) + max(xs_u)) / 2.0
    out['ü'] = (500, u_strokes + [
        ('dot', cxu - 56.0, 606.0, 32.0),
        ('dot', cxu + 56.0, 606.0, 32.0),
    ])
    for t, ch in enumerate(['ǖ', 'ǘ', 'ǚ', 'ǜ'], 1):
        out[ch] = (500, u_strokes + [
            ('dot', cxu - 56.0, 590.0, 31.0),
            ('dot', cxu + 56.0, 590.0, 31.0),
            # umlaut dot tops at 621; accent lowest bottom >= 665 (44 units clearance)
            tone_stroke(cxu, t, 696.0),
        ])
    return out


def circled_number_geoms() -> dict[str, object]:
    """Circled numbers ①..⑳ (U+2460..U+2473), advance 1000, built with two brush radii.

    Ring radius centerline 342 with R=33 (inner hole radius 309); inner digits use
    R=26 for crisp, non-touching two-digit layouts inside the ring.
    """
    import sys
    from pathlib import Path
    _scripts = str(Path(__file__).resolve().parent.parent / 'scripts')
    if _scripts not in sys.path:
        sys.path.insert(0, _scripts)
    from shapely import BufferCapStyle, BufferJoinStyle, union_all
    from shapely.geometry import LineString

    latin = all_latin()
    ring_pts = oval(500.0, 412.0, 342.0, 342.0, 96)
    ring_geom = LineString(ring_pts).buffer(
        33.0, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=12)

    def digit_geom(ch: str, cx: float, cy: float, sx: float, sy: float, r: float):
        _, strokes = latin[ch]
        parts = []
        for st in strokes:
            if st and st[0] == 'dot':
                from shapely.geometry import Point
                _, dx, dy, dr = st
                nx, ny = cx + (dx - 250) * sx, cy + (dy - 350) * sy
                parts.append(Point(nx, ny).buffer(dr * r / 41.0 * 1.15, quad_segs=12))
                continue
            from brush_engine import smooth_polyline
            pts = [(cx + (p[0] - 250) * sx, cy + (p[1] - 350) * sy) for p in st]
            length = sum(((pts[k][0]-pts[k-1][0])**2 + (pts[k][1]-pts[k-1][1])**2) ** 0.5 for k in range(1, len(pts)))
            if len(pts) < 2 or length < r * 1.9:
                from shapely.geometry import Point
                mx, my = (pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2
                parts.append(Point(mx, my).buffer(r, quad_segs=10))
            else:
                sm = smooth_polyline(pts, simplify_tol=2.0, corner_cut=28.0, closed=False)
                parts.append(LineString(sm).buffer(r, cap_style=BufferCapStyle.round, join_style=BufferJoinStyle.round, quad_segs=10))
        return union_all(parts, grid_size=0.2) if parts else None

    out = {}
    for n in range(1, 21):
        cp = 0x2460 + (n - 1)
        ch = chr(cp)
        if n < 10:
            dg = digit_geom(str(n), 500.0, 412.0, 0.54, 0.54, 27.0)
        else:
            s_n = str(n)
            dg = union_all([
                digit_geom(s_n[0], 382.0, 410.0, 0.50, 0.53, 26.0),
                digit_geom(s_n[1], 618.0, 410.0, 0.50, 0.53, 26.0),
            ], grid_size=0.2)
        out[ch] = union_all([ring_geom, dg], grid_size=0.2)
    return out


def all_extra_chars() -> dict[str, tuple[int, list]]:
    """Full dict of new centerline characters (symbols, fullwidth ASCII, pinyin)."""
    base = all_latin()
    out = fullwidth_ascii(base)
    out.update(symbol_defs())
    out.update(pinyin_defs())
    return out


FULLWIDTH_ASCII_SET = frozenset(fullwidth_ascii(all_latin()).keys())
SYMBOL_ONLY_SET = frozenset(symbol_defs().keys())
PINYIN_SET = frozenset(pinyin_defs().keys())
