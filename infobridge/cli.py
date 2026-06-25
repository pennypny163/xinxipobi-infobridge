"""InfoBridge 命令行入口 —— URL/平台路由 + 全流程编排。

用法：
  infobridge auto  <url>                 # 自动识别平台
  infobridge wechat <url>
  infobridge bilibili <url> [--pages N] [--no-danmu]
  infobridge weibo <url> --cookie "..."
  infobridge zhihu <url>
  infobridge xhs   <本地HTML文件>

通用选项：
  --cookie "..."      传入你自己的登录态（仅微博/知乎回答/小红书需要）
  --no-comments       不抓评论
  --localize-images   下载正文图片到本地
  --out DIR           输出根目录（默认 ./output）
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .ingest.wechat import WechatFetcher
from .ingest.bilibili import BilibiliFetcher
from .ingest.weibo import WeiboFetcher
from .ingest.zhihu import ZhihuFetcher
from .ingest.xiaohongshu import XiaohongshuFetcher
from .normalize.media import localize_images
from .analyze.comments import analyze_comments, insight_markdown
from .reuse.knowledge_card import to_knowledge_card
from .guardrails import redact_pii, mask_nickname

FETCHERS = {
    "wechat": WechatFetcher,
    "bilibili": BilibiliFetcher,
    "weibo": WeiboFetcher,
    "zhihu": ZhihuFetcher,
    "xhs": XiaohongshuFetcher,
}

DOMAIN_MAP = [
    ("mp.weixin.qq.com", "wechat"),
    ("bilibili.com", "bilibili"), ("b23.tv", "bilibili"),
    ("xiaohongshu.com", "xhs"), ("xhslink.com", "xhs"),
    ("zhuanlan.zhihu.com", "zhihu"), ("zhihu.com", "zhihu"),
    ("weibo.com", "weibo"), ("m.weibo.cn", "weibo"),
]


def detect_platform(target: str) -> str:
    for dom, plat in DOMAIN_MAP:
        if dom in target:
            return plat
    if target.endswith((".html", ".htm")):
        return "xhs"          # 本地 HTML 默认按小红书离线解析
    raise SystemExit(f"无法识别平台，请显式指定子命令。target={target}")


def _fetch_post(platform: str, target: str, args):
    """按 provider 选择抓取后端:external=真实开源项目(路线A);native=自带轻量实现。"""
    if args.provider == "external":
        from .adapters.dispatch import get_external_adapter
        return get_external_adapter(platform, cookie=args.cookie).fetch(target)

    # native:InfoBridge 自研兜底
    fetcher = FETCHERS[platform](cookie=args.cookie)
    kwargs = {}
    if platform == "bilibili":
        kwargs = {"with_comments": 0 if args.no_comments else args.pages,
                  "with_danmu": not args.no_danmu}
    elif platform == "weibo":
        kwargs = {"with_comments": not args.no_comments}
    return fetcher.fetch(target, **kwargs)


def run(platform: str, target: str, args) -> Path:
    post = _fetch_post(platform, target, args)

    # 合规层：正文 + 评论脱敏
    post.content_md = redact_pii(post.content_md)
    for c in _walk(post.comments):
        c.content = redact_pii(c.content)
        if args.mask_names:
            c.author_name = mask_nickname(c.author_name)

    out_dir = Path(args.out) / platform / _safe(post.post_id)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.localize_images and post.content_md:
        post.content_md = localize_images(post.content_md, out_dir, referer=post.url)

    # 1) 知识卡片（正文沉淀）
    (out_dir / "card.md").write_text(to_knowledge_card(post), encoding="utf-8")
    # 2) 结构化 metadata
    (out_dir / "metadata.json").write_text(post.to_json(), encoding="utf-8")
    # 3) 评论 + 洞察
    if post.comments:
        (out_dir / "comments.json").write_text(
            json.dumps([_c2d(c) for c in post.comments], ensure_ascii=False, indent=2),
            encoding="utf-8")
        insight = analyze_comments(post)
        (out_dir / "insight.md").write_text(insight_markdown(post, insight), encoding="utf-8")
    # 4) B 站弹幕
    if post.raw.get("danmu"):
        (out_dir / "danmu.txt").write_text("\n".join(post.raw["danmu"]), encoding="utf-8")

    return out_dir


def _walk(comments):
    for c in comments:
        yield c
        yield from _walk(c.replies)


def _c2d(c):
    return {"author": c.author_name, "content": c.content, "like": c.like_count,
            "time": c.time, "replies": [_c2d(r) for r in c.replies]}


def _safe(s: str) -> str:
    return "".join(ch for ch in str(s) if ch.isalnum() or ch in "-_")[:60] or "item"


def main(argv=None):
    p = argparse.ArgumentParser(prog="infobridge", description="中文信息破壁工具集（自用版）")
    p.add_argument("platform", choices=["auto", *FETCHERS], help="平台 / auto 自动识别")
    p.add_argument("target", help="链接，或小红书本地 HTML 文件路径")
    p.add_argument("--provider", choices=["external", "native"], default="external",
                   help="external=真实开源项目(路线A,默认) / native=自带轻量实现(兜底)")
    p.add_argument("--cookie", default="", help="你自己的登录态 Cookie")
    p.add_argument("--pages", type=int, default=1, help="评论抓取页数（B站native）")
    p.add_argument("--no-comments", action="store_true")
    p.add_argument("--no-danmu", action="store_true")
    p.add_argument("--localize-images", action="store_true", help="下载正文图片到本地")
    p.add_argument("--mask-names", action="store_true", help="评论昵称脱敏")
    p.add_argument("--out", default="output")
    args = p.parse_args(argv)

    platform = detect_platform(args.target) if args.platform == "auto" else args.platform
    from .adapters.base import MissingDependency, AdapterError
    try:
        out_dir = run(platform, args.target, args)
    except (NotImplementedError, MissingDependency) as e:
        print(f"\n[需要准备外部依赖/登录态]\n{e}\n", file=sys.stderr)
        return 2
    except AdapterError as e:
        print(f"\n[外部项目抓取失败] {e}\n", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"\n[抓取失败] {type(e).__name__}: {e}\n", file=sys.stderr)
        return 1

    provider = "native" if args.provider == "native" else \
        __import__("infobridge.adapters.dispatch", fromlist=["PROVIDER_OF"]).PROVIDER_OF.get(platform, "?")
    print(f"✅ 完成 · 平台={platform} · provider={args.provider}({provider})")
    print(f"   输出目录：{out_dir}")
    for f in sorted(out_dir.glob("*")):
        print(f"   - {f.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
