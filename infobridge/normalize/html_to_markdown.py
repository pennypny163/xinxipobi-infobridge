"""把文章正文 HTML 转成干净 Markdown。

借鉴 wechat-article-to-markdown / MagicMD 的思路：保留标题层级、列表、
代码块、图片，剔除脚本/样式/空白噪声。
"""
from __future__ import annotations

import re

from bs4 import BeautifulSoup
from markdownify import markdownify as _md


def clean_html(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    # 公众号图片真实地址在 data-src，markdownify 只认 src
    for img in soup.find_all("img"):
        real = img.get("data-src") or img.get("data-original") or img.get("src")
        if real:
            img["src"] = real
        for junk in ("data-src", "data-original", "data-ratio", "data-w", "data-type"):
            img.attrs.pop(junk, None)
    return str(soup)


def to_markdown(html: str) -> str:
    md = _md(clean_html(html), heading_style="ATX", bullets="-", strip=["span"])
    md = re.sub(r"\n{3,}", "\n\n", md)          # 压缩多余空行
    md = re.sub(r"[ \t]+\n", "\n", md)          # 去行尾空格
    return md.strip()
