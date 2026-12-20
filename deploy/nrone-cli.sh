#!/usr/bin/env bash
set -Eeuo pipefail

APP_DIR="${APP_DIR:-/opt/nrone}"
SERVICE_NAME="nrone"

usage() {
  echo "NRONE management CLI"
  echo "Usage: nrone {install|status|update|backup|logs|restart|version|help}"
}

case "${1:-help}" in
  install) bash "${APP_DIR}/deploy/install.sh" ;;
  status) systemctl status "${SERVICE_NAME}" --no-pager ;;
  restart) systemctl restart "${SERVICE_NAME}"; systemctl is-active "${SERVICE_NAME}" ;;
  logs) journalctl -u "${SERVICE_NAME}" -f ;;
  version) cat "${APP_DIR}/VERSION" ;;
  update) APP_DIR="${APP_DIR}" bash "${APP_DIR}/deploy/update.sh" ;;
  backup)
    mkdir -p "${APP_DIR}/backups"
    stamp="$(date +%Y%m%d-%H%M%S)"
    systemctl stop "${SERVICE_NAME}"
    cp "${APP_DIR}/data/bot.db" "${APP_DIR}/backups/bot-${stamp}.db"
    cp "${APP_DIR}/.env" "${APP_DIR}/backups/env-${stamp}.backup"
    chmod 600 "${APP_DIR}/backups"/*
    systemctl start "${SERVICE_NAME}"
    echo "Backup created: ${APP_DIR}/backups/*-${stamp}*"
    ;;
  help|*) usage ;;
esac
