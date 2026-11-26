#!/usr/bin/env bash
# Nightly backup of the server stack (n8n + Evolution databases, n8n files, WhatsApp sessions) to S3-compatible storage.
# Client data lives in Supabase, which has its own daily backups.
# Cron (as the admin user):  30 2 * * *  /opt/astoundz/astoundz-ads-agents/deploy/backup.sh >> /var/log/astoundz-backup.log 2>&1
set -euo pipefail
cd "$(dirname "$0")"
set -a; . ./.env; set +a
STAMP=$(date +%F)
DIR=/opt/astoundz/backups/$STAMP
mkdir -p "$DIR"

docker compose exec -T postgres pg_dumpall -U "$PG_USER" | gzip > "$DIR/postgres.sql.gz"
for v in n8n_data evolution_instances uptime_data; do
  docker run --rm -v "astoundz_${v}:/v:ro" -v "$DIR:/out" alpine tar czf "/out/${v}.tgz" -C /v .
done

restic snapshots >/dev/null 2>&1 || restic init
restic backup "$DIR" --tag astoundz
restic forget --keep-daily 14 --keep-weekly 8 --keep-monthly 12 --prune
find /opt/astoundz/backups -maxdepth 1 -type d -mtime +3 -exec rm -rf {} +
echo "$(date) backup ok: $DIR"
