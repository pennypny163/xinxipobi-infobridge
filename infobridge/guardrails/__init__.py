"""合规层 —— 限速 + 脱敏 + 来源记录。

这是自用工具的安全底座：决定安不安全的不是"用来干嘛"，而是两条客观动作：
(1) 不破解签名/访问控制； (2) 抓公开内容、不留他人个人画像。
"""
import re
import time
import random

# 简单的全局节流：每个 host 两次请求之间至少间隔 N 秒（带抖动）。
_last_hit: dict[str, float] = {}


def throttle(host: str, min_interval: float = 1.5) -> None:
    now = time.time()
    last = _last_hit.get(host, 0.0)
    wait = min_interval - (now - last)
    if wait > 0:
        time.sleep(wait + random.uniform(0, 0.4))
    _last_hit[host] = time.time()


# 个人信息脱敏：手机号、邮箱、QQ/微信号常见形态。
_PATTERNS = [
    (re.compile(r"1[3-9]\d{9}"), "[手机号]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[邮箱]"),
    (re.compile(r"\b\d{15}|\d{18}\b"), "[身份证]"),
]


def redact_pii(text: str) -> str:
    if not text:
        return text
    for pat, repl in _PATTERNS:
        text = pat.sub(repl, text)
    return text


def mask_nickname(name: str) -> str:
    """昵称弱脱敏：保留首尾字符，中间打码。用于评论导出。"""
    if not name or len(name) <= 2:
        return name
    return name[0] + "*" * (len(name) - 2) + name[-1]
