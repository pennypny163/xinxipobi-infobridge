"""知识卡片生成：把一篇 Post 沉淀成标准知识库条目。

输出带 YAML frontmatter 的 Markdown，可直接进 Obsidian / Logseq / Notion。
"""
from __future__ import annotations

from ..schema import Post


def to_knowledge_card(post: Post) -> str:
    fm = [
        "---",
        f"title: {_yaml(post.title)}",
        f"platform: {post.platform}",
        f"author: {_yaml(post.author.name)}",
        f"publish_time: {post.publish_time}",
        f"source: {post.url}",
        f"fetched_at: {post.fetched_at}",
        f"stats: {post.stats}",
        "tags: [信息破壁, " + post.platform + "]",
        "---",
        "",
    ]
    body = [
        f"# {post.title}",
        "",
        f"> 来源：[{post.author.name or post.platform}]({post.url}) · {post.publish_time}",
        "",
    ]
    if post.summary:
        body += ["## 摘要", "", post.summary, ""]
    body += ["## 正文", "", post.content_md or "（无正文）", ""]

    if post.media:
        body += ["## 媒体资源", ""]
        for m in post.media:
            body.append(f"- [{m.kind}]({m.local_path or m.url})")
        body.append("")

    body += [
        "## 我的批注",
        "",
        "- ",
        "",
        "## 可复用点",
        "",
        "- ",
        "",
    ]
    return "\n".join(fm + body)


def _yaml(s: str) -> str:
    s = (s or "").replace('"', "'").replace("\n", " ")
    return f'"{s}"'
