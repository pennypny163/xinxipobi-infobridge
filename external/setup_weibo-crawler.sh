#!/bin/bash
set -e
cd "$(dirname "$0")/weibo-crawler"
python3 -m venv .venv
.venv/bin/python -m pip install -q -r requirements.txt
echo "weibo-crawler ready (整号归档用;需在 config.json 填 user_id + cookie)"
