"""B 站视频 → Post：视频信息 + 评论 + 弹幕。

全部走公开接口，无需登录：
- 视频信息: /x/web-interface/view
- 评论:     /x/v2/reply        (热评 sort=2)
- 弹幕:     comment.bilibili.com/{cid}.xml  (实时弹幕池 XML)
"""
from __future__ import annotations

import re
from xml.etree import ElementTree as ET

from .base import BaseFetcher
from ..schema import Post, Author, Comment

VIEW_API = "https://api.bilibili.com/x/web-interface/view"
REPLY_API = "https://api.bilibili.com/x/v2/reply"
DANMU_API = "https://comment.bilibili.com/{cid}.xml"


class BilibiliFetcher(BaseFetcher):
    platform = "bilibili"

    def fetch(self, url: str, with_comments: int = 1, with_danmu: bool = True, **_) -> Post:
        self.session.headers["Referer"] = "https://www.bilibili.com"
        if "b23.tv" in url:                       # 短链：先跟随重定向拿到真实地址
            url = self.get(url, allow_redirects=True).url
        bvid = self._extract_bvid(url)
        data = self.get(VIEW_API, params={"bvid": bvid}).json()["data"]
        aid, cid = data["aid"], data["cid"]

        post = Post(
            platform=self.platform,
            post_id=bvid,
            url=f"https://www.bilibili.com/video/{bvid}",
            title=data["title"],
            author=Author(name=data["owner"]["name"], uid=str(data["owner"]["mid"])),
            publish_time=self._ts(data["pubdate"]),
            content_md=data.get("desc", ""),
            summary=(data.get("desc", "") or "")[:120],
        )
        st = data["stat"]
        post.stats = {k: st.get(k, 0) for k in
                      ("view", "danmaku", "reply", "favorite", "coin", "share", "like")}

        if with_comments:
            post.comments = self._fetch_comments(aid, pages=with_comments)
        if with_danmu:
            post.raw["danmu"] = self._fetch_danmu(cid)
            post.stats["danmu_fetched"] = len(post.raw["danmu"])
        return post

    def _fetch_comments(self, aid: int, pages: int = 1) -> list[Comment]:
        out: list[Comment] = []
        for pn in range(1, pages + 1):
            try:
                d = self.get(REPLY_API, params={"type": 1, "oid": aid, "pn": pn, "sort": 2}).json()
            except Exception:
                break
            replies = (d.get("data") or {}).get("replies") or []
            if not replies:
                break
            for r in replies:
                out.append(self._to_comment(r))
        return out

    def _fetch_danmu(self, cid: int) -> list[str]:
        try:
            xml = self.get(DANMU_API.format(cid=cid)).content
        except Exception:
            return []
        root = ET.fromstring(xml)
        return [d.text for d in root.findall("d") if d.text]

    @staticmethod
    def _to_comment(r: dict) -> Comment:
        c = Comment(
            cid=str(r.get("rpid", "")),
            author_name=r.get("member", {}).get("uname", ""),
            content=r.get("content", {}).get("message", ""),
            like_count=r.get("like", 0),
            time=BilibiliFetcher._ts(r.get("ctime", 0)),
        )
        for sub in (r.get("replies") or [])[:5]:
            c.replies.append(BilibiliFetcher._to_comment(sub))
        return c

    @staticmethod
    def _ts(t) -> str:
        from datetime import datetime
        try:
            return datetime.fromtimestamp(int(t)).strftime("%Y-%m-%d %H:%M")
        except Exception:
            return ""

    @staticmethod
    def _extract_bvid(url: str) -> str:
        m = re.search(r"(BV[0-9A-Za-z]{10})", url)
        if not m:
            raise ValueError(f"无法从链接解析 BV 号: {url}")
        return m.group(1)
