#!/usr/bin/env bash
set -Eeuo pipefail
APP_DIR="${APP_DIR:-/opt/nrone}"
SERVICE_NAME="nrone"
if [[ "${EUID}" -ne 0 ]]; then echo "این نصب‌کننده باید با sudo اجرا شود."; exit 1; fi
read -rp "آدرس GitHub پروژه [https://github.com/NR-Vortex/NRONE.git]: " REPO_URL
REPO_URL="${REPO_URL:-https://github.com/NR-Vortex/NRONE.git}"
read -rp "توکن ربات تلگرام: " BOT_TOKEN
read -rp "Chat ID مالک: " OWNER_ID
read -rp "دامنه Mini App (اختیاری): " MINIAPP_DOMAIN
if [[ -z "${BOT_TOKEN}" || -z "${OWNER_ID}" ]]; then echo "توکن و Chat ID مالک اجباری هستند."; exit 1; fi
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y git python3 python3-venv python3-pip curl
mkdir -p "${APP_DIR}"
if [[ -d "${APP_DIR}/.git" ]]; then git -C "${APP_DIR}" pull --ff-only; else git clone "${REPO_URL}" "${APP_DIR}"; fi
cd "${APP_DIR}"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt cryptography packaging 'qrcode[pil]'
cat > .env <<EOF
APP_NAME=NR TEAM
APP_VERSION=1.0.0
DEBUG=false
DATABASE_URL=sqlite+aiosqlite:///./data/bot.db
BOT_TOKEN=${BOT_TOKEN}
ADMIN_IDS=${OWNER_ID}
OWNER_CHAT_ID=${OWNER_ID}
MINIAPP_DOMAIN=${MINIAPP_DOMAIN}
PANEL_ENCRYPTION_KEY=
EOF
chmod 600 .env
mkdir -p data logs
install -m 0644 deploy/nrone.service /etc/systemd/system/${SERVICE_NAME}.service
install -m 0755 deploy/nrone-cli.sh /usr/local/bin/nrone
sed -i "s|__APP_DIR__|${APP_DIR}|g" /etc/systemd/system/${SERVICE_NAME}.service
systemctl daemon-reload
systemctl enable --now "${SERVICE_NAME}"
echo "نصب NRONE انجام شد. وضعیت: systemctl status ${SERVICE_NAME}"
