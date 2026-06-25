"""知乎 → Post。

- 专栏文章 zhuanlan.zhihu.com/p/* : 公开 HTML，可直接解析（demo 主路径）。
- 回答 zhihu.com/question/*/answer/* : 需登录 Cookie，给出提示走通用模式。

知乎那批老爬虫仓库维护普遍很旧，这里不依赖它们，直接走"公开网页转 Markdown"，
更稳，也更贴合自用归档。
"""
from __future__ import annotations

import json
import re

from bs4 import BeautifulSoup

from .base import BaseFetcher
from ..schema import Post, Author
from ..normalize.html_to_markdown import to_markdown


class ZhihuFetcher(BaseFetcher):
    platform = "zhihu"

    def fetch(self, url: str, **_) -> Post:
        if "zhuanlan.zhihu.com/p/" in url:
            return self._fetch_article(url)
        raise NotImplementedError(
            "知乎回答/问题页需要登录 Cookie 才能稳定获取。\n"
            "  · 自用建议：用 --cookie 传入你自己的知乎 Cookie，或\n"
            "  · 改用通用网页转 Markdown（normalize 层）处理已在浏览器打开的页面。\n"
            "  demo 当前仅内置公开『专栏文章 zhuanlan.zhihu.com/p/xxx』直连解析。")

    def _fetch_article(self, url: str) -> Post:
        html = self.get(url).text
        soup = BeautifulSoup(html, "lxml")

        title = self._sel(soup, "h1.Post-Title") or self._meta(soup, "og:title")
        author = self._sel(soup, ".AuthorInfo-name") or self._meta(soup, "og:article:author")
        content_el = soup.select_one("div.Post-RichTextContainer") or soup.select_one(".RichText")
        content_md = to_markdown(str(content_el)) if content_el else ""

        post = Post(
            platform=self.platform,
            post_id=self._pid(url),
            url=url,
            title=title,
            author=Author(name=author, url=url),
            publish_time=self._publish_time(soup),
            content_md=content_md,
            summary=self._meta(soup, "og:description"),
        )
        return post

    @staticmethod
    def _sel(soup, sel):
        el = soup.select_one(sel)
        return el.get_text(strip=True) if el else ""

    @staticmethod
    def _meta(soup, prop):
        el = soup.find("meta", property=prop) or soup.find("meta", attrs={"itemprop": prop})
        return el["content"].strip() if el and el.get("content") else ""

    def _publish_time(self, soup):
        for s in soup.find_all("script", type="application/ld+json"):
            try:
                d = json.loads(s.string or "{}")
                if d.get("datePublished"):
                    return d["datePublished"][:10]
            except Exception:
                continue
        return ""

    @staticmethod
    def _pid(url):
        m = re.search(r"/p/(\d+)", url)
        return m.group(1) if m else "zhihu_article"
