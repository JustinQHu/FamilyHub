#!/usr/bin/env bash
set -euo pipefail

cd "$1"
test -f .env.production
if [[ "$BOOTSTRAP" == "true" ]]; then
  test ! -f docker-compose.production.yml
  existing_volume=$(docker volume ls -q --filter name=^familyhub_postgres_data$)
  test -z "$existing_volume"
  echo "First deployment confirmed: no existing Compose file or default database volume."
  exit 0
fi

test -f docker-compose.production.yml
umask 077
mkdir -p backups
chmod 700 backups
temporary=$(mktemp "backups/.familyhub-$BACKUP_NAME-XXXXXX")
trap 'rm -f -- "$temporary"' EXIT
docker compose --env-file .env.production -f docker-compose.production.yml \
  exec -T postgres sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" exec pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$temporary"
test -s "$temporary"
docker compose --env-file .env.production -f docker-compose.production.yml \
  exec -T postgres pg_restore --list < "$temporary" > /dev/null
mv -- "$temporary" "backups/familyhub-$BACKUP_NAME.dump"
trap - EXIT
