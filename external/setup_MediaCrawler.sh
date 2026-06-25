#!/bin/bash
set -e
cd "$(dirname "$0")/MediaCrawler"
python3 -m venv .venv
.venv/bin/python -m pip install -q -r requirements.txt
.venv/bin/python -m playwright install chromium
echo "MediaCrawler ready (需用 --cookie 传入登录态)"
