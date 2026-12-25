#!/usr/bin/env python3
"""Select 300 characters and download stroke-median skeletons for Cat Mono.

Only centerline medians (skeleton coordinates) are kept; Cat Mono draws its own
outlines from scratch. Source: hanzi-writer-data 2.0.1 (Arphic Public License).
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / 'data' / 'raw'
SRC_DIR = ROOT / 'src'

# Top ~220 most frequent modern Chinese characters (structural + high-frequency)
TOP_FREQ = (
    '的一是不了在人有我他这个们中来上大为和国地到以说时要就出会可也你对生能而子那得于着下自之年'
    '过发后作里用道行所然家种事成方多经么去法学如都同现当没动面起看定天分还进好小部其些主样理心'
    '她本前开但因只从想实日军者意无力它与长把机十民第公此已工使情明性知全三又关点正业外将两高间'
    '由问很最重并物手战平向头文体政美相见被利什二等产或新己制身果加西斯月话合回特代内信表化老给'
    '世位次度门任常先海通教儿原东声提立及比员解水名真论处走义各入几口认条革'
)

# Curated style/preview characters covering common radicals & cute themes
EXTRA = (
    '萌喵酱猫可爱软糯圆润手写体验字墨方寸间天地爪肉球棉花糖懒晒太阳喝水温柔晚风星河云朵月亮'
    '糖甜梦花雨春夏秋冬眉眼耳鼻舌牙毛尾巴牛羊马鸟鱼虫花草树木林森山石川火光星日露冰泉江河湖海'
    '茶酒汤饭菜面米油盐醋茶鹿狐兔鸭熊狗藏囍馨曦器国团团圆圆猫宁早晚安喜乐'
)

def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    SRC_DIR.mkdir(parents=True, exist_ok=True)

    # Deduplicate preserving order; TOP first, then EXTRA until 300.
    chars: list[str] = []
    seen = set()
    for ch in TOP_FREQ + EXTRA:
        if '\u4e00' <= ch <= '\u9fff' and ch not in seen:
            seen.add(ch)
            chars.append(ch)
        if len(chars) == 300:
            break
    for _r in ('革', '斯', '政', '露'):
        if _r in chars:
            chars.remove(_r)
    for _a in ('咪', '安', '宁', '早'):
        if _a not in chars:
            chars.append(_a)
    assert len(chars) == 300, len(chars)

    (SRC_DIR / 'charlist.txt').write_text(''.join(chars) + '\n', encoding='utf-8')
    print(f'Selected {len(chars)} unique Chinese characters.')

    def fetch(ch: str):
        out = RAW_DIR / f'{ord(ch):04x}.json'
        if out.exists() and out.stat().st_size > 50:
            return ch, True
        url = 'https://cdn.jsdelivr.net/npm/hanzi-writer-data@2.0.1/' + urllib.parse.quote(ch) + '.json'
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'CatMonoBuilder/1.0'})
                with urllib.request.urlopen(req, timeout=30) as resp:
                    data = json.loads(resp.read().decode('utf-8'))
                out.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
                return ch, True
            except Exception as exc:
                if attempt == 2:
                    return ch, f'{exc}'
                time.sleep(1.5 * (attempt + 1))

    failed = []
    with ThreadPoolExecutor(max_workers=12) as pool:
        futs = [pool.submit(fetch, ch) for ch in chars]
        for i, fut in enumerate(as_completed(futs), 1):
            ch, status = fut.result()
            if status is not True:
                failed.append((ch, status))
            if i % 50 == 0:
                print(f'  downloaded {i}/300', flush=True)

    if failed:
        raise RuntimeError(f'Failed downloads: {failed}')

    medians_db = {}
    for ch in chars:
        d = json.loads((RAW_DIR / f'{ord(ch):04x}.json').read_text(encoding='utf-8'))
        medians_db[ch] = {'medians': d['medians'], 'radStrokes': d.get('radStrokes', [])}

    (ROOT / 'data' / 'medians_300.json').write_text(
        json.dumps(medians_db, ensure_ascii=False, separators=(',', ':')), encoding='utf-8'
    )
    print('Saved data/medians_300.json')


if __name__ == '__main__':
    main()
