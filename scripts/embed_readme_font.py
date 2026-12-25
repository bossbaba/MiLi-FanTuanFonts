#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 MiLi-FanTuanFonts 按 README.md 实际字符生成精简 WOFF2 子集并内嵌。

运行：/Users/yanlitian/Documents/fonts/.venv/bin/python scripts/embed_readme_font.py
可幂等重跑：只替换 <!-- readme-font:start --> ... <!-- readme-font:end --> 区块。
"""
import base64
import io
import re
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
FONT = ROOT / "dist" / "MiLi-FanTuanFonts-Regular.ttf"
START = "<!-- readme-font:start -->"
END = "<!-- readme-font:end -->"

NOTE = (
    "> 本 README 正文已内嵌 `MiLi-FanTuanFonts` v0.8.1 精简字体子集（仅含本文用到的字符），"
    "在支持 `<style>` 的 Markdown 预览器中可直接用本字体阅读；"
    "GitHub 网页会过滤自定义字体样式，此时回退到系统字体。\n\n"
)


def main():
    text = README.read_text(encoding="utf-8")
    if START in text and END in text:
        text = re.sub(re.escape(START) + r".*?" + re.escape(END) + r"\n?", "",
                      text, flags=re.S)
    text = re.sub(r"^> 本 README 正文已内嵌[^\n]*\n+", "", text, flags=re.M)
    text = text.lstrip("\n")

    # 子集字符集：README 正文 + 提示行 + 全部可打印 ASCII
    body = NOTE + text
    src = TTFont(FONT)
    cm = src.getBestCmap()
    unicodes = {ord(c) for c in body if ord(c) in cm}
    unicodes.update(range(0x20, 0x7F))

    font = TTFont(FONT)
    # 固定 head.modified，保证子集 WOFF2 与 base64 可重复生成、幂等
    font["head"].modified = src["head"].modified
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = []
    opts.name_IDs = [1, 2, 4, 6]
    opts.name_legacy = False
    opts.notdef_outline = True
    opts.hinting = False
    sub = subset.Subsetter(options=opts)
    sub.populate(unicodes=unicodes)
    sub.subset(font)
    font["head"].modified = src["head"].modified
    font["head"].created = src["head"].created
    font.recalcTimestamp = False
    buf = io.BytesIO()
    font.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    style = (
        f"{START}\n"
        "<style>\n"
        "@font-face {\n"
        '  font-family: "MiLi-FanTuanFonts-README";\n'
        f'  src: url("data:font/woff2;base64,{b64}") format("woff2");\n'
        "  font-weight: 400;\n"
        "  font-style: normal;\n"
        "  font-display: swap;\n"
        "}\n"
        ":root, body, .markdown-body, article, main,\n"
        "h1, h2, h3, h4, h5, h6, p, li, td, th, blockquote, pre, code,\n"
        "a, strong, em, table, hr, summary, figcaption {\n"
        '  font-family: "MiLi-FanTuanFonts-README", "MiLi-FanTuanFonts",\n'
        '    "PingFang SC", "Hiragino Sans GB", monospace !important;\n'
        "}\n"
        "</style>\n"
        f"{END}\n"
    )
    README.write_text(style + "\n" + body, encoding="utf-8")
    print("README font subset: %d glyphs, %d bytes WOFF2, README %d bytes" %
          (len(unicodes), len(buf.getvalue()), README.stat().st_size))


if __name__ == "__main__":
    main()
