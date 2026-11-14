#!/usr/bin/env bash
# Nightly PostgreSQL backup to a Hetzner Storage Box, keeping 14 days (task 15.2).
#
# Needs /etc/ghost-riders/backup.env (root-only, chmod 600) with:
#   STORAGEBOX_USER=u123456
#   STORAGEBOX_HOST=u123456.your-storagebox.de
#   STORAGEBOX_DIR=ghost-riders        # folder on the Storage Box, created beforehand
# and an SSH key for root that the Storage Box accepts (port 23).
#
# Rotation without remote deletes: the file name is the day number modulo 14, so each
# slot is overwritten after 14 days.
set -euo pipefail

: "${STORAGEBOX_USER:?}" "${STORAGEBOX_HOST:?}" "${STORAGEBOX_DIR:?}"
cd /opt/ghost-riders/deploy

slot=$(( 10#$(date +%j) % 14 ))
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
file="$tmp/ghostriders-slot-$(printf '%02d' "$slot").dump"

# Custom format: compressed, restorable with pg_restore. Credentials stay inside the
# container; nothing secret is written to the host.
docker compose --env-file ../.env exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$file"
test -s "$file"

scp -P 23 -q -o BatchMode=yes "$file" \
  "${STORAGEBOX_USER}@${STORAGEBOX_HOST}:${STORAGEBOX_DIR}/"
echo "Backup written to slot $slot ($(du -h "$file" | cut -f1))."
