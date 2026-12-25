#!/usr/bin/env python3
"""Expand Cat Mono from 300 to 1500 Simplified Chinese characters (v0.4).

Reproducible from local caches inside CatMono/.cache/:
  - hanzi-writer-data-2.0.1.tgz (npm tarball, Arphic Public License)
  - zh_cn_50k.txt (OpenSubtitles 2018 zh_cn word frequencies via FrequencyWords)
Only Simplified characters (zhconv t2s identity check) and centerline medians /
radStrokes are extracted. Outlines are 100% synthesized by Cat Mono's brush.
"""
from __future__ import annotations

import json
import sys
import tarfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / '.cache'
RAW_DIR = ROOT / 'data' / 'raw'
TARGET_COUNT = 2000

# Curated everyday vocabulary under-represented in subtitle frequency (foods, fruits,
# animals, plants, daily adjectives, school/home words) — all Simplified and checked
# against the tarball before inclusion.
CURATED_DAILY = (
    '扩椅桥苹果蕉葡萄莓冰淇淋汁辣酸咸凉宽窄厚薄浅胖瘦矮诗'
    '狐狸狼狮象鲸鲨鳄龟蛇蝴蝶蜂蚁萤蜻蜓蝌蚪螺珊瑚玫瑰牡丹荷莲菊桂'
    '桃李杏柿柚柠檬芒椰樱栗榛枣橙橘柑菠菠萝蜜'
    '兔鼠鸽燕雀鹰鹅鸭鸵鸟企鹅袋鼠松鼠熊猫考拉猴猩'
    '薯芋姜蒜葱椒菇菌豆腐粉面包饼干糕饼酥奶油酪糖蜜果酱'
    '杯盘碗筷勺叉锅壶瓶罐盒篮筐袋箱柜架帐篷被枕头毯帘'
    '袜鞋帽裙裤衫袄围巾手套镜梳刷膏皂毛巾洗发沐'
    '校幼儿园班课桌黑板粉笔擦尺圆规墨盒试卷练习册字典'
    '骑滑攀登跳跃追逐捉迷藏呼唤喊吼吵闹'
    '狐狸尾巴蜷蹭呼噜咪喵嗷呜咩哞叽喳嘎'
)

sys.path.insert(0, '/tmp/zhconv_lib')
import zhconv  # noqa: E402


def main() -> None:
    tgz = CACHE / 'hanzi-writer-data-2.0.1.tgz'
    freq_txt = CACHE / 'zh_cn_50k.txt'
    assert tgz.exists(), f'Missing {tgz}'
    assert freq_txt.exists(), f'Missing {freq_txt}'

    # 1. Collect character frequency from word corpus, filtering Traditional-only glyphs
    char_freq: Counter[str] = Counter()
    for line in freq_txt.read_text(encoding='utf-8').splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        word, cnt = parts[0], int(parts[1])
        for ch in word:
            if '\u4e00' <= ch <= '\u9fff':
                if zhconv.convert(ch, 'zh-cn') == ch:
                    char_freq[ch] += cnt

    # Save clean simplified char frequency table for offline reproducibility
    ordered_freq = [ch for ch, _ in char_freq.most_common()]
    (ROOT / 'data' / 'char_freq_simplified.txt').write_text(
        '\n'.join(f'{ch} {char_freq[ch]}' for ch in ordered_freq) + '\n', encoding='utf-8'
    )

    orig_chars = (ROOT / '.qa' / 'v03_backup' / 'charlist.txt').read_text(encoding='utf-8').strip()
    assert len(orig_chars) == 300

    # Available single-character JSONs inside the tarball
    with tarfile.open(tgz, 'r:gz') as tf:
        available = set()
        for m in tf.getmembers():
            if m.isfile() and m.name.endswith('.json'):
                base = m.name.rsplit('/', 1)[-1][:-5]
                if len(base) == 1:
                    available.add(base)

    chars: list[str] = list(orig_chars)
    seen = set(chars)
    for ch in CURATED_DAILY + ''.join(ordered_freq):
        if ch not in seen and ch in available and zhconv.convert(ch, 'zh-cn') == ch:
            seen.add(ch)
            chars.append(ch)
        if len(chars) == TARGET_COUNT:
            break
    assert len(chars) == TARGET_COUNT and len(set(chars)) == TARGET_COUNT

    # 2. Extract medians / radStrokes from tarball for selected chars (plus cache raw JSON)
    wanted = set(chars)
    medians_db = {}
    found = set()
    with tarfile.open(tgz, 'r:gz') as tf:
        for member in tf.getmembers():
            if not member.isfile() or not member.name.endswith('.json'):
                continue
            base = member.name.rsplit('/', 1)[-1][:-5]
            if len(base) != 1 or base not in wanted:
                continue
            data = json.loads(tf.extractfile(member).read().decode('utf-8'))
            found.add(base)
            raw_out = RAW_DIR / f'{ord(base):04x}.json'
            if not raw_out.exists():
                raw_out.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
            medians_db[base] = {'medians': data['medians'], 'radStrokes': data.get('radStrokes', [])}

    missing = [c for c in chars if c not in found]
    if missing:
        raise RuntimeError(f'Missing skeletons for {len(missing)} chars: {missing[:30]}')

    # Preserve original order in medians db dict
    medians_db = {ch: medians_db[ch] for ch in chars}
    (ROOT / 'src' / 'charlist.txt').write_text(''.join(chars) + '\n', encoding='utf-8')
    (ROOT / 'data' / f'medians_{len(chars)}.json').write_text(
        json.dumps(medians_db, ensure_ascii=False, separators=(',', ':')), encoding='utf-8'
    )
    print(f'Selected {len(chars)} Simplified Chinese chars '
          f'(original 300 kept + curated daily supplement + top frequency).')
    print(f'Top 20 new additions: {[c for c in chars[300:320]]}')
    print(f'Total median strokes: {sum(len(v["medians"]) for v in medians_db.values())}')


if __name__ == '__main__':
    main()
