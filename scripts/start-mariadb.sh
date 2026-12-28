#!/usr/bin/env bash
# usage: start_mariadb.sh <image-tag> [extra mariadbd args...]
# Starts a throwaway MariaDB container named "db" on 127.0.0.1:3306 and waits
# until InnoDB is ready.
set -euo pipefail
tag="$1"; shift
docker run -d --name db -p 127.0.0.1:3306:3306 \
  -e MARIADB_ROOT_PASSWORD=ci-root-pw \
  "mariadb:${tag}" "$@"
for _ in $(seq 1 60); do
  if docker exec db healthcheck.sh --connect --innodb_initialized >/dev/null 2>&1; then
    docker exec db mariadb -uroot -pci-root-pw -e 'SELECT VERSION()'
    exit 0
  fi
  sleep 2
done
docker logs db
exit 1
