# InfoBridge · 中文信息破壁工具集（个人自用版 demo）

把**中文平台公开内容 → Markdown/结构化数据 → 评论洞察 → 知识库沉淀**串成一条流水线。

> **定位**：个人知识管理 / 学术研究 / 内容归档。
> **红线（贯穿全代码）**：① 只抓公开内容；② 不破解签名或访问控制；③ 不采集他人个人画像字段（IP/年龄/学历/公司…）。
> 详见 `infobridge/guardrails/`。

## 第三方项目归属与个人自用声明

本项目本身**不实现任何抓取**，只是一层"调度 + 统一 schema + 洞察 + 知识库"的胶水。
真正的内容获取由下列各自独立、各有其开源许可证的第三方项目完成，版权与维护均归原作者：

- 微信 → [bzd6661/wechat-article-for-ai](https://github.com/bzd6661/wechat-article-for-ai)
- 小红书 → [JoeanAmier/XHS-Downloader](https://github.com/JoeanAmier/XHS-Downloader)
- B站 / 知乎 / 微博 → [NanmiCoder/MediaCrawler](https://github.com/NanmiCoder/MediaCrawler)
- 微博整号归档（可选）→ [dataabc/weibo-crawler](https://github.com/dataabc/weibo-crawler)

这些项目**不随本仓库分发**，请按 [external/SETUP.md](external/SETUP.md) 自行克隆并遵守其各自许可证。

> ⚠️ **请仅用于个人知识管理 / 学术研究 / 内容归档**，遵守各平台服务条款与 robots 协议，
> 避免高频抓取或任何商业滥用。**不要分享带你 Cookie/登录态的配置，也不要将抓取到的内容打包外发**——
> 自己存档看是一回事，传播是另一回事（叠加著作权与个人信息保护问题）。使用本工具产生的一切后果由使用者自负。

## 两种 provider：external（默认）/ native

InfoBridge **自己不抓取**，而是把成熟开源项目当外部依赖/子进程调用（路线 A），
只做"调度 + 统一 schema + 洞察 + 知识库"这层胶水。每个平台对应一个真实仓库：

| 平台 | provider=external 用的真实仓库 | provider=native（自带兜底） |
|---|---|---|
| **微信** | `wechat-article-for-ai`（Camoufox 反检测 + 转 MD） | 自研 HTML→MD |
| **小红书** | `XHS-Downloader`（作品采集 + 下载地址） | 离线 HTML 解析 |
| **B 站** | `MediaCrawler`（detail：视频+评论+二级） | 公开 API（视频+评论+弹幕） |
| **知乎** | `MediaCrawler`（detail） | 专栏 HTML→MD |
| **微博** | `MediaCrawler`（detail）；整号归档可用 `weibo-crawler` | m.weibo.cn API |

- `--provider external`（默认）：吃外部项目处理反爬/签名/登录态的成熟度，**代价是依赖重、要管各自 Cookie**。需先按 [external/SETUP.md](external/SETUP.md) 装好。
- `--provider native`：InfoBridge 自带的轻量实现，无需外部仓库，反爬弱，用于兜底/对照（B 站 native 零登录开箱即用）。

> 逐项"用了哪个项目的哪个部分"见 [`docs/集成清单.md`](docs/集成清单.md)。

### 红线（对两种 provider 都成立）
小红书签名、知乎回答都需登录态。本工具集**不内置任何签名逆向**——external 模式把
**你自己的 Cookie** 通过 `--cookie` 传给外部项目去用；native 模式提供离线 HTML 通道。

## 架构

```
infobridge/
├── schema.py            统一数据模型 Post / Comment / Author / MediaAsset
├── ingest/              内容获取层（每平台一个 fetcher，登录态由调用方显式传入）
│   ├── wechat.py  bilibili.py  weibo.py  zhihu.py  xiaohongshu.py
├── normalize/           标准化层：html_to_markdown / 图片本地化
├── analyze/             洞察层：评论高频词 + 朴素情绪 + 高赞原话（纯本地，可接 LLM）
├── reuse/               再利用层：知识卡片（带 YAML frontmatter，直接进 Obsidian/Notion）
└── guardrails/          合规层：限速 + PII 脱敏 + 昵称打码
```

每次抓取在 `output/<平台>/<id>/` 下产出：
`card.md`（知识卡片）·`metadata.json`·`comments.json`·`insight.md`·`danmu.txt`（B站）。

## 安装

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## 用法

```bash
# 自动识别平台
python -m infobridge auto "https://www.bilibili.com/video/BVxxxx"

# B 站：抓 3 页评论 + 弹幕
python -m infobridge bilibili "https://www.bilibili.com/video/BVxxxx" --pages 3

# 微信公众号文章 → Markdown + 图片本地化
python -m infobridge wechat "https://mp.weixin.qq.com/s/xxxx" --localize-images

# 知乎专栏
python -m infobridge zhihu "https://zhuanlan.zhihu.com/p/xxxx"

# 微博（自备 Cookie）+ 评论昵称脱敏
python -m infobridge weibo "https://m.weibo.cn/detail/xxxx" --cookie "你的Cookie" --mask-names
```

常用选项：`--no-comments` `--no-danmu` `--localize-images` `--mask-names` `--out DIR`

## 已知边界 / 后续可扩展

- 中文分词用的是朴素正则，高频词偶有碎词；要更准可接 `jieba`。
- 情绪判断是 demo 级词典法；要更准在 `analyze/comments.py` 接你自己的 LLM。
- 微博/小红书/知乎回答的稳定抓取依赖你自备登录态，平台反爬随时可能变化。
- 本仓库可以分享**代码**；但**绝不要分享带你 Cookie 的配置**，也不要外发抓下来的内容。
