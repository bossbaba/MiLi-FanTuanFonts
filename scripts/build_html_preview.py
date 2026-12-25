#!/usr/bin/env python3
"""Generate self-contained cat-mono-preview.html for Cat Mono v0.4 (base64 WOFF2 embedded)."""
from __future__ import annotations

import base64
import json
from pathlib import Path

from fontTools.ttLib import TTFont
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))
from cat_icons import ICON_META as CAT_ICON_META
from cat_glyph_features import CJK_CAT_MODES, QUAN_TRANSFORM_CHARS

ICONS_META = [{'cp': cp, 'name': name, 'trig': trig} for cp, name, trig in CAT_ICON_META]
OUT = ROOT / 'cat-mono-preview.html'

KAOMOJI_LIST = [
    '(=^・ω・^=)', '(≧▽≦)', '(>ω<)', '(×ω×)', '(^ω^)', '(ฅ´ω`ฅ)',
    '(◕‿◕)', '(=◕ω◕=)', '(◕ω◕)', '(¬‿¬)', '≧◡≦', '(⌒▽⌒)',
    '(´・ω・`)', '♪(´▽｀)', 'ヽ(°▽°)ノ', 'ヾ(≧▽≦*)o', 'ヽ(・∀・)ノ', '(っ´ω`c)',
    '(￣ω￣)', '(ーωー)', '｡ﾟ(ﾟ´ω`ﾟ)ﾟ｡', 'ε=ε=(ノ≧∇≦)ノ', '(´▽`ʃ♡ƪ)', 'ฅ(๑•ω•๑)ฅ',
]

PHRASES = [
    '米粒和饭团是两只金渐层小猫咪，软软糯糯最可爱。\n方 寸 之 间 · 字 有 天 地\n字家安定宁它客空室宫 · 国圆回因团园图 · 道过还进通这',
    '冬日喝杯热奶茶，吃一口草莓蛋糕和苹果冰淇淋。\n春天追蝴蝶，夏夜数星星，把温柔写进字里行间。\n新年快乐！祝你心想事成、平安喜乐、万事胜意。',
    'Cat Mono: meow meow! o O Q\nThe quick brown fox jumps over the lazy cat.\nPack my box with five dozen liquor jugs. 0123456789',
    'def cat_paw(x: int = 42) -> str:\n    meow = "meow" != "woof"\n    return f"{meow}: {x >= 10}" && (x <= 100)\n// 猫咪 paws = 4；猫宁早安！',
    '=^.^=  ^w^  u_u  *<3*\n[paw] [wink] [dango] [wand]\n[pudding] [ghost] [stretch]\n猫咪：可爱！',
    '(=^・ω・^=)  (≧▽≦)  (ฅ´ω`ฅ)\n(◕‿◕)  (´・ω・`)  ヽ(・∀・)ノ\n★ ☆ ♡ ♥ ✧ ✦ ✿ ❀ ☀ ☁ ☂ ☃ ☽ ☾',
    'māo miāo 猫咪学拼音：\nmā má mǎ mà · nǐ hǎo · lǜ sè\nǖ ǘ ǚ ǜ ü  ü\n第①步：抱猫；第⑳步：睡觉！',
    '米粒 饭团 金渐层小可爱\n（默认显示正常汉字；开启 dlig 后「米粒」「饭团」会变成专属小猫图标！）\n[mili] [fantuan]',
]


def main():
    woff2 = (ROOT / 'dist' / 'MiLi-FanTuanFonts-Regular.woff2').read_bytes()
    b64 = base64.b64encode(woff2).decode('ascii')
    f = TTFont(str(ROOT / 'dist' / 'MiLi-FanTuanFonts-Regular.ttf'))
    cmap_cps = sorted(f.getBestCmap().keys())
    cmap_set = set(cmap_cps)
    chars = (ROOT / 'src' / 'charlist.txt').read_text(encoding='utf-8').strip()
    orig300 = (ROOT / 'data' / 'orig_300.txt').read_text(encoding='utf-8').strip()
    assert len(chars) == 3541 and len(orig300) == 300
    yiji_lines = (ROOT / 'data' / 'yiji_3500.txt').read_text(encoding='utf-8').splitlines()
    yiji = [ln.strip() for ln in yiji_lines if ln.strip() and not ln.startswith('#')]
    assert len(yiji) == 3500 and all(c in chars for c in yiji)
    extras_count = len([c for c in chars if c not in set(yiji)])

    for idx, p in enumerate(PHRASES):
        missing = [c for c in p if c != '\n' and ord(c) not in cmap_set]
        assert not missing, f'Preset {idx} has missing chars: {missing}'
    for km in KAOMOJI_LIST:
        assert all(ord(c) in cmap_set for c in km), f'Kaomoji not fully covered: {km}'
    for icon_cp in (0xE020, 0xE021):
        assert icon_cp in cmap_set

    # Fullwidth ASCII showcase string
    fw_show = ''.join(chr(cp) for cp in range(0xFF10, 0xFF1A)) + ' ' + \
        ''.join(chr(cp) for cp in range(0xFF21, 0xFF3B)) + ' ' + \
        ''.join(chr(cp) for cp in range(0xFF41, 0xFF5B))
    assert all(ord(c) in cmap_set or c == ' ' for c in fw_show)

    cat_chars = ''.join(ch for ch in chars if ch in CJK_CAT_MODES or ch in QUAN_TRANSFORM_CHARS)

    (ROOT / 'dist' / 'MiLi-FanTuanFonts.css').write_text(
        "@font-face {\n  font-family: 'MiLi-FanTuanFonts';\n  src: url('./MiLi-FanTuanFonts-Regular.woff2') format('woff2'),\n"
        "       url('./MiLi-FanTuanFonts-Regular.ttf') format('truetype');\n  font-weight: 400;\n  font-style: normal;\n  font-display: swap;\n}\n",
        encoding='utf-8',
    )

    html = TEMPLATE
    replacements = {
        '__FONT_B64__': b64,
        '__CHARLIST_JSON__': json.dumps(chars, ensure_ascii=False),
        '__YIJI_JSON__': json.dumps(yiji, ensure_ascii=False),
        '__EXTRAS_COUNT__': str(extras_count),
        '__ORIG300_JSON__': json.dumps(orig300, ensure_ascii=False),
        '__CATSET_JSON__': json.dumps(sorted(ord(c) for c in cat_chars)),
        '__CAT_COUNT__': str(len(cat_chars)),
        '__FW_SHOW__': fw_show,
        '__KAOMOJI_JSON__': json.dumps(KAOMOJI_LIST, ensure_ascii=False),
        '__CMAP_JSON__': json.dumps(cmap_cps),
        '__PRESETS_JSON__': json.dumps(PHRASES, ensure_ascii=False),
        '__ICONS_JSON__': json.dumps(ICONS_META, ensure_ascii=False),
        '__CJK_COUNT__': str(len(chars)),
        '__CMAP_COUNT__': str(len(cmap_cps)),
        '__GLYPH_COUNT__': str(f['maxp'].numGlyphs),
        '__ICON_COUNT__': str(len(ICONS_META)),
        '__ROOF_COUNT__': str(sum(1 for m in CJK_CAT_MODES.values() if m == 'roof')),
        '__TAIL_RIGHT_COUNT__': str(sum(1 for m in CJK_CAT_MODES.values() if m == 'tail_right')),
        '__TAIL_BA_COUNT__': str(sum(1 for m in CJK_CAT_MODES.values() if m == 'tail_ba')),
        '__SHOW_ROOF__': ' '.join(ch for ch in chars if CJK_CAT_MODES.get(ch) == 'roof'),
        '__SHOW_TAIL_RIGHT__': ' '.join(ch for ch in chars if CJK_CAT_MODES.get(ch) == 'tail_right'),
        '__SHOW_TAIL_BA__': ' '.join(ch for ch in chars if CJK_CAT_MODES.get(ch) == 'tail_ba'),
        '__CAO_COUNT__': str(sum(1 for m in CJK_CAT_MODES.values() if m == 'cao_ears')),
        '__TAIL_WAN_COUNT__': str(sum(1 for m in CJK_CAT_MODES.values() if m == 'tail_wan')),
        '__SHOW_CAO__': ' '.join([ch for ch in chars if CJK_CAT_MODES.get(ch) == 'cao_ears'][:32]),
        '__SHOW_TAIL_WAN__': ' '.join([ch for ch in chars if CJK_CAT_MODES.get(ch) == 'tail_wan'][:32]),
        '__EAR_DOTS_COUNT__': str(sum(1 for m in CJK_CAT_MODES.values() if m == 'ear_dots')),
        '__TAIL_POSE_COUNT__': str(sum(1 for m in CJK_CAT_MODES.values() if m == 'tail_pose')),
        '__QUAN_COUNT__': str(len(QUAN_TRANSFORM_CHARS)),
        '__SHOW_EAR_DOTS__': ' '.join([ch for ch in chars if CJK_CAT_MODES.get(ch) == 'ear_dots'][:32]),
        '__SHOW_TAIL_POSE__': ' '.join([ch for ch in chars if CJK_CAT_MODES.get(ch) == 'tail_pose'][:32]),
        '__SHOW_QUAN__': ' '.join(ch for ch in chars if ch in QUAN_TRANSFORM_CHARS),
    }
    for k, v in replacements.items():
        html = html.replace(k, v)
    OUT.write_text(html, encoding='utf-8')
    print('Wrote', OUT, f'({OUT.stat().st_size/1024:.0f} KB)')


TEMPLATE = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MiLi-FanTuanFonts v0.8.1 — 「猫」字英雄字形 · 大多数字形猫咪姿态升级 · 米粒饭团专属彩蛋</title>
<style>
@font-face {
  font-family: 'MiLi-FanTuanFonts';
  src: url(data:font/woff2;base64,__FONT_B64__) format('woff2');
  font-weight: 400;
  font-style: normal;
}
:root {
  --bg: #fbf7f3;
  --card: #fffdfb;
  --ink: #2c2b2f;
  --sub: #857b78;
  --line: #efe5de;
  --accent: #e8877a;
  --accent-soft: #f9e8e3;
  --mint: #e7f1ea;
}
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--bg); color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
  line-height: 1.6;
}
.wrap { max-width: 1220px; margin: 0 auto; padding: 36px 24px 80px; }
header.top { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px; margin-bottom: 24px; }
h1 { margin: 0; font-size: 34px; letter-spacing: 0.5px; }
.badge { display: inline-block; background: var(--accent-soft); color: #c46456; border-radius: 999px; padding: 4px 14px; font-size: 14px; font-weight: 600; margin-left: 10px; vertical-align: middle; }
.sub { color: var(--sub); font-size: 14px; margin-top: 6px; }
.btn {
  border: 1px solid var(--line); background: #fff; color: var(--ink);
  padding: 8px 15px; border-radius: 12px; font-size: 14px; cursor: pointer; transition: .15s;
}
.btn:hover { border-color: var(--accent); background: #fff7f4; }
.btn.active { background: var(--accent); color: #fff; border-color: var(--accent); }
.btn.primary { background: var(--ink); color: #fff; border-color: var(--ink); }
.btn.primary:hover { background: #45434a; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 26px; padding: 28px 32px; margin-bottom: 24px; box-shadow: 0 8px 28px rgba(90, 65, 50, 0.04); }
.card h2 { margin: 0 0 6px; font-size: 20px; }
.card p.note { margin: 0 0 18px; color: var(--sub); font-size: 14px; }
.catfont { font-family: 'MiLi-FanTuanFonts', monospace; }

.hero-wrap { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; align-items: stretch; }
@media (max-width: 860px) { .hero-wrap { grid-template-columns: 1fr; } }
.hero-card {
  position: relative; background: #fffefa; border: 2px solid #f0e4dc; border-radius: 36px;
  padding: 40px 20px 34px; text-align: center; overflow: hidden;
}
.hero-card::before { content: ''; position: absolute; width: 140px; height: 140px; border-radius: 50%; background: #f7ebe3; left: -30px; top: -30px; z-index: 0; }
.hero-card::after { content: ''; position: absolute; width: 150px; height: 150px; border-radius: 50%; background: #eaf2ea; right: -30px; bottom: -30px; z-index: 0; }
.hero-inner { position: relative; z-index: 1; }
.hero-title { font-size: 56px; line-height: 1.2; letter-spacing: 0; }
.hero-main { font-size: 78px; margin-top: 18px; letter-spacing: 10px; }
.hero-sub { font-size: 40px; color: #5e5653; margin-top: 16px; }
.hero-tag { font-size: 22px; color: #a29490; margin-top: 18px; }

.spec-list { display: flex; flex-direction: column; gap: 12px; }
.spec-item { background: #fbf6f2; border-radius: 16px; padding: 14px 18px; font-size: 14px; color: #5c5350; }
.spec-item b { color: var(--ink); }
.links a { color: #c46456; text-decoration: none; font-weight: 600; margin-right: 18px; font-size: 14px; }

.toolbar { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 14px; }
.toolbar label { font-size: 13px; color: var(--sub); display: flex; align-items: center; gap: 6px; }
#editor {
  font-size: 48px; line-height: 1.75; min-height: 230px; padding: 26px 30px;
  border: 2px dashed #ecd9cf; border-radius: 20px; background: #fff; outline: none;
  white-space: pre-wrap; word-break: break-all; transition: background .2s, color .2s;
}
#editor:focus { border-color: var(--accent); }
#editor.grid-on {
  background-image: linear-gradient(to right, rgba(232, 135, 122, 0.16) 1px, transparent 1px);
  background-size: 0.5em 100%;
  background-position: 30px 0;
}
#editor.dark { background-color: #24232a; color: #f7f2ec; }
.stats { margin-top: 12px; font-size: 13px; color: var(--sub); display: flex; flex-wrap: wrap; gap: 18px; }
.miss-pill { display: inline-block; background: var(--accent-soft); border-radius: 8px; padding: 0 6px; margin: 2px; color: #b65c4f; }

.cat-rows { display: flex; flex-direction: column; gap: 10px; }
.cat-row { display: flex; flex-wrap: wrap; align-items: center; gap: 18px; background: #fdf8f4; border-radius: 16px; padding: 10px 18px; }
.cat-label { font-size: 14px; color: #8b6e64; font-weight: 600; min-width: 185px; }
.cat-demo { font-size: 42px; line-height: 1.45; letter-spacing: 2px; flex: 1; min-width: 280px; }
.bespoke-card { background: #fff5df; border: 1px solid #eed29c; border-radius: 26px; padding: 26px 32px; margin-bottom: 24px; box-shadow: 0 8px 28px rgba(160, 112, 40, 0.06); }
.bespoke-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-top: 14px; }
@media (max-width: 760px) { .bespoke-grid { grid-template-columns: 1fr; } }
.bespoke-item { background: #fffdf8; border: 1px solid #f1d9ab; border-radius: 20px; padding: 20px; text-align: center; }
.bespoke-icon { font-size: 110px; line-height: 1.2; }
.bespoke-name { font-size: 58px; line-height: 1.3; margin-top: 6px; }
.cat-note { font-size: 13px; color: var(--sub); }

.icon-grid { display: grid; grid-template-columns: repeat(8, 1fr); gap: 12px; }
@media (max-width: 1000px) { .icon-grid { grid-template-columns: repeat(4, 1fr); } }
@media (max-width: 560px) { .icon-grid { grid-template-columns: repeat(3, 1fr); } }
.icon-card { background: #fdf9f6; border: 1px solid #f1e6de; border-radius: 18px; padding: 12px 6px 10px; text-align: center; }
.icon-glyph { font-size: 58px; line-height: 1.2; }
.icon-name { font-size: 14px; font-weight: 600; margin-top: 6px; }
.icon-trig { font-size: 12px; color: var(--sub); font-family: ui-monospace, monospace; margin-top: 3px; word-break: break-all; }
.icon-btns { display: flex; justify-content: center; gap: 6px; margin-top: 10px; }
.icon-btns .btn { padding: 4px 10px; font-size: 12px; border-radius: 9px; }

.km-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
@media (max-width: 860px) { .km-grid { grid-template-columns: repeat(2, 1fr); } }
.km-card { background: #fdf9f6; border: 1px solid #f1e6de; border-radius: 16px; padding: 14px 12px 10px; text-align: center; }
.km-text { font-size: 34px; line-height: 1.5; }

.sample-block { padding: 18px 0; border-bottom: 1px solid #f4ece6; }
.sample-label { font-size: 13px; color: var(--sub); margin-bottom: 8px; }
.cjk-grid { display: grid; grid-template-columns: repeat(20, 1fr); gap: 6px; }
@media (max-width: 860px) { .cjk-grid { grid-template-columns: repeat(10, 1fr); } }
.cjk-cell {
  aspect-ratio: 1; display: flex; align-items: center; justify-content: center;
  background: #fdfaf7; border: 1px solid #f2eae4; border-radius: 10px;
  font-size: 28px; cursor: pointer; transition: .12s;
}
.cjk-cell:hover { background: var(--accent-soft); border-color: var(--accent); transform: scale(1.12); z-index: 2; }
footer { text-align: center; color: var(--sub); font-size: 13px; margin-top: 30px; }
</style>
</head>
<body>
<div class="wrap">
  <header class="top">
    <div>
      <h1>MiLi-FanTuanFonts<span class="badge">猫咪姿态版 v0.8.1 · 超六成汉字自带猫元素</span></h1>
      <div class="sub">共 __CJK_COUNT__ 个简体汉字（官方一级字表 3500 字 100% 收录 + __EXTRAS_COUNT__ 个萌系补充字）+ __CAT_COUNT__ 字原生猫元素 + 拼音声调 + 带圈数字 + __ICON_COUNT__ 枚猫咪图标 · 未安装到系统</div>
    </div>
    <div class="links">
      <a href="dist/MiLi-FanTuanFonts-Regular.ttf" download>下载 TTF</a>
      <a href="dist/MiLi-FanTuanFonts-Regular.woff2" download>下载 WOFF2</a>
      <a href="spirit-compare.html">早期「传神」A/B/C 小样存档 →</a>
    </div>
  </header>

  <section class="hero-wrap">
    <div class="hero-card">
      <div class="hero-inner catfont">
        <div class="hero-title">MiLi-FanTuanFonts</div>
        <svg width="120" height="105" viewBox="0 0 120 105" style="margin-top:6px">
          <polygon points="18,48 15,8 48,28" fill="#26252a"/>
          <polygon points="102,48 105,8 72,28" fill="#26252a"/>
          <ellipse cx="60" cy="58" rx="48" ry="44" fill="#26252a"/>
          <circle cx="43" cy="54" r="4.6" fill="#fffefa"/>
          <circle cx="77" cy="54" r="4.6" fill="#fffefa"/>
          <ellipse cx="60" cy="65" rx="5" ry="4" fill="#f2b4ad"/>
        </svg>
        <div class="hero-main">萌 喵 酱</div>
        <div class="hero-sub">方寸之间 · 字有天地</div>
        <div class="hero-tag">官方一级 3500 全收录 · __CAT_COUNT__ 字猫咪姿态 v0.8.1</div>
      </div>
    </div>
    <div class="card" style="margin-bottom:0">
      <h2>v0.8.1 升级了什么（以「猫」字为母版，大多数字形按猫咪可爱姿态绘制）</h2>
      <p class="note">先创意重绘英雄字形「猫」，再把它的猫耳、卷尾与胡须设计语言系统化推广到全字库。</p>
      <div class="spec-list">
        <div class="spec-item"><b>英雄字形「猫」</b>：左「犭」化作蜷坐小猫的圆润上卷猫尾，右「艹」两竖由一对饱满圆润实心猫耳接替，「田」为猫脸并配两缕弯胡须；「喵」同步成套升级。</div>
        <div class="spec-item"><b>大多数字形自带猫咪姿态：597 → __CAT_COUNT__ 个（约 62%）</b>：把「猫」字的姿态语言拆成可复用组件——「犭」卷猫尾 __QUAN_COUNT__ 字（狗 狮 猴 猜 独 狈…）、竹字头/两点猫耳 __EAR_DOTS_COUNT__ 字（第 等 前 羊 姜…）、右下普适上翘猫尾尖 __TAIL_POSE_COUNT__ 字，加上 v0.7 的草字耳 __CAO_COUNT__、乚卷尾 __TAIL_WAN_COUNT__、宝盖耳 __ROOF_COUNT__、走之尾 __TAIL_RIGHT_COUNT__，均以生产级几何筛选（零碰撞、零缩放、零糊字）。</div>
        <div class="spec-item"><b>笔触有肉感、更传神</b>：全库汉字沿用柔和笔压调制笔刷（横画微扬微弧、撇画渐细出锋、捺画舒展有脚），22 个签名级字换上手调灵动骨架，28px 小字号依然清晰。</div>
        <div class="spec-item"><b>v0.6.1 密字防糊升级</b>：按每笔平行拥挤度为每个汉字分配统一笔宽（简单字圆润饱满、密字自动收细），并缩小内角圆角切角，让「客 容 宫 官 蜜 窗 寒 寨」的「口」和内部白缝全部打开；实测 28px 下墨量占比降约 21%、内部白孔面积增约 29%，且轮廓自交清零。</div>
        <div class="spec-item"><b>西文等重与拼音精修</b>：西文笔画加粗至与汉字视觉等重，「Q」尾巴变卷猫尾；拼音声调改用独立细笔刷，<span class="catfont">ǖ ǘ ǚ ǜ</span> 声调不再与双点相碰；「。」恢复清晰空心圆。</div>
        <div class="spec-item"><b>颜文字与可爱符号大扩充</b>：新增 45 个常用颜文字零件（<span class="catfont">´ • ◕ ◡ ‿ ✧ ✦ ✿ ❀ ☀ ☁ ☂ ☃ ☽ ☾ ヽ ヾ ฅ ๑ ∀</span> 等），24 组热门颜文字 100% 本字体直接显示、零系统回退。</div>
        <div class="spec-item"><b>严格等宽零越界</b>：共 __CMAP_COUNT__ 个编码字符、__GLYPH_COUNT__ 个字形，所有 advance 严格为 500 或 1000，3541 个汉字轮廓互不重复。</div>
      </div>
    </div>
  </section>

  <div style="height:24px"></div>

  <section class="bespoke-card">
    <h2>米粒 &amp; 饭团 · 专属定制彩蛋（金渐层双宝贝）</h2>
    <p class="note">为家里的两只金渐层混种小可爱特别设计：一枚是金渐层包子脸「米粒」（头顶一粒小米呆毛），一枚是包着海苔腰带的「饭团小猫」。</p>
    <div class="bespoke-grid catfont">
      <div class="bespoke-item">
        <div class="bespoke-icon">&#xE020;</div>
        <div class="bespoke-name">米 粒</div>
        <div style="font-family:-apple-system,'PingFang SC',sans-serif;font-size:14px;color:#8a6b43;margin-top:8px">U+E020 · 专属图标</div>
      </div>
      <div class="bespoke-item">
        <div class="bespoke-icon">&#xE021;</div>
        <div class="bespoke-name">饭 团</div>
        <div style="font-family:-apple-system,'PingFang SC',sans-serif;font-size:14px;color:#8a6b43;margin-top:8px">U+E021 · 专属图标</div>
      </div>
    </div>
    <div class="toolbar" style="margin-top:18px">
      <button class="btn primary" id="bespokeMorphBtn">✨ 看「米粒 饭团」变身专属小猫</button>
      <button class="btn" id="bespokeNormalBtn">恢复显示正常汉字</button>
      <button class="btn" id="bespokeInsIconBtn">插入两枚专属图标</button>
      <button class="btn" id="bespokeCopyMiliBtn">复制米粒图标</button>
      <button class="btn" id="bespokeCopyFantuanBtn">复制饭团图标</button>
    </div>
    <p class="note" style="margin-top:6px;margin-bottom:0">原理：开启 <b>dlig</b>（任意连字）后，输入「米粒 / 饭团」或「[mili] / [fantuan]」会自动替换为专属图标；默认 dlig 关闭，平时打字仍是正常汉字，不占额外宽度。</p>
  </section>

  <section class="card">
    <h2>自由打字测试台</h2>
    <p class="note">直接在下面打字试试手感；未收录的字会显示小猫头彩蛋并在下方列出。</p>
    <div class="toolbar" id="presets"></div>
    <div class="toolbar">
      <label>字号 <input type="range" id="fs" min="26" max="110" value="48"> <span id="fsv">48</span>px</label>
      <label>行高 <input type="range" id="lh" min="12" max="26" value="17"> <span id="lhv">1.7</span></label>
      <button class="btn" id="gridBtn">切换半格参考线</button>
      <button class="btn" id="darkBtn">切换深色底</button>
      <button class="btn primary" id="dligBtn">开启猫咪暗号替换 (dlig)</button>
    </div>
    <div id="editor" class="catfont" contenteditable="true" spellcheck="false"></div>
    <div class="stats">
      <span id="statInfo"></span>
      <span id="missInfo"></span>
    </div>
  </section>

  <section class="card">
    <h2>颜文字与符号（直接输入 Unicode，无需开启连字）</h2>
    <p class="note">点击「插入」放进上方测试台，「复制」复制到剪贴板。</p>
    <div class="km-grid" id="kmGrid"></div>
    <div class="sample-block" style="margin-top:18px">
      <div class="sample-label">全角 ASCII 字母与数字（advance = 1000）</div>
      <div class="catfont" style="font-size:44px">__FW_SHOW__</div>
    </div>
    <div class="sample-block">
      <div class="sample-label">汉语拼音声调韵母（半角 advance = 500，直接输入）</div>
      <div class="catfont" style="font-size:46px">ā á ǎ à ō ó ǒ ò ē é ě è ī í ǐ ì ū ú ǔ ù ü ǖ ǘ ǚ ǜ</div>
    </div>
    <div class="sample-block">
      <div class="sample-label">带圈数字 ①–⑳（全角 advance = 1000，直接输入）</div>
      <div class="catfont" style="font-size:46px">①②③④⑤⑥⑦⑧⑨⑩ ⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳</div>
    </div>
  </section>

  <section class="card">
    <h2>__ICON_COUNT__ 枚原创猫咪小图标（含米粒 / 饭团专属，支持暗号替换）</h2>
    <p class="note">图标编码在 U+E000–E01F，点击「插入」直接放进测试台（无需任何开关）；开启「dlig」后输入暗号也会自动变成图标。</p>
    <div class="icon-grid" id="iconGrid"></div>
  </section>

  <section class="card">
    <h2>字形里长出来的猫咪元素（__CAT_COUNT__ 个汉字原生自带）</h2>
    <p class="note">胡须、耳朵、爪子、尾巴与汉字笔画原生合并为同一组闭合轮廓，不是外挂贴图。</p>
    <div class="cat-rows">
      <div class="cat-row"><span class="cat-label">囗框猫耳 + 胡须</span><span class="catfont cat-demo">国 因 回 圆 围 园 图 团 困 圈</span><span class="cat-note">外框变猫圆脸，两侧弯胡须</span></div>
      <div class="cat-row"><span class="cat-label">宝盖 / 穴 / 冖 猫耳（__ROOF_COUNT__ 字）</span><span class="catfont cat-demo">__SHOW_ROOF__</span><span class="cat-note">双耳齐平圆润，点笔化作眉间小绒球</span></div>
      <div class="cat-row"><span class="cat-label">草字头猫耳（__CAO_COUNT__ 字）</span><span class="catfont cat-demo">__SHOW_CAO__</span><span class="cat-note">艹 两竖变圆润猫耳；展示前 32 字，点下方「带猫元素」看全部</span></div>
      <div class="cat-row"><span class="cat-label">走之 / 底部猫尾巴（__TAIL_RIGHT_COUNT__ 字）</span><span class="catfont cat-demo">__SHOW_TAIL_RIGHT__</span><span class="cat-note">底部右端上翘成软尾巴</span></div>
      <div class="cat-row"><span class="cat-label">乚 弯钩卷猫尾（__TAIL_WAN_COUNT__ 字）</span><span class="catfont cat-demo">__SHOW_TAIL_WAN__</span><span class="cat-note">右下钩尖上卷成猫尾；展示前 32 字，点下方「带猫元素」看全部</span></div>
      <div class="cat-row"><span class="cat-label">巴 / 乚 卷猫尾（__TAIL_BA_COUNT__ 字）</span><span class="catfont cat-demo">__SHOW_TAIL_BA__</span><span class="cat-note">含「饭」字专属猫尾卷</span></div>
      <div class="cat-row" style="background:#fff3e8"><span class="cat-label">英雄字形「猫」母版</span><span class="catfont cat-demo" style="font-size:68px">猫 喵 狗 狮 猴 猜 独 狭</span><span class="cat-note">犭 卷猫尾 + 艹 实心猫耳 + 田 猫脸胡须，全库猫咪姿态的设计基准</span></div>
      <div class="cat-row"><span class="cat-label">犭 旁卷猫尾（__QUAN_COUNT__ 字）</span><span class="catfont cat-demo">__SHOW_QUAN__</span><span class="cat-note">直接沿用「猫」字左半蜷坐猫尾骨架</span></div>
      <div class="cat-row"><span class="cat-label">竹字头 / 两点猫耳（__EAR_DOTS_COUNT__ 字）</span><span class="catfont cat-demo">__SHOW_EAR_DOTS__</span><span class="cat-note">顶部成对点撇化作圆润猫耳；展示前 32 字</span></div>
      <div class="cat-row"><span class="cat-label">右下普适上翘猫尾尖（__TAIL_POSE_COUNT__ 字）</span><span class="catfont cat-demo">__SHOW_TAIL_POSE__</span><span class="cat-note">笔画末端自然上卷成猫尾，生产几何零碰撞；展示前 32 字</span></div>
      <div class="cat-row"><span class="cat-label">猫爪肉球 &amp; 胡须框 &amp; 田胡须</span><span class="catfont cat-demo">口 日 田 酱 喵 猫</span><span class="cat-note">「口」抱肉球，「日」「田」猫耳胡须，「酱」底尾，「喵 猫」田旁胡须</span></div>
      <div class="cat-row" style="background:#fbf0eb"><span class="cat-label">字母猫咪化</span><span class="catfont cat-demo" style="font-size:64px">o O Q &nbsp; meow meow</span><span class="cat-note">o / O 圆润猫耳 + 小猫脸，Q 卷猫尾</span></div>
    </div>
  </section>

  <section class="card">
    <h2>原创英文 / 数字 / 标点</h2>
    <div class="catfont" style="font-size:54px; line-height:1.5">
      <div>ABCDEFGHIJKLMNOPQRSTUVWXYZ</div>
      <div>abcdefghijklmnopqrstuvwxyz</div>
      <div>0123456789</div>
      <div style="font-size:40px">!"#$%&amp;'()*+,-./:;&lt;=&gt;?@[\]^_`{|}~</div>
      <div style="font-size:36px; color:#6d625e; margin-top:10px">The quick brown fox jumps over the lazy cat.</div>
      <div style="font-size:36px; color:#6d625e">猫咪 paws = 4; meow != woof (x =&gt; 10) → 测试</div>
    </div>
  </section>

  <section class="card">
    <h2>全量 __CJK_COUNT__ 汉字表</h2>
    <p class="note">支持分类筛选与单字搜索；点击任意字复制到剪贴板。</p>
    <div class="toolbar">
      <button class="btn active" data-filter="all">全部 __CJK_COUNT__</button>
      <button class="btn" data-filter="yiji">官方一级 3500</button>
      <button class="btn" data-filter="extra">萌系补充 __EXTRAS_COUNT__</button>
      <button class="btn" data-filter="orig">原精选 300</button>
      <button class="btn" data-filter="cat">带猫元素 (__CAT_COUNT__)</button>
      <input type="text" id="charSearch" placeholder="输入汉字快速定位…" style="padding:8px 12px; border:1px solid var(--line); border-radius:10px; font-size:14px;">
      <span id="gridCount" style="font-size:13px; color:var(--sub)"></span>
    </div>
    <div class="cjk-grid catfont" id="cjkGrid"></div>
  </section>

  <section class="card">
    <h2>文件与使用说明</h2>
    <div class="spec-list">
      <div class="spec-item"><b>预览网页</b>：本页（cat-mono-preview.html）内嵌 WOFF2，双击即可离线打开。「传神」方向 A/B/C 小样在 <a href="spirit-compare.html">spirit-compare.html</a>。</div>
      <div class="spec-item"><b>手动安装（可选）</b>：双击 <code>dist/MiLi-FanTuanFonts-Regular.ttf</code> 用 macOS「字体册」安装；或运行 <code>bash scripts/install_macos.sh</code>（只安装 MiLi-FanTuanFonts 一个字体，绝不触碰其他字体）。</div>
      <div class="spec-item"><b>许可证</b>：汉字笔画中心线骨架数据来自 hanzi-writer-data / Make Me a Hanzi（Arphic Public License），所有可见轮廓均为本项目全新生成。字体整体按 Arphic Public License 发布，原版许可证见 <code>ARPHICPL.TXT</code>；2026-12-25 扩充至 3541 汉字及 v0.6 肉感笔触、v0.6.1 自适应笔宽、v0.7 猫元素扩充与 v0.8.1 猫咪姿态升级修改声明已写入字体 name 表。</div>
    </div>
  </section>

  <footer>MiLi-FanTuanFonts · 独立原创圆润圆体实验 · 与 Lumen Mono / Mochi 项目完全隔离</footer>
</div>

<script>
const CHARLIST = __CHARLIST_JSON__;
const YIJI = new Set(__YIJI_JSON__);
const ORIG300 = __ORIG300_JSON__;
const CATSET = new Set(__CATSET_JSON__);
const CMAP = new Set(__CMAP_JSON__);
const PRESETS = __PRESETS_JSON__;
const ICONS = __ICONS_JSON__;
const KAOMOJI = __KAOMOJI_JSON__;

const editor = document.getElementById('editor');
const presetsBar = document.getElementById('presets');
const presetNames = ['米粒饭团与猫字', '日常长句手感', '英文猫耳字母', '代码混排', '猫咪暗号演示', '颜文字与符号', '拼音与带圈数字', '米粒饭团专属'];
PRESETS.forEach((text, i) => {
  const b = document.createElement('button');
  b.className = 'btn';
  b.textContent = presetNames[i] || ('预设 ' + (i + 1));
  b.onclick = () => {
    editor.innerText = text;
    if (i === 4) { setDlig(true); }
    updateStats();
  };
  presetsBar.appendChild(b);
});
const rndBtn = document.createElement('button');
rndBtn.className = 'btn primary';
rndBtn.textContent = '🎲 随机拼一串已收录汉字';
rndBtn.onclick = () => {
  const arr = [];
  for (let i = 0; i < 60; i++) arr.push(CHARLIST[Math.floor(Math.random() * CHARLIST.length)]);
  editor.innerText = arr.slice(0,20).join('') + '\n' + arr.slice(20,40).join('') + '\n' + arr.slice(40).join('');
  updateStats();
};
presetsBar.appendChild(rndBtn);

let dligOn = false;
function setDlig(on) {
  dligOn = on;
  editor.style.fontFeatureSettings = on ? "'dlig' 1, 'liga' 1" : "'dlig' 0";
  const btn = document.getElementById('dligBtn');
  btn.textContent = on ? '已开启猫咪暗号替换 (dlig) · 点击关闭' : '开启猫咪暗号替换 (dlig)';
}
document.getElementById('dligBtn').onclick = () => { setDlig(!dligOn); updateStats(); };
setDlig(false);
editor.innerText = PRESETS[0];

function updateStats() {
  const text = editor.innerText;
  let miss = new Map();
  let count = 0;
  for (const ch of text) {
    if (ch === '\n' || ch === '\r') continue;
    count++;
    if (!CMAP.has(ch.codePointAt(0))) miss.set(ch, (miss.get(ch) || 0) + 1);
  }
  document.getElementById('statInfo').textContent = `共 ${count} 个字符 · 严格两档等宽：汉字/全角符号 1em，英文数字/半角符号 0.5em`;
  const keys = [...miss.keys()];
  const box = document.getElementById('missInfo');
  if (!keys.length) {
    box.textContent = '✅ 所有输入字符都已收录，无回退';
  } else {
    box.innerHTML = '触发小猫脸的未收录字（' + keys.length + ' 种）：' + keys.slice(0, 40).map(c => `<span class="miss-pill catfont">${c}</span>`).join('');
  }
}
editor.addEventListener('input', updateStats);
updateStats();

document.getElementById('bespokeMorphBtn').onclick = () => {
  setDlig(true);
  editor.innerText = '米粒 饭团  [mili]  [fantuan]\n金渐层两只小宝贝，开启 dlig 后名字就变成专属小猫图标啦！';
  editor.scrollIntoView({behavior: 'smooth', block: 'center'});
  updateStats();
};
document.getElementById('bespokeNormalBtn').onclick = () => {
  setDlig(false);
  editor.innerText = '米粒 饭团 金渐层小可爱\n（dlig 已关闭，显示正常汉字「米粒」「饭团」）';
  editor.scrollIntoView({behavior: 'smooth', block: 'center'});
  updateStats();
};
document.getElementById('bespokeInsIconBtn').onclick = () => {
  editor.innerText = (editor.innerText || '') + '\n' + String.fromCodePoint(0xE020) + ' ' + String.fromCodePoint(0xE021);
  editor.scrollIntoView({behavior: 'smooth', block: 'center'});
  updateStats();
};
document.getElementById('bespokeCopyMiliBtn').onclick = () => copyText(String.fromCodePoint(0xE020));
document.getElementById('bespokeCopyFantuanBtn').onclick = () => copyText(String.fromCodePoint(0xE021));

const fs = document.getElementById('fs'), fsv = document.getElementById('fsv');
fs.oninput = () => { editor.style.fontSize = fs.value + 'px'; fsv.textContent = fs.value; };
const lh = document.getElementById('lh'), lhv = document.getElementById('lhv');
lh.oninput = () => { editor.style.lineHeight = (lh.value / 10).toFixed(2); lhv.textContent = (lh.value / 10).toFixed(1); };
document.getElementById('gridBtn').onclick = () => editor.classList.toggle('grid-on');
document.getElementById('darkBtn').onclick = () => editor.classList.toggle('dark');

function copyText(t) {
  if (navigator.clipboard) navigator.clipboard.writeText(t).catch(() => {});
}

const ig = document.getElementById('iconGrid');
for (const item of ICONS) {
  const card = document.createElement('div');
  card.className = 'icon-card';
  card.innerHTML = `<div class="icon-glyph catfont">${String.fromCodePoint(item.cp)}</div>
    <div class="icon-name">${item.name}</div>
    <div class="icon-trig">${item.trig} · U+${item.cp.toString(16).toUpperCase()}</div>
    <div class="icon-btns"><button class="btn">插入</button><button class="btn">复制</button></div>`;
  const [btnIns, btnCopy] = card.querySelectorAll('button');
  btnIns.onclick = () => { editor.innerText = (editor.innerText || '') + String.fromCodePoint(item.cp); updateStats(); };
  btnCopy.onclick = () => copyText(String.fromCodePoint(item.cp));
  ig.appendChild(card);
}

const kg = document.getElementById('kmGrid');
for (const km of KAOMOJI) {
  const card = document.createElement('div');
  card.className = 'km-card';
  card.innerHTML = `<div class="km-text catfont">${km}</div>
    <div class="icon-btns"><button class="btn">插入</button><button class="btn">复制</button></div>`;
  const [btnIns, btnCopy] = card.querySelectorAll('button');
  btnIns.onclick = () => { editor.innerText = (editor.innerText || '') + (editor.innerText ? '  ' : '') + km; updateStats(); };
  btnCopy.onclick = () => copyText(km);
  kg.appendChild(card);
}

const grid = document.getElementById('cjkGrid');
const gridCount = document.getElementById('gridCount');
const searchInput = document.getElementById('charSearch');
let curFilter = 'all';
const origSet = new Set(ORIG300);

function renderGrid() {
  const q = searchInput.value.trim();
  let list = [];
  for (const ch of CHARLIST) {
    const cp = ch.codePointAt(0);
    if (curFilter === 'orig' && !origSet.has(ch)) continue;
    if (curFilter === 'yiji' && !YIJI.has(ch)) continue;
    if (curFilter === 'extra' && YIJI.has(ch)) continue;
    if (curFilter === 'cat' && !CATSET.has(cp)) continue;
    if (q && !ch.includes(q)) continue;
    list.push(ch);
  }
  const frag = document.createDocumentFragment();
  for (const ch of list) {
    const d = document.createElement('div');
    d.className = 'cjk-cell';
    d.textContent = ch;
    const cp = ch.codePointAt(0).toString(16).toUpperCase().padStart(4, '0');
    d.title = `${ch}  U+${cp}（点击复制）`;
    d.onclick = () => copyText(ch);
    frag.appendChild(d);
  }
  grid.innerHTML = '';
  grid.appendChild(frag);
  gridCount.textContent = `显示 ${list.length} 字`;
}
document.querySelectorAll('[data-filter]').forEach(btn => {
  btn.onclick = () => {
    document.querySelectorAll('[data-filter]').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    curFilter = btn.dataset.filter;
    renderGrid();
  };
});
searchInput.addEventListener('input', renderGrid);
renderGrid();
</script>
</body>
</html>
'''


if __name__ == '__main__':
    main()
