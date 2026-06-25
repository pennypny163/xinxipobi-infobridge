#!/bin/bash
set -e
cd "$(dirname "$0")/XHS-Downloader"
python3.13 -m venv .venv
.venv/bin/python -m pip install -q -r requirements.txt
echo "XHS-Downloader ready"
