"""小红书 → Post（手动 Cookie 模式 / 占位通道）。

⚠️ 设计取舍：小红书的接口需要 x-s / x-t 签名。本工具集刻意【不】内置任何
签名逆向（那是破解访问控制，与是否自用无关，行为本身即触红线）。

因此 demo 走"诚实降级"路线：
  1) 你在已登录的浏览器里打开笔记，把页面里的 window.__INITIAL_STATE__
     或整段 HTML 存成本地文件；
  2) 本 fetcher 解析【你自己已合法获取的页面内容】，归一成 Post。

这样既能跑通自用流程，又不替你做逆向。生产级稳定抓取请改用官方/授权渠道，
或交给 XHS-Downloader 这类项目（同样需要你自备登录态）。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from bs4 import BeautifulSoup

from .base import BaseFetcher
from ..schema import Post, Author, MediaAsset


class XiaohongshuFetcher(BaseFetcher):
    platform = "xhs"

    def fetch(self, url_or_path: str, **_) -> Post:
        p = Path(url_or_path)
        if p.exists():
            return self._from_local_html(p.read_text(encoding="utf-8", errors="ignore"),
                                         source=str(p))
        raise NotImplementedError(
            "小红书在线抓取需要登录态 + 签名，本工具集不内置逆向。\n"
            "  自用做法：浏览器登录后打开笔记 → 右键『存储为』完整 HTML → \n"
            "  再用本工具解析该本地文件：\n"
            "      infobridge xhs ./我的笔记.html\n"
            "  （或使用你自备登录态的 XHS-Downloader 抓取后再喂给标准化层）")

    def _from_local_html(self, html: str, source: str) -> Post:
        state = self._initial_state(html)
        if state:
            return self._from_state(state, source)
        # 退化：纯靠 meta 标签
        soup = BeautifulSoup(html, "lxml")
        title = self._meta(soup, "og:title")
        return Post(platform=self.platform, post_id="xhs_local", url=source,
                    title=title, summary=self._meta(soup, "og:description"),
                    content_md=self._meta(soup, "description"))

    def _from_state(self, state: dict, source: str) -> Post:
        try:
            note_map = state["note"]["noteDetailMap"]
            note = next(iter(note_map.values()))["note"]
        except Exception:
            return Post(platform=self.platform, post_id="xhs_local", url=source,
                        title="(无法解析笔记结构)", content_md="")
        post = Post(
            platform=self.platform,
            post_id=note.get("noteId", "xhs_local"),
            url=source,
            title=note.get("title", ""),
            author=Author(name=note.get("user", {}).get("nickname", "")),
            content_md=note.get("desc", ""),
        )
        for img in note.get("imageList", []):
            u = img.get("urlDefault") or img.get("url", "")
            if u:
                post.media.append(MediaAsset(kind="image", url=u))
        ic = note.get("interactInfo", {})
        post.stats = {k: ic.get(k, 0) for k in ("likedCount", "collectedCount", "commentCount")}
        return post

    @staticmethod
    def _initial_state(html: str):
        m = re.search(r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\})\s*</script>", html, re.S)
        if not m:
            return None
        try:
            return json.loads(m.group(1).replace("undefined", "null"))
        except Exception:
            return None

    @staticmethod
    def _meta(soup, prop):
        el = soup.find("meta", property=prop) or soup.find("meta", attrs={"name": prop})
        return el["content"].strip() if el and el.get("content") else ""
