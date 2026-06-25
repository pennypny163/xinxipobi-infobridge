# 外部依赖准备(路线 A)

InfoBridge 把下列开源项目当**外部依赖/子进程**调用,各自用独立 venv 隔离
(它们 Python 版本与依赖互相冲突)。已克隆到本目录。

| 平台 | 仓库 | 专属 venv | 额外要求 |
|---|---|---|---|
| 微信 | wechat-article-for-ai | Py3.12+ | 首次运行自动下载 Camoufox 浏览器(~150MB) |
| 小红书 | XHS-Downloader | Py3.12+ | 链接需含 xsec_token;深度数据建议传 cookie |
| B站/知乎/微博 | MediaCrawler | Py3.9+ | `playwright install` + 你的登录 Cookie |
| 微博(整号归档,可选) | weibo-crawler | Py3.9+ | 你的微博 Cookie |

## 一键安装(已完成的无需重跑)

```bash
# 微信
bash external/setup_wechat-article-for-ai.sh
# 小红书
bash external/setup_XHS-Downloader.sh
# B站/知乎/微博
bash external/setup_MediaCrawler.sh   # 较重:含 playwright 浏览器
```

## 各项目登录态怎么给

- **小红书**:浏览器登录后,F12→复制任一请求的 Cookie 头,用 `--cookie "..."` 传入(可选,但能拿到更全数据)。
- **MediaCrawler(B站/知乎/微博)**:`--cookie "..."` 传入对应平台登录后的 Cookie。InfoBridge 会写进 MediaCrawler 的临时 config(`LOGIN_TYPE=cookie`),不内置任何破解。
- **微信**:公开文章无需登录;若遇验证码,用 `--no-headless` 让浏览器弹出手动过验证。
