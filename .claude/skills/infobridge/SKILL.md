---
name: infobridge
description: 信息破壁——把微信公众号、小红书、B站、知乎、微博的一条链接，变成干净的 Markdown 知识卡片、结构化数据与评论洞察。当用户给出上述平台的链接并想要"下载/抓取/存档/转 Markdown/做评论分析/沉淀进知识库"，或说"破壁这条链接""把这篇存下来""分析评论区"时使用。底层调度真实开源项目（XHS-Downloader、wechat-article-for-ai、MediaCrawler）抓取，本工具只做调度与归一，不破解任何签名。
---

# 信息破壁 · InfoBridge

## 它是什么

每一堵墙后面，都关着一段你本可以带走的内容。

公众号的长文会折叠，小红书的笔记困在 App 里，B 站的弹幕飘过就散，知乎的回答藏在登录墙后，微博的评论区像退潮后再也找不回的沙滩。**信息破壁**做的事很简单：你递进去一条链接，它递回来一张可以放进你知识库、随时翻阅、永不失效的卡片——正文是干净的 Markdown，元数据规整成 JSON，评论区被读成一份洞察。

它自己不逞英雄。脏活累活——反爬、签名、登录态、验证码——都交给已经把这些坑踩平的成熟开源项目；本工具只当那个**沉默的调度者与翻译官**：把五个平台五种方言的输出，统一翻译成同一种结构。

## 何时唤起我

当用户做下面任何一件事：

- 丢来 `mp.weixin.qq.com` / `xiaohongshu.com` / `bilibili.com` / `zhihu.com` / `weibo.com` 的链接，想**下载、存档、转 Markdown**；
- 说"破壁这条""帮我存下来""转成知识卡片""沉淀进 Obsidian"；
- 想要**评论洞察**：高频词、情绪倾向、高赞原话；
- 想批量归档某平台内容到本地知识库。

## 一条铁律（先读，再动手）

本工具**不破解任何签名或访问控制**。小红书的 `x-s` 签名、知乎回答、B站/微博的登录墙——
凡是需要登录态的，都靠**用户自己浏览器里的 Cookie**，用 `--cookie` 传给外部项目去用。
绝不替用户做签名逆向。定位始终是：**个人知识管理 / 学术研究 / 内容归档**。

## 怎么动手

先定位 InfoBridge 仓库根目录（含 `infobridge/` 包的那一层）。本 skill 位于仓库的
`.claude/skills/infobridge/`，所以仓库根 = 本 skill 目录的上溯三级；通常它也就是用户
打开 Claude 的工作目录。进到该目录、备好解释器：

```bash
# 若当前已在仓库根（能看到 infobridge/ 目录）则无需 cd
cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)"

# 解释器：优先用本仓库 venv，没有就用系统 python3（首次需 pip install -r requirements.txt）
PY="$([ -x .venv/bin/python ] && echo .venv/bin/python || echo python3)"
```

> 首次使用：`python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`。

### 第一步：识别平台，选定 provider

- **默认 `--provider external`**：调真实开源项目抓取（成熟、抗反爬，但依赖重、可能要 Cookie）。
- **`--provider native`**：本工具自带的轻量实现，零外部依赖兜底。**B 站 native 零登录开箱即用**，最适合即时演示。

一条命令（`auto` 会自动识别平台）：

```bash
$PY -m infobridge auto "<链接>"                       # external 默认
$PY -m infobridge auto "<链接>" --provider native     # 兜底/演示
```

### 第二步：按平台给对的料

| 平台 | 推荐命令 | 要不要 Cookie |
|---|---|---|
| B 站 | `$PY -m infobridge bilibili "<链接>" --provider native` | ❌ 开箱即用 |
| 微信 | `$PY -m infobridge wechat "<链接>"` | ❌ 公开文章无需；遇验证码加 `--no-headless` 手动过 |
| 小红书 | `$PY -m infobridge xhs "<带xsec_token的链接>" --cookie "<你的Cookie>"` | ⚠️ 链接需含 xsec_token，深度数据建议带 Cookie |
| 知乎 | `$PY -m infobridge zhihu "<链接>" --cookie "<你的Cookie>"` | ⚠️ 回答需 Cookie；专栏可 `--provider native` 免登录 |
| 微博 | `$PY -m infobridge weibo "<链接>" --cookie "<你的Cookie>"` | ⚠️ 需 Cookie |

常用开关：`--localize-images`（图片落地本地）、`--mask-names`（评论昵称脱敏）、`--no-comments`、`--out <目录>`。

### 第三步：如果工具喊"需要准备外部依赖"

external 模式首次用某平台，可能提示装外部项目的依赖。照提示给用户念出对应命令即可：

```bash
bash external/setup_MediaCrawler.sh           # B站/知乎/微博（含 playwright 浏览器，较重）
bash external/setup_XHS-Downloader.sh         # 小红书（已就绪）
bash external/setup_wechat-article-for-ai.sh  # 微信（已就绪）
```

若用户当下没有 Cookie 或不想装重依赖，**主动建议改用 `--provider native`** 先拿到结果。

## 它递回来什么

每次抓取在 `output/<平台>/<id>/` 下落一组文件，向用户这样描述它们：

- **`card.md`** —— 带 YAML frontmatter 的知识卡片，可直接拖进 Obsidian / Notion，附"我的批注 / 可复用点"留白。
- **`metadata.json`** —— 标题、作者、时间、互动数的结构化数据。
- **`comments.json`** + **`insight.md`** —— 评论原文，以及读出来的洞察：高频词、情绪倾向（👍/😐/👎）、高赞原话摘录。
- **`danmu.txt`** —— B 站那一整条飘过的弹幕长河（native 模式）。

做完后，别只甩路径。**念给用户听**：这篇讲了什么、评论区在吵什么或夸什么、最高赞那句原话是什么——让破壁回来的不只是文件，而是已经被读过一遍的内容。

## 守好边界

- 抓取前确认是**公开内容**；评论默认建议加 `--mask-names`，正文已自动 PII 脱敏。
- 工具自带限速，别为了快去掉它。
- 这是个人自用工具：可以分享**项目代码**，但**绝不要分享带用户 Cookie 的配置**，也不要把抓下来的内容打包外发。
- 更细的"用了哪个项目的哪个部分"，见 [references/集成清单.md](references/集成清单.md)。
