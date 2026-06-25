"""图片本地化 —— 把正文里的远程图片下到本地，并改写 Markdown 引用。"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import requests

from ..ingest.base import UA

_IMG_MD = re.compile(r"!\[[^\]]*\]\((https?://[^)\s]+)\)")


def localize_images(markdown: str, out_dir: Path, referer: str = "") -> str:
    """下载 markdown 中的图片到 out_dir/images/，返回改写后的 markdown。"""
    img_dir = out_dir / "images"
    headers = {"User-Agent": UA}
    if referer:
        headers["Referer"] = referer

    cache: dict[str, str] = {}

    def repl(m: re.Match) -> str:
        url = m.group(1)
        if url in cache:
            rel = cache[url]
        else:
            try:
                r = requests.get(url, headers=headers, timeout=20)
                r.raise_for_status()
                ext = _guess_ext(url, r.headers.get("Content-Type", ""))
                name = hashlib.md5(url.encode()).hexdigest()[:12] + ext
                img_dir.mkdir(parents=True, exist_ok=True)
                (img_dir / name).write_bytes(r.content)
                rel = f"images/{name}"
                cache[url] = rel
            except Exception:
                return m.group(0)            # 下载失败就保留原链接，不中断
        return m.group(0).replace(url, rel)

    return _IMG_MD.sub(repl, markdown)


def _guess_ext(url: str, content_type: str) -> str:
    for e in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
        if e in url.lower():
            return ".jpg" if e == ".jpeg" else e
    if "png" in content_type:
        return ".png"
    if "gif" in content_type:
        return ".gif"
    if "webp" in content_type:
        return ".webp"
    return ".jpg"
