"""B站 / 知乎 / 微博 适配器 → 调用 NanmiCoder/MediaCrawler。

用到该项目的部分:
  - 它的多平台 detail 抓取(--type detail):对指定帖子/视频抓正文 + 评论 + 二级评论。
  - 各平台的签名/登录态/请求封装(media_platform/<bili|zhihu|weibo>/)。
  - 它的数据落地(store/,SAVE_DATA_OPTION=json)。
  这些是 MediaCrawler 作为"中文社媒采集总引擎"的核心能力,我们直接复用。

调用方式:
  1) 用一个临时 config 覆盖(写入 <PLATFORM>_SPECIFIED_ID_LIST / URL_LIST、
     LOGIN_TYPE=cookie、COOKIES、SAVE_DATA_OPTION=json);
  2) 子进程跑 `python main.py --platform <p> --lt cookie --type detail`;
  3) 读 data/<platform>/json/*.json → Post。

⚠️ MediaCrawler 需要:Playwright 浏览器 + 你自己的登录 Cookie。无 Cookie 抓不到,
   这是路线 A "依赖变重、要管登录态" 的代价。预检会给出明确提示。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .base import ExternalAdapter, AdapterError, MissingDependency
from ..schema import Post, Author, Comment

# InfoBridge 平台名 → MediaCrawler 平台代号 + 指定列表的 config 键
PLATFORM_MAP = {
    "bilibili": ("bili", "BILI_SPECIFIED_ID_LIST"),
    "zhihu": ("zhihu", "ZHIHU_SPECIFIED_ID_LIST"),
    "weibo": ("wb", "WEIBO_SPECIFIED_ID_LIST"),
}


class MediaCrawlerAdapter(ExternalAdapter):
    repo_name = "MediaCrawler"

    def __init__(self, platform: str, cookie: str = ""):
        super().__init__(cookie=cookie)
        if platform not in PLATFORM_MAP:
            raise AdapterError(f"MediaCrawler 适配器不支持平台:{platform}")
        self.platform = platform
        self.mc_code, self.id_key = PLATFORM_MAP[platform]

    def preflight(self) -> None:
        super().preflight()
        if not self.cookie:
            raise MissingDependency(
                f"MediaCrawler 抓取 {self.platform} 需要你自己的登录 Cookie。\n"
                f"  用法:--cookie \"你在浏览器里登录{self.platform}后的 Cookie\"\n"
                f"  (MediaCrawler 用它绕过登录墙;不内置任何破解。)")

    def fetch(self, target: str, **_) -> Post:
        self.preflight()
        self._write_override(target)
        proc = self.run_subprocess(
            ["main.py", "--platform", self.mc_code, "--lt", "cookie", "--type", "detail"],
            timeout=300)
        data = self._read_output()
        if not data:
            raise AdapterError(
                "MediaCrawler 未产出数据。请确认:① 已 `playwright install`;"
                "② Cookie 有效且未过期;③ 链接对应公开内容。\n"
                f"  stderr:{proc.stderr.strip()[-300:]}")
        return self._to_post(data, target)

    def _write_override(self, target: str) -> None:
        """生成一个 config 覆盖文件,被 MediaCrawler 的 config 包优先加载。"""
        ovr = self.repo_dir / "config" / "_infobridge_override.py"
        ident = self._extract_id(target)
        lines = [
            "# 由 InfoBridge 自动生成,单次抓取用",
            "import config.base_config as _b",
            f"_b.{self.id_key} = [{ident!r}]",
            "_b.LOGIN_TYPE = 'cookie'",
            f"_b.COOKIES = {self.cookie!r}",
            "_b.SAVE_DATA_OPTION = 'json'",
            "_b.CRAWLER_TYPE = 'detail'",
            "_b.ENABLE_GET_COMMENTS = True",
            "_b.HEADLESS = True",
        ]
        ovr.write_text("\n".join(lines), encoding="utf-8")

    def _read_output(self):
        out_dir = self.repo_dir / "data" / self.mc_code / "json"
        files = sorted(out_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not files:
            return None
        items = json.loads(files[0].read_text(encoding="utf-8"))
        return items[0] if isinstance(items, list) and items else items or None

    def _to_post(self, d: dict, url: str) -> Post:
        post = Post(
            platform=self.platform,
            post_id=str(d.get("note_id") or d.get("aid") or d.get("video_id")
                        or d.get("content_id") or d.get("id") or "mc"),
            url=url,
            title=d.get("title") or d.get("desc") or d.get("content", "")[:40],
            author=Author(name=d.get("nickname") or d.get("user_name") or "",
                          uid=str(d.get("user_id") or "")),
            publish_time=str(d.get("create_time") or d.get("publish_time") or d.get("time") or ""),
            content_md=d.get("desc") or d.get("content") or d.get("title") or "",
        )
        post.stats = {k: d[k] for k in
                      ("liked_count", "video_play_count", "comment_count",
                       "collected_count", "share_count", "viewd_count")
                      if k in d}
        post.raw["provider"] = "MediaCrawler"
        return post

    @staticmethod
    def _extract_id(url: str) -> str:
        for pat in (r"(BV[0-9A-Za-z]{10})", r"answer/(\d+)", r"/p/(\d+)",
                    r"status[^/]*/(\w+)", r"/(\d{6,})"):
            m = re.search(pat, url)
            if m:
                return m.group(1) if m.groups() else m.group(0)
        return url
