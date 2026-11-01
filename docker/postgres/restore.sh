#!/usr/bin/env bash
set -Eeuo pipefail

pg_restore \
  --username="$POSTGRES_USER" \
  --dbname="$POSTGRES_DB" \
  --no-owner \
  --no-acl \
  --exit-on-error \
  /backups/tfm_rag_concesionario.dump
