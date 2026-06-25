"""微信公众号文章 → Post。

参考 wechat-article-to-markdown / wechatDownload 的解析逻辑：
mp.weixin.qq.com/s/* 是公开可直接 GET 的页面，无需登录。
"""
from __future__ import annotations

import re

from bs4 import BeautifulSoup

from .base import BaseFetcher
from ..schema import Post, Author
from ..normalize.html_to_markdown import to_markdown


class WechatFetcher(BaseFetcher):
    platform = "wechat"

    def fetch(self, url: str, **_) -> Post:
        html = self.get(url).text
        soup = BeautifulSoup(html, "lxml")

        title = self._meta(soup, "og:title") or self._text(soup, "#activity-name")
        account = self._text(soup, "#js_name") or self._meta(soup, "og:site_name")
        author_name = self._text(soup, "#js_author_name") or account

        content_el = soup.select_one("#js_content")
        content_md = to_markdown(str(content_el)) if content_el else ""

        post = Post(
            platform=self.platform,
            post_id=self._extract_id(url),
            url=url,
            title=title,
            author=Author(name=author_name, url=url),
            publish_time=self._publish_time(html, soup),
            content_md=content_md,
            summary=self._meta(soup, "og:description"),
        )
        post.stats["account"] = account
        return post

    # --- helpers ---
    @staticmethod
    def _text(soup, sel: str) -> str:
        el = soup.select_one(sel)
        return el.get_text(strip=True) if el else ""

    @staticmethod
    def _meta(soup, prop: str) -> str:
        el = soup.find("meta", property=prop) or soup.find("meta", attrs={"name": prop})
        return el["content"].strip() if el and el.get("content") else ""

    @staticmethod
    def _publish_time(html: str, soup) -> str:
        m = re.search(r'var ct = "(\d+)"', html) or re.search(r't="(\d{10})"', html)
        if m:
            from datetime import datetime
            return datetime.fromtimestamp(int(m.group(1))).strftime("%Y-%m-%d %H:%M")
        el = soup.select_one("#publish_time")
        return el.get_text(strip=True) if el else ""

    @staticmethod
    def _extract_id(url: str) -> str:
        m = re.search(r"/s/([\w-]+)", url)
        if m:
            return m.group(1)
        m = re.search(r"sn=([0-9a-f]+)", url)
        return m.group(1) if m else "wechat_article"
