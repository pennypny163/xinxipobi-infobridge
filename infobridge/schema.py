"""统一数据模型 —— 所有平台抓取后都归一到这套结构。

这是"标准化层"的核心：不管来源是公众号还是 B 站，下游分析/再利用
都只面对 Post / Comment / Author 这几个类，互不耦合。
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


@dataclass
class Author:
    name: str = ""
    uid: str = ""
    url: str = ""


@dataclass
class MediaAsset:
    kind: str = "image"          # image | video | audio
    url: str = ""
    local_path: str = ""         # 本地化后的相对路径


@dataclass
class Comment:
    """评论。注意：刻意不保留 IP/年龄/学历/公司等他人画像字段（守红线）。"""
    cid: str = ""
    author_name: str = ""        # 仅留昵称用于上下文，可经 guardrails 脱敏
    content: str = ""
    like_count: int = 0
    time: str = ""
    replies: list["Comment"] = field(default_factory=list)


@dataclass
class Post:
    platform: str = ""           # wechat | xhs | bilibili | weibo | zhihu
    post_id: str = ""
    url: str = ""
    title: str = ""
    author: Author = field(default_factory=Author)
    publish_time: str = ""
    content_md: str = ""         # 正文 Markdown
    summary: str = ""
    media: list[MediaAsset] = field(default_factory=list)
    stats: dict = field(default_factory=dict)   # 互动数：view/like/comment/share...
    comments: list[Comment] = field(default_factory=list)
    raw: dict = field(default_factory=dict)     # 调试用原始片段
    fetched_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop("raw", None)       # 默认不导出原始数据，保持 metadata 干净
        return d

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
