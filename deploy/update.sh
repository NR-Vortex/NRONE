#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR="${APP_DIR:-/opt/nrone}"
SERVICE_NAME="nrone"

BOT_TOKEN="$(grep '^BOT_TOKEN=' "${APP_DIR}/.env" | cut -d= -f2- || true)"
OWNER_CHAT_ID="$(grep '^OWNER_CHAT_ID=' "${APP_DIR}/.env" | cut -d= -f2- || true)"

notify_owner() {
  local text="$1"
  if [[ -n "${BOT_TOKEN}" && -n "${OWNER_CHAT_ID}" ]]; then
    curl -fsS -X POST "https://api.telegram.org/bot${BOT_TOKEN}/sendMessage" \
      --data-urlencode "chat_id=${OWNER_CHAT_ID}" \
      --data-urlencode "text=${text}" >/dev/null || true
  fi
}
if [[ "${EUID}" -ne 0 ]]; then echo "این اسکریپت باید با sudo اجرا شود."; exit 1; fi
cd "${APP_DIR}"
notify_owner "⏳ بروزرسانی NRONE شروع شد. ربات برای چند دقیقه خاموش می‌شود."
systemctl stop "${SERVICE_NAME}"
git fetch origin
git checkout master
git pull --ff-only origin master
source .venv/bin/activate
python -m pip install -r requirements.txt cryptography packaging 'qrcode[pil]'
systemctl start "${SERVICE_NAME}"
systemctl is-active --quiet "${SERVICE_NAME}"
NEW_VERSION="$(cat VERSION 2>/dev/null || echo unknown)"
notify_owner "✅ بروزرسانی NRONE با موفقیت انجام شد.\nنسخه جدید: ${NEW_VERSION}"
echo "NRONE با موفقیت به‌روزرسانی شد."
