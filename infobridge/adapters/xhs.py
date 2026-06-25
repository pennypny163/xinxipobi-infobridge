"""小红书适配器 → 调用 JoeanAmier/XHS-Downloader。

用到该项目的部分:
  - source.XHS.extract(url, download)  —— 它的作品信息采集核心(含链接解析、
    下载地址提取、图文/视频字段)。这是 XHS-Downloader 的"作品采集"能力。
  - 它自带的反爬/请求封装(httpx[http2]、重试、cookie 处理)由其内部承担。

调用方式:子进程跑仓库内的 xhs_bridge.py(用 XHS-Downloader 专属 venv,需 Py>=3.12),
bridge 打印 JSON,本适配器解析最后一行 JSON → Post。
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from .base import ExternalAdapter, AdapterError
from ..schema import Post, Author, MediaAsset

BRIDGE_SRC = Path(__file__).resolve().parents[2] / "external" / "_bridges" / "xhs_bridge.py"


class XHSAdapter(ExternalAdapter):
    repo_name = "XHS-Downloader"
    platform = "xhs"

    def fetch(self, target: str, **_) -> Post:
        self.preflight()
        bridge = self.repo_dir / "xhs_bridge.py"
        if not bridge.exists():               # 把 bridge 拷进仓库,使其能 import source
            shutil.copy(BRIDGE_SRC, bridge)

        args = [str(bridge), target]
        if self.cookie:
            args.append(self.cookie)
        proc = self.run_subprocess(args)

        data = self._parse_json_tail(proc.stdout)
        if not data:
            raise AdapterError(
                "XHS-Downloader 未取到数据。常见原因:链接缺少 xsec_token,"
                "或需要在已登录浏览器复制完整分享链接 / 传入 --cookie。\n"
                f"  XHS 输出:{proc.stdout.strip()[-300:]}")
        return self._to_post(data, target)

    @staticmethod
    def _parse_json_tail(stdout: str):
        """XHS-Downloader 会往 stdout 打进度文案,取最后一行能解析的 JSON。"""
        for line in reversed([l for l in stdout.splitlines() if l.strip()]):
            try:
                d = json.loads(line)
                return d[0] if isinstance(d, list) and d else (d or None)
            except (json.JSONDecodeError, IndexError):
                continue
        return None

    def _to_post(self, d: dict, url: str) -> Post:
        post = Post(
            platform=self.platform,
            post_id=str(d.get("作品ID") or d.get("id") or "xhs"),
            url=url,
            title=d.get("作品标题") or d.get("title") or "",
            author=Author(name=d.get("作者昵称") or d.get("nickname") or "",
                          uid=str(d.get("作者ID") or "")),
            publish_time=d.get("发布时间") or d.get("time") or "",
            content_md=d.get("作品描述") or d.get("desc") or "",
        )
        # 下载地址:XHS-Downloader 已解析好图文/视频直链
        for u in (d.get("下载地址") or d.get("download_url") or []):
            kind = "video" if any(x in str(u).lower() for x in (".mp4", "video")) else "image"
            post.media.append(MediaAsset(kind=kind, url=u))
        post.stats = {k: d.get(k) for k in ("点赞数量", "收藏数量", "评论数量", "分享数量")
                      if d.get(k) is not None}
        post.raw["provider"] = "XHS-Downloader"
        return post
