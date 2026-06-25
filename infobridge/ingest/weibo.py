"""微博 → Post：基于 m.weibo.cn 的移动端 JSON 接口。

公开微博正文 + 热门评论。守红线：只取评论"内容"，主动丢弃
IP 属地 / 年龄 / 学历 / 公司等他人画像字段。
部分接口现在需要访客 Cookie；失败时给出明确提示而非静默。
"""
from __future__ import annotations

import re

from .base import BaseFetcher
from ..schema import Post, Author, Comment
from ..normalize.html_to_markdown import to_markdown

SHOW_API = "https://m.weibo.cn/statuses/show"
COMMENT_API = "https://m.weibo.cn/comments/hotflow"


class WeiboFetcher(BaseFetcher):
    platform = "weibo"

    def fetch(self, url: str, with_comments: bool = True, **_) -> Post:
        self.session.headers["Referer"] = "https://m.weibo.cn/"
        mid = self._extract_id(url)
        try:
            data = self.get(SHOW_API, params={"id": mid}).json()["data"]
        except Exception as e:
            raise RuntimeError(
                f"微博正文获取失败（{e}）。m.weibo.cn 可能需要登录后的 Cookie，"
                f"请用 --cookie 传入你自己浏览器里的微博 Cookie。") from e

        user = data.get("user") or {}
        post = Post(
            platform=self.platform,
            post_id=str(data.get("id", mid)),
            url=f"https://m.weibo.cn/detail/{mid}",
            title=(self._strip(data.get("text", ""))[:40] or "微博"),
            author=Author(name=user.get("screen_name", ""), uid=str(user.get("id", ""))),
            publish_time=data.get("created_at", ""),
            content_md=to_markdown(data.get("text", "")),
        )
        post.stats = {
            "reposts": data.get("reposts_count", 0),
            "comments": data.get("comments_count", 0),
            "attitudes": data.get("attitudes_count", 0),
        }
        if with_comments:
            post.comments = self._fetch_comments(mid)
        return post

    def _fetch_comments(self, mid: str) -> list[Comment]:
        try:
            d = self.get(COMMENT_API, params={"id": mid, "mid": mid, "max_id_type": 0}).json()
        except Exception:
            return []
        out: list[Comment] = []
        for item in (d.get("data") or {}).get("data") or []:
            # 刻意只取内容字段，不取 item['user'] 里的画像信息
            out.append(Comment(
                cid=str(item.get("id", "")),
                author_name=(item.get("user") or {}).get("screen_name", ""),
                content=self._strip(item.get("text", "")),
                like_count=item.get("like_count", 0),
                time=item.get("created_at", ""),
            ))
        return out

    @staticmethod
    def _strip(html: str) -> str:
        return re.sub(r"<[^>]+>", "", html or "").strip()

    @staticmethod
    def _extract_id(url: str) -> str:
        m = re.search(r"(?:detail|status|comment)/(\w+)", url) or re.search(r"/(\w{9,})", url)
        if not m:
            raise ValueError(f"无法从链接解析微博 id: {url}")
        return m.group(1)
