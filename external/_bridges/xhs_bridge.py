"""Bridge: 调用 XHS-Downloader 真实代码(source.XHS.extract),输出统一 JSON。

由 InfoBridge 的 xhs adapter 以子进程方式调用。必须在 XHS-Downloader 仓库根目录、
用其专属 venv 运行(它要求 Python>=3.12)。

用法:  python xhs_bridge.py <小红书链接> [cookie]
输出:  stdout 一行 JSON(XHS-Downloader 返回的作品详情字典)
"""
import asyncio
import json
import sys

from source import XHS  # 来自 XHS-Downloader 仓库


async def main():
    url = sys.argv[1]
    cookie = sys.argv[2] if len(sys.argv) > 2 else ""
    async with XHS(
        cookie=cookie,
        image_download=False,      # 胶水层只要元数据/下载地址,文件下载交给上层决定
        video_download=False,
        download_record=False,
        record_data=False,
    ) as xhs:
        data = await xhs.extract(url, download=False)  # 真实抓取
        print(json.dumps(data, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
