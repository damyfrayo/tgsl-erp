#!/usr/bin/env bash
# Daily ERPNext backup: database + files, kept 14 days locally, optional copy off-site.
# Schedule with: sudo crontab -e   then add:
#   30 1 * * * /opt/erp/group-erp/deploy/backup.sh >> /var/log/erp-backup.log 2>&1
set -euo pipefail

SITE="${SITE:-erp.example.com}"            # your site name
PROJECT="${PROJECT:-erp}"                  # docker compose project name
COMPOSE_FILE="${COMPOSE_FILE:-/opt/erp/frappe_docker/compose.custom.yaml}"
DEST="${DEST:-/srv/erp-backups}"           # local backup folder (ideally a NAS mount)
KEEP_DAYS="${KEEP_DAYS:-14}"
RCLONE_REMOTE="${RCLONE_REMOTE:-}"         # e.g. "offsite:erp-backups" once rclone is configured

echo "== $(date -Is) backup start for ${SITE}"
mkdir -p "${DEST}"

# 1. Make the backup inside the backend container
docker compose -p "${PROJECT}" -f "${COMPOSE_FILE}" exec -T backend \
  bench --site "${SITE}" backup --with-files --compress

# 2. Copy it out of the container volume
STAMP="$(date +%Y%m%d-%H%M)"
mkdir -p "${DEST}/${STAMP}"
CONTAINER="$(docker compose -p "${PROJECT}" -f "${COMPOSE_FILE}" ps -q backend)"
docker cp "${CONTAINER}:/home/frappe/frappe-bench/sites/${SITE}/private/backups/." "${DEST}/${STAMP}/"

# 3. Clear backups inside the container (they are now in DEST)
docker compose -p "${PROJECT}" -f "${COMPOSE_FILE}" exec -T backend \
  bash -c "find /home/frappe/frappe-bench/sites/${SITE}/private/backups -type f -mtime +1 -delete"

# 4. Remove local copies older than KEEP_DAYS
find "${DEST}" -mindepth 1 -maxdepth 1 -type d -mtime "+${KEEP_DAYS}" -exec rm -rf {} +

# 5. Off-site copy (strongly recommended)
if [ -n "${RCLONE_REMOTE}" ]; then
  rclone copy "${DEST}/${STAMP}" "${RCLONE_REMOTE}/${STAMP}"
  echo "copied off-site to ${RCLONE_REMOTE}/${STAMP}"
else
  echo "WARNING: no off-site copy configured (set RCLONE_REMOTE)"
fi

echo "== $(date -Is) backup done: ${DEST}/${STAMP}"
