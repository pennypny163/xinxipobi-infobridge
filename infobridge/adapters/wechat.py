"""微信公众号适配器 → 调用 bzd6661/wechat-article-for-ai。

用到该项目的部分:
  - 它的 CLI(main.py):输入公众号文章 URL → 输出带 YAML frontmatter 的 Markdown
    + 本地化图片。
  - 它的反检测抓取(Camoufox 隐身 Firefox)、networkidle 等待、3× 重试、
    验证码检测、<mpvoice>/<mpvideo> 媒体提取 —— 全部由其内部承担,这正是
    我们"吃成熟度"的地方(比自研正则解析稳得多)。

调用方式:子进程跑 `python main.py <url> -o <tmp>`,再读它生成的 .md 还原成 Post。
"""
from __future__ import annotations

import re
import tempfile
from pathlib import Path

from .base import ExternalAdapter, AdapterError
from ..schema import Post, Author


class WechatAdapter(ExternalAdapter):
    repo_name = "wechat-article-for-ai"
    platform = "wechat"

    def fetch(self, target: str, **_) -> Post:
        self.preflight()
        out = Path(tempfile.mkdtemp(prefix="ib_wechat_"))
        proc = self.run_subprocess(["main.py", target, "-o", str(out)], timeout=240)

        md_files = list(out.rglob("*.md"))
        if not md_files:
            raise AdapterError(
                "wechat-article-for-ai 未生成 Markdown。可能是首次运行需下载 Camoufox 浏览器,"
                "或文章触发了验证码。\n"
                f"  stderr:{proc.stderr.strip()[-300:]}")
        return self._from_md(md_files[0].read_text(encoding="utf-8"), target, out)

    def _from_md(self, text: str, url: str, out_dir: Path) -> Post:
        meta, body = self._split_frontmatter(text)
        post = Post(
            platform=self.platform,
            post_id=self._slug(meta.get("title", "wechat")),
            url=meta.get("source", url),
            title=meta.get("title", ""),
            author=Author(name=meta.get("author", ""), url=url),
            publish_time=meta.get("date", ""),
            content_md=body.strip(),
        )
        post.raw["provider"] = "wechat-article-for-ai"
        post.raw["output_dir"] = str(out_dir)     # 图片已被它本地化到此目录
        return post

    @staticmethod
    def _split_frontmatter(text: str):
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
        if not m:
            return {}, text
        meta = {}
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"').strip("'")
        return meta, m.group(2)

    @staticmethod
    def _slug(s: str) -> str:
        return re.sub(r"[^\w一-鿿-]", "_", s)[:40] or "wechat"
