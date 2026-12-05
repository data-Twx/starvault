#!/bin/bash
set -euo pipefail
mkdir -p /data
chown -R www-data:www-data /data
export TZ="${TZ:-Europe/Paris}"
printf 'export DATA_DIR=%q\nexport GITHUB_TOKEN=%q\nexport MIN_STARS=%q\nexport PYTHONPATH=%q\nexport TZ=%q\n' /data "${GITHUB_TOKEN:-}" "${MIN_STARS:-20000}" /srv/starvault "$TZ" > /etc/starvault.env
cp /etc/starvault.env /srv/starvault/app/.env.runtime
schedule="${UPDATE_CRON:-0 3 * * *}"
case "$schedule" in *$'\n'*|'') echo "UPDATE_CRON invalide" >&2; exit 1;; esac
sed "s|__SCHEDULE__|$schedule|" /etc/cron.d/starvault > /tmp/starvault.cron
install -m 0644 /tmp/starvault.cron /etc/cron.d/starvault
chown www-data:www-data /srv/starvault/app/.env.runtime
cd /srv/starvault
su -s /bin/bash www-data -c 'python -c "from app.db import init; init()"'
repo_count="$(sqlite3 /data/starvault.db 'SELECT COUNT(*) FROM repos;')"
if [ "${UPDATE_ON_START:-1}" = "1" ] && [ "$repo_count" = "0" ]; then
  su -s /bin/bash www-data -c 'cd /srv/starvault && python -m app.updater' >> /data/update.log 2>&1 &
fi
exec "$@"
