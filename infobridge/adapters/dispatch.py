"""平台 → 外部 adapter 的路由。

provider 选择策略:
  external(默认):用真实开源项目抓取(路线 A)。
  native        :用 InfoBridge 自带的轻量实现(无需外部仓库,反爬弱,用于兜底/对照)。
"""
from __future__ import annotations

from .xhs import XHSAdapter
from .wechat import WechatAdapter
from .mediacrawler import MediaCrawlerAdapter


def get_external_adapter(platform: str, cookie: str = ""):
    if platform == "xhs":
        return XHSAdapter(cookie=cookie)
    if platform == "wechat":
        return WechatAdapter(cookie=cookie)
    if platform in ("bilibili", "zhihu", "weibo"):
        return MediaCrawlerAdapter(platform, cookie=cookie)
    raise ValueError(f"无外部适配器:{platform}")


# 每个平台用哪个真实仓库(用于报告/文档)
PROVIDER_OF = {
    "wechat": "wechat-article-for-ai",
    "xhs": "XHS-Downloader",
    "bilibili": "MediaCrawler",
    "zhihu": "MediaCrawler",
    "weibo": "MediaCrawler",
}
