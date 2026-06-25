"""评论洞察：高频词 + 朴素情绪倾向 + 高赞原话摘录。

纯本地、零依赖（不调用任何大模型）。这是"够用就好"的轻量版；
要更准的情绪/聚类，可在此基础上接你自己的 LLM。
"""
from __future__ import annotations

import re
from collections import Counter

from ..schema import Post, Comment

# 极简情绪词典（demo 级，可自行扩充）
_POS = set("好 棒 爱 喜欢 赞 牛 强 优秀 感谢 实用 清晰 厉害 绝 笑死 哈哈 支持 期待".split())
_NEG = set("差 烂 失望 难 坑 骗 退 垃圾 无语 离谱 翻车 避雷 踩雷 麻烦 贵 慢".split())

_STOP = set("的 了 是 我 你 他 也 都 就 在 和 有 这 那 不 啊 吧 吗 呢 个 们 一个 什么 怎么".split())
_TOKEN = re.compile(r"[一-龥]{2,4}")


def _flatten(comments: list[Comment]) -> list[Comment]:
    out = []
    for c in comments:
        out.append(c)
        out.extend(_flatten(c.replies))
    return out


def analyze_comments(post: Post, top_words: int = 15, top_quotes: int = 5) -> dict:
    comments = _flatten(post.comments)
    texts = [c.content for c in comments if c.content]

    words = Counter()
    for t in texts:
        for w in _TOKEN.findall(t):
            if w not in _STOP:
                words[w] += 1

    pos = neg = 0
    for t in texts:
        p = sum(1 for w in _POS if w in t)
        n = sum(1 for w in _NEG if w in t)
        if p > n:
            pos += 1
        elif n > p:
            neg += 1

    quotes = sorted(comments, key=lambda c: c.like_count, reverse=True)[:top_quotes]

    return {
        "comment_count": len(comments),
        "sentiment": {"positive": pos, "negative": neg,
                      "neutral": len(texts) - pos - neg},
        "top_words": words.most_common(top_words),
        "top_quotes": [{"like": c.like_count, "text": c.content} for c in quotes],
    }


def insight_markdown(post: Post, insight: dict) -> str:
    s = insight["sentiment"]
    lines = [
        f"# 评论洞察 · {post.title}",
        "",
        f"- 来源：{post.platform} | {post.url}",
        f"- 评论总数（含楼中楼）：{insight['comment_count']}",
        f"- 情绪倾向：👍 {s['positive']} / 😐 {s['neutral']} / 👎 {s['negative']}",
        "",
        "## 高频词",
        "",
        " ".join(f"`{w}×{n}`" for w, n in insight["top_words"]) or "（无）",
        "",
        "## 高赞原话",
        "",
    ]
    for q in insight["top_quotes"]:
        lines.append(f"> ({q['like']}赞) {q['text']}")
        lines.append("")
    return "\n".join(lines)
