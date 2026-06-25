#!/bin/bash
set -e
cd "$(dirname "$0")/wechat-article-for-ai"
python3.13 -m venv .venv
.venv/bin/python -m pip install -q -r requirements.txt
echo "wechat-article-for-ai ready (Camoufox 浏览器将在首次抓取时下载)"
