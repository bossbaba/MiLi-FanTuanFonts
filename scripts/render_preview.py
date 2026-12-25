#!/usr/bin/env python3
"""Render MiLi-FanTuanFonts v0.8.1 QA preview images using Pillow (local TTF, no installation)."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))

from cat_icons import ICON_META
from cat_glyph_features import CJK_CAT_MODES, QUAN_TRANSFORM_CHARS

TTF = str(ROOT / 'dist' / 'MiLi-FanTuanFonts-Regular.ttf')

# Curated kaomoji strings — all asserted 100% covered by Cat Mono cmap below
KAOMOJI_PRESETS = [
    '(=^・ω・^=)', '(≧▽≦)', '(>ω<)', '(×ω×)', '(^ω^)', '(ฅ´ω`ฅ)',
    '(◕‿◕)', '(=◕ω◕=)', '(◕ω◕)', '(¬‿¬)', '≧◡≦', '(⌒▽⌒)',
    '(´・ω・`)', '♪(´▽｀)', 'ヽ(°▽°)ノ', 'ヾ(≧▽≦*)o', 'ヽ(・∀・)ノ', '(っ´ω`c)',
    '(￣ω￣)', '(ーωー)', '｡ﾟ(ﾟ´ω`ﾟ)ﾟ｡', 'ε=ε=(ノ≧∇≦)ノ', '(´▽`ʃ♡ƪ)', 'ฅ(๑•ω•๑)ฅ',
]


def F(sz):
    return ImageFont.truetype(TTF, sz)


def draw_cat_logo(d, cx, cy, s=1.0):
    def P(dx, dy):
        return cx + dx * s, cy + dy * s
    d.polygon([P(-90, -40), P(-95, -130), P(-25, -85)], fill=(38, 40, 44))
    d.polygon([P(90, -40), P(95, -130), P(25, -85)], fill=(38, 40, 44))
    d.ellipse([cx - 100 * s, cy - 100 * s, cx + 100 * s, cy + 85 * s], fill=(38, 40, 44))
    for ex in (-36, 36):
        d.ellipse([cx + ex * s - 9 * s, cy - 28 * s - 9 * s, cx + ex * s + 9 * s, cy - 28 * s + 9 * s], fill=(255, 253, 250))
    d.ellipse([cx - 10 * s, cy - 4 * s, cx + 10 * s, cy + 10 * s], fill=(245, 180, 178))


def _sf(sz):
    return ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', sz)


def assert_covered(s, cmap, allow_space_newline=True):
    bad = [c for c in s if ord(c) not in cmap and not (allow_space_newline and c in ' \n')]
    assert not bad, f'Characters missing from cmap in sample: {bad}'


def main():
    from fontTools.ttLib import TTFont
    cmap = TTFont(TTF).getBestCmap()
    dist = ROOT / 'dist'
    ink = (38, 40, 44)
    soft = (120, 110, 112)
    bg = (252, 250, 247)

    chars_all = (ROOT / 'src' / 'charlist.txt').read_text(encoding='utf-8').strip()
    # 1. Hero card
    W, H = 1900, 1280
    im = Image.new('RGB', (W, H), bg)
    d = ImageDraw.Draw(im)
    d.ellipse([70, 50, 290, 270], fill=(244, 233, 226))
    d.ellipse([1600, 960, 1820, 1180], fill=(236, 241, 232))
    d.rounded_rectangle([180, 100, 1720, 1150], radius=48, fill=(255, 253, 250), outline=(236, 226, 219), width=3)
    d.text((960, 255), 'MiLi-FanTuanFonts', font=F(132), fill=(34, 34, 38), anchor='mm')
    draw_cat_logo(d, 960, 505, 1.0)
    d.text((960, 715), '萌 喵 酱', font=F(152), fill=ink, anchor='mm')
    d.text((960, 890), '方寸之间 · 字有天地', font=F(84), fill=(86, 80, 78), anchor='mm')
    d.text((960, 1020), f'软萌传神圆体 · {len(chars_all)} 字全收录 v0.8.1', font=F(42), fill=(150, 138, 134), anchor='mm')
    im.save(dist / 'preview-hero.png')

    # 2. Latin, digits, punctuation and code
    im = Image.new('RGB', (2100, 1350), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text((70, 40), 'MiLi-FanTuanFonts v0.8.1 — Original Rounded Latin / Digits / Punctuation', font=F(36), fill=soft)
    rows = [
        ('ABCDEFGHIJKLMNOPQRSTUVWXYZ', 112),
        ('abcdefghijklmnopqrstuvwxyz', 112),
        ('0123456789', 112),
        ('!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~', 86),
    ]
    for i, (row, sz) in enumerate(rows):
        d.text((80, 120 + i * 155), row, font=F(sz), fill=ink)
    d.line([(70, 765), (2030, 765)], fill=(230, 230, 230), width=2)
    d.text((80, 800), 'The quick brown fox jumps over the lazy cat.', font=F(60), fill=ink)
    d.text((80, 905), 'Pack my box with five dozen liquor jugs. 0123456789', font=F(56), fill=ink)
    d.text((80, 1020), 'def cat_paw(x: int = 42) -> str:', font=F(48), fill=(70, 80, 160))
    d.text((80, 1100), '    return f"meow {x}" != "woof" && (x >= 10)', font=F(48), fill=(70, 80, 160))
    line = '萌喵酱 猫咪可爱 平安喜乐 心想事成 苹果草莓牛奶'
    assert_covered(line, cmap)
    d.text((80, 1205), line, font=F(56), fill=ink)
    im.save(dist / 'preview-latin.png')

    # 3. All CJK glyphs grid
    chars = chars_all
    cols = 50
    rows_n = math.ceil(len(chars) / cols)
    cell = 42
    im = Image.new('RGB', (cols * cell + 60, rows_n * cell + 100), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text((30, 22), f'MiLi-FanTuanFonts v0.8.1 — All {len(chars)} Simplified CJK Glyphs (Grade-1 3500 + 41 extras)', font=F(30), fill=soft)
    f_grid = F(29)
    for idx, ch in enumerate(chars):
        r, c = divmod(idx, cols)
        x, y = 30 + c * cell, 80 + r * cell
        d.rectangle([x, y, x + cell, y + cell], outline=(241, 237, 234), width=1)
        d.text((x + cell / 2, y + cell / 2 + 1), ch, font=f_grid, fill=ink, anchor='mm')
    im.save(dist / 'preview-cjk-grid.png')
    (dist / 'preview-300-grid.png').unlink(missing_ok=True)

    # 4. Text & mixed script showcase
    im = Image.new('RGB', (1960, 1120), bg)
    d = ImageDraw.Draw(im)
    d.text((70, 40), f'MiLi-FanTuanFonts v0.8.1 文案与混排测试（官方一级 3500 字全收录 · 共 {len(chars)} 汉字）', font=_sf(36), fill=soft)
    lines = [
        '萌喵酱，今天也要元气满满！猫咪软软糯糯最可爱。',
        '冬天喝杯热奶茶，吃一口草莓蛋糕和苹果冰淇淋。',
        '我们一起追蝴蝶、数星星，把温柔写进字里行间。',
        '新年快乐！祝你心想事成、平安喜乐、万事胜意。',
    ]
    for ln in lines:
        assert_covered(ln, cmap)
    for i, ln in enumerate(lines):
        d.text((80, 125 + i * 132), ln, font=F(70), fill=ink)
    mix = '中 English 123：猫咪 paws = 4；MiLi-FanTuanFonts v0.8.1 Q o O (≧▽≦)'
    assert_covered(mix, cmap)
    d.text((80, 655), mix, font=F(48), fill=(80, 92, 150))
    py_demo = 'māo miāo 猫咪拼音：mā má mǎ mà lǜ ǖ ǘ ǚ ǜ ①②③④⑤⑩⑳'
    assert_covered(py_demo, cmap)
    d.text((80, 750), py_demo, font=F(46), fill=(96, 78, 125))
    km_demo = '  '.join(KAOMOJI_PRESETS[:4])
    assert_covered(km_demo, cmap)
    d.text((80, 838), km_demo, font=F(38), fill=(150, 96, 92))
    d.text((80, 945), '未收录字彩蛋（自动变为小猫头）：', font=_sf(32), fill=soft)
    pool = [chr(cp) for cp in range(0x4E00, 0x9FA0) if cp not in cmap]
    demo_miss = pool[::len(pool)//8][:6][:4]
    d.text((665, 922), ''.join(demo_miss), font=F(68), fill=(150, 120, 115))
    im.save(dist / 'preview-text.png')
    print('Saved hero / latin / cjk-grid / text PNGs to', dist)


def render_cat_extras():
    """Render native cat-feature characters, 32 cat icons and symbols/kaomoji sheets."""
    from fontTools.ttLib import TTFont
    cmap = TTFont(TTF).getBestCmap()
    chars = (ROOT / 'src' / 'charlist.txt').read_text(encoding='utf-8').strip()
    dist = ROOT / 'dist'
    ink = (38, 40, 44)
    soft = (130, 112, 105)
    bg = (252, 250, 247)

    def group_chars(*modes):
        return ''.join(ch for ch in chars if CJK_CAT_MODES.get(ch) in modes)

    groups = [
        ('英雄字形「猫」母版（犭 卷猫尾 + 艹 实心猫耳 + 田 猫脸胡须）', '猫喵狗狮猴猜独狭狈'),
        ('犭 旁卷猫尾（沿用「猫」字左半蜷坐猫尾骨架）', ''.join(ch for ch in chars if ch in QUAN_TRANSFORM_CHARS)),
        ('竹字头 / 两点猫耳（顶部成对点撇化作圆润猫耳）', group_chars('ear_dots')),
        ('右下普适上翘猫尾尖（笔画末端自然上卷，零碰撞筛选）', group_chars('tail_pose')),
        ('囗框猫耳 + 两侧弯胡须（外框变猫圆脸）', group_chars('frame')),
        ('宝盖 / 穴 / 冖 头顶圆润猫耳（宀 点化作眉间小绒球）', group_chars('roof')),
        ('草字头猫耳（艹 两竖化作圆润猫耳，下方字形不受挤压）', group_chars('cao_ears')),
        ('走之 / 底部猫尾巴（右下自然上翘成软尾巴）', group_chars('tail_right')),
        ('乚 弯钩卷猫尾（右下钩尖上卷成小尾巴）', group_chars('tail_wan')),
        ('巴 / 乚 底部卷猫尾（把爸色包泡抱跑饱…）', group_chars('tail_ba')),
        ('猫爪肉球 & 猫耳胡须框 & 田字胡须 & 酱尾 & 喵猫胡须', '口日田酱喵猫'),
        ('猫耳猫咪脸字母 o / O 与卷猫尾 Q', None),
    ]
    cols = 8
    cw, chh = 238, 232
    CAP = 48
    show_lists = [(cs[:CAP] if (cs and len(cs) > CAP + 16) else cs) for _, cs in groups]
    heights = []
    for s_cs in show_lists:
        rows = math.ceil(len(s_cs) / cols) if s_cs else 1
        heights.append(62 + rows * chh + 26)
    all_cat_set = set(CJK_CAT_MODES.keys()) | QUAN_TRANSFORM_CHARS
    small_rows = math.ceil(len(all_cat_set) / 40)
    total_h = 110 + sum(heights) + 150 + small_rows * 56 + 60
    im = Image.new('RGB', (2040, total_h), bg)
    d = ImageDraw.Draw(im)
    d.text((60, 30), f'MiLi-FanTuanFonts v0.8.1 — {len(all_cat_set)} 个汉字原生内置猫咪姿态（猫耳 / 胡须 / 猫尾 / 爪印，直接打字即有）', font=_sf(38), fill=ink)
    y = 105
    for (title, cs), s_cs, gh in zip(groups, show_lists, heights):
        suffix = f'（共 {len(cs)} 字，卡片展示前 {len(s_cs)} 字；下方 28px 行列出全部）' if cs and len(cs) > len(s_cs) else f'（{len(cs) if cs else 2} 字/组）'
        d.text((65, y), f'{title}{suffix}', font=_sf(28), fill=soft)
        y0 = y + 54
        if s_cs:
            for i, ch in enumerate(s_cs):
                r, c = divmod(i, cols)
                x = 65 + c * (cw + 10)
                yy = y0 + r * chh
                d.rounded_rectangle([x, yy, x + cw - 8, yy + chh - 10], radius=20, fill=(255, 253, 250), outline=(236, 226, 219), width=2)
                d.text((x + (cw - 8) / 2, yy + (chh - 10) / 2 - 2), ch, font=F(146), fill=ink, anchor='mm')
        else:
            d.text((85, y0 + 56), 'o   O   Q      meow meow', font=F(118), fill=ink)
        y += gh

    d.line([(60, y + 6), (1980, y + 6)], fill=(232, 220, 214), width=2)
    d.text((60, y + 24), '原生猫字 28px 小字号实测（全部原生猫字逐行列出，缩放后依然字字清晰可辨）：', font=_sf(26), fill=soft)
    all_cat = ''.join(sorted(all_cat_set, key=lambda c: ord(c)))
    for r in range(small_rows):
        d.text((65, y + 72 + r * 56), all_cat[r * 40:(r + 1) * 40], font=F(28), fill=ink)
    im.save(dist / 'preview-glyph-cat-features.png')

    # Original cat icons gallery (dynamic count, currently 34 incl. Mili & Fantuan)
    n_icons = len(ICON_META)
    icon_rows = math.ceil(n_icons / 8)
    pua_rows = math.ceil(n_icons / 8)
    pu_top = 96 + icon_rows * 308 + 24
    total_icon_h = pu_top + 70 + pua_rows * 80 + 40
    im = Image.new('RGB', (2040, total_icon_h), bg)
    d = ImageDraw.Draw(im)
    d.text((60, 26), f'MiLi-FanTuanFonts v0.8.1 — {n_icons} 枚原创猫咪图标（U+E000–E021，末两枚为米粒/饭团专属，支持 dlig）', font=_sf(36), fill=ink)
    for i, (cp, label, trig) in enumerate(ICON_META):
        r, c = divmod(i, 8)
        x, y = 45 + c * 248, 96 + r * 308
        is_bespoke = cp in (0xE020, 0xE021)
        d.rounded_rectangle([x, y, x + 232, y + 290], radius=22,
                            fill=(255, 246, 228) if is_bespoke else (255, 253, 250),
                            outline=(232, 190, 105) if is_bespoke else (235, 225, 218), width=3 if is_bespoke else 2)
        d.text((x + 116, y + 118), chr(cp), font=F(158), fill=ink, anchor='mm')
        d.text((x + 116, y + 230), label, font=_sf(21), fill=ink, anchor='mm')
        d.text((x + 116, y + 264), f'{trig} U+{cp:04X}', font=_sf(12 if is_bespoke else 14), fill=soft, anchor='mm')
    d.text((60, pu_top), 'PUA 图标字符直接输入效果（开启 dlig 后对应暗号也会自动变成这些图标）：', font=_sf(25), fill=soft)
    for k in range(pua_rows):
        row_cps = [cp for cp, _, _ in ICON_META[k * 8:(k + 1) * 8]]
        d.text((70, pu_top + 50 + k * 80), '   '.join(chr(cp) for cp in row_cps), font=F(56), fill=ink)
    im.save(dist / 'preview-cat-icons.png')

    # Symbols, fullwidth ASCII, pinyin, circled numbers & kaomoji sheet
    W = 1960
    top_blocks = [
        ('全角字母数字与标点示例（全角 1em）', 'ＡＢＣＸＹＺ ａｂｃｘｙｚ ０１２３４５６７８９ ＃＠＆＊', 48),
        ('半角数学 / 西文符号（半角 0.5em）', '¥ ° ± × ÷ ≠ ≤ ≥ ≈ ∞ ✓ ✕ €', 54),
        ('原创全角装饰符号（全角 1em）', '★ ☆ ♡ ♥ ♪ ♫ ○ ● ◎ △ ▽ ← → ↑ ↓ ↔ 〔〕 ノ', 54),
        ('v0.6 新增颜文字五官与可爱装饰符号（全角 1em）', '✧ ✦ ✿ ❀ ☀ ☁ ☂ ☃ ☽ ☾ ◕ ◡ ◠ ⌒ ‿ ヽ ヾ つ っ づ ゆ 〇 〃', 48),
        ('v0.6 新增半角颜文字零件（半角 0.5em）', '´ • ¨ ¯ ¬ ε φ π ∀ ∇ √ ฅ ๑ و ʃ ƪ ﾉ ｡ ･ ﾟ', 48),
        ('拼音声调韵母（半角 0.5em，i 去点、ü 保点，声调独立细笔刷不碰点）', 'ā á ǎ à  ō ó ǒ ò  ē é ě è  ī í ǐ ì  ū ú ǔ ù  ü ǖ ǘ ǚ ǜ', 48),
        ('带圈数字（全角 1em）与拼音乐趣示例', '① ② ③ ④ ⑤ ⑥ ⑦ ⑧ ⑨ ⑩  ⑪ ⑫ ⑬ ⑭ ⑮ ⑯ ⑰ ⑱ ⑲ ⑳   māo miāo', 46),
    ]
    km_cols = 4
    km_rows = math.ceil(len(KAOMOJI_PRESETS) / km_cols)
    blocks_h = sum(112 for _ in top_blocks)
    total_h = 170 + blocks_h + 95 + km_rows * 148 + 120 + 560
    im = Image.new('RGB', (W, total_h), bg)
    d = ImageDraw.Draw(im)
    d.text((60, 30), 'MiLi-FanTuanFonts v0.8.1 — 全角字符 · 拼音声调 · 带圈数字 · 颜文字符号库', font=_sf(40), fill=ink)
    d.text((60, 98), '所有符号严格分半角 0.5em / 全角 1em 两档等宽，直接输入 Unicode 即可显示，颜文字无需任何连字。', font=_sf(25), fill=soft)

    y = 165
    for label, s, sz in top_blocks:
        assert_covered(s, cmap)
        d.text((60, y), label, font=_sf(24), fill=soft)
        d.text((60, y + 34), s, font=F(sz), fill=ink)
        y += 112

    y += 10
    d.line([(60, y), (1900, y)], fill=(232, 220, 214), width=2)
    d.text((60, y + 18), f'直接打字即可输出的颜文字（{len(KAOMOJI_PRESETS)} 组精选，100% 本字体覆盖、零回退）：', font=_sf(28), fill=ink)
    for i, km in enumerate(KAOMOJI_PRESETS):
        assert_covered(km, cmap)
        r, c = divmod(i, km_cols)
        x = 60 + c * 462
        yy = y + 72 + r * 148
        d.rounded_rectangle([x, yy, x + 438, yy + 124], radius=20, fill=(255, 255, 255), outline=(238, 226, 220), width=2)
        d.text((x + 219, yy + 62), km, font=F(44), fill=ink, anchor='mm')
    y += 72 + km_rows * 148 + 24

    d.text((60, y), '开启「dlig」后输入 [wand] / [ghost] / [dango] / [pudding] 等暗号会自动替换为 32 枚猫咪图标。', font=_sf(25), fill=soft)
    for i, cp in enumerate([0xE018, 0xE019, 0xE01F, 0xE01C]):
        x = 140 + i * 430
        d.rounded_rectangle([x, y + 52, x + 330, y + 520], radius=24, fill=(255, 255, 255), outline=(238, 226, 220), width=2)
        d.text((x + 165, y + 220), chr(cp), font=F(220), fill=ink, anchor='mm')
        lbl = {0xE018: '[wand] 魔法棒', 0xE019: '[ghost] 小幽灵', 0xE01F: '[dango] 猫团子', 0xE01C: '[stretch] 伸懒腰'}[cp]
        d.text((x + 165, y + 475), lbl, font=_sf(23), fill=soft, anchor='mm')
    im.save(dist / 'preview-symbols-kaomoji.png')
    print('Saved cat-features / 32-icons / symbols-pinyin-kaomoji sheets to', dist)


def render_mili_fantuan_sheet():
    """Bespoke golden-shaded warm poster for the owner's two cats 米粒 and 饭团."""
    from fontTools.ttLib import TTFont
    cmap = TTFont(TTF).getBestCmap()
    dist = ROOT / 'dist'
    ink = (52, 42, 36)
    gold = (198, 134, 44)
    soft = (138, 106, 74)
    W, H = 1680, 1460
    im = Image.new('RGB', (W, H), (255, 247, 232))
    d = ImageDraw.Draw(im)
    d.ellipse([40, 30, 260, 250], fill=(250, 224, 178))
    d.ellipse([1440, 1180, 1680, 1440], fill=(247, 226, 192))
    d.rounded_rectangle([60, 50, W - 60, H - 50], radius=48, fill=(255, 252, 246), outline=(238, 210, 158), width=4)

    d.text((W // 2, 132), '米粒  &  饭团', font=F(104), fill=ink, anchor='mm')
    assert_covered('米粒', cmap)
    d.text((W // 2, 232), '两只可爱的金渐层混种小宝贝 · MiLi-FanTuanFonts 专属定制', font=_sf(32), fill=gold, anchor='mm')

    cards = [
        (110, 0xE020, '米 粒', '金渐层包子脸猫猫头', '头顶一粒小米呆毛 · 高光圆眼 · 腮红胡须', 'U+E020  |  暗号：米粒 或 [mili]'),
        (880, 0xE021, '饭 团', '三角饭团小猫', '圆滚滚饭团身 · 包着海苔腰带 · 同款圆眼', 'U+E021  |  暗号：饭团 或 [fantuan]'),
    ]
    for x, cp, name_txt, title_txt, desc_txt, trig_txt in cards:
        assert cp in cmap
        d.rounded_rectangle([x, 292, x + 690, 952], radius=34, fill=(255, 246, 227), outline=(240, 204, 136), width=3)
        d.text((x + 345, 452), chr(cp), font=F(236), fill=ink, anchor='mm')
        d.text((x + 345, 650), name_txt, font=F(112), fill=ink, anchor='mm')
        d.text((x + 345, 748), title_txt, font=_sf(30), fill=gold, anchor='mm')
        d.text((x + 345, 802), desc_txt, font=_sf(23), fill=soft, anchor='mm')
        d.text((x + 345, 876), trig_txt, font=_sf(22), fill=(96, 74, 58), anchor='mm')

    s1 = '金渐层 米粒 饭团 猫咪可爱'
    s2 = '平安喜乐 软软糯糯 心想事成'
    for s in (s1, s2):
        assert_covered(s, cmap)
    d.text((W // 2, 1044), s1, font=F(68), fill=ink, anchor='mm')
    d.text((W // 2, 1142), s2, font=F(56), fill=(112, 84, 64), anchor='mm')

    d.rounded_rectangle([130, 1216, W - 130, 1378], radius=24, fill=(250, 241, 224))
    d.text((W // 2, 1258), '汉字「米 粒 饭 团」：「饭」带软猫尾卷、「团」带猫耳胡须，小字号也清晰。', font=_sf(25), fill=soft, anchor='mm')
    d.text((W // 2, 1308), '专属图标：直接输入 U+E020 / U+E021；或开启 dlig 后打「米粒」「饭团」「[mili]」「[fantuan]」。', font=_sf(24), fill=soft, anchor='mm')
    d.text((W // 2, 1348), '默认 dlig 关闭，不影响正常写汉字与代码。', font=_sf(22), fill=(166, 138, 110), anchor='mm')

    im.save(dist / 'preview-mili-fantuan.png')
    print('Saved bespoke preview-mili-fantuan.png')


if __name__ == '__main__':
    main()
    render_cat_extras()
    render_mili_fantuan_sheet()
