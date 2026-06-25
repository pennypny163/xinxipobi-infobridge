"""fetcher 公共基础：带 UA / 节流 / Cookie 的会话。"""
from __future__ import annotations

from urllib.parse import urlparse

import requests

from ..guardrails import throttle

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")


class BaseFetcher:
    platform = "base"

    def __init__(self, cookie: str = "", min_interval: float = 1.5):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": UA})
        if cookie:
            self.session.headers["Cookie"] = cookie
        self.min_interval = min_interval

    def get(self, url: str, **kw) -> requests.Response:
        host = urlparse(url).netloc
        throttle(host, self.min_interval)          # 合规层：自动限速
        kw.setdefault("timeout", 15)
        resp = self.session.get(url, **kw)
        resp.raise_for_status()
        return resp

    def fetch(self, url: str, **kw):               # 子类实现，返回 Post
        raise NotImplementedError
