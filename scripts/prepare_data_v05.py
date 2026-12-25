#!/usr/bin/env python3
"""Build Cat Mono v0.5 character set: full official Grade-1 3500 + Cat Mono curated extras.

Sources (all cached locally in CatMono/.cache/):
  - tongyong_yiji_3500.txt: 《通用规范汉字表》（2013年）一级字表 (3500 chars),
    compiled in github.com/zispace/hanzi-chars (fetched via jsDelivr).
  - hanzi-writer-data-2.0.1.tgz: centerline skeletons only (Arphic Public License).
Only medians / radStrokes are used; all outlines are synthesized by Cat Mono.
"""
from __future__ import annotations

import json
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / '.cache'
RAW_DIR = ROOT / 'data' / 'raw'


def main() -> None:
    yiji_lines = (CACHE / 'tongyong_yiji_3500.txt').read_text(encoding='utf-8').splitlines()
    yiji = [ln.strip() for ln in yiji_lines if ln.strip() and not ln.startswith('#')]
    assert len(yiji) == 3500 and len(set(yiji)) == 3500, len(yiji)

    # Keep v0.4's 2000 order stable at the front, then append missing Grade-1 chars
    # in the official table order.
    v04_chars = (ROOT / '.qa' / 'v04_backup' / 'charlist.txt').read_text(encoding='utf-8').strip()
    chars = list(dict.fromkeys(v04_chars + ''.join(yiji)))
    char_set = set(chars)
    assert all(c in char_set for c in yiji), 'Official Grade-1 coverage incomplete'
    extras = [c for c in chars if c not in set(yiji)]
    print(f'Total selected: {len(chars)} (official Grade-1: 3500 + curated extras: {len(extras)})')

    wanted = char_set
    medians_db = {}
    found = set()
    tgz = CACHE / 'hanzi-writer-data-2.0.1.tgz'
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
        raise RuntimeError(f'Missing skeletons for {len(missing)} chars: {missing}')

    medians_db = {ch: medians_db[ch] for ch in chars}
    (ROOT / 'src' / 'charlist.txt').write_text(''.join(chars) + '\n', encoding='utf-8')
    out_json = ROOT / 'data' / f'medians_{len(chars)}.json'
    out_json.write_text(json.dumps(medians_db, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'Saved {out_json.name}; total strokes={sum(len(v["medians"]) for v in medians_db.values())}')


if __name__ == '__main__':
    main()
