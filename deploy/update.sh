#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR="${APP_DIR:-/opt/nrone}"
SERVICE_NAME="nrone"
if [[ "${EUID}" -ne 0 ]]; then echo "این اسکریپت باید با sudo اجرا شود."; exit 1; fi
cd "${APP_DIR}"
systemctl stop "${SERVICE_NAME}"
git fetch origin
git checkout master
git pull --ff-only origin master
source .venv/bin/activate
python -m pip install -r requirements.txt cryptography packaging 'qrcode[pil]'
systemctl start "${SERVICE_NAME}"
systemctl is-active --quiet "${SERVICE_NAME}"
echo "NRONE با موفقیت به‌روزرسانی شد."
