#!/bin/sh
set -eu
# Se ejecuta solo al crear el volumen de PostgreSQL.
psql --username "$POSTGRES_USER" --dbname postgres -v ON_ERROR_STOP=1 -v app_password="$APP_DB_PASSWORD" <<'SQL'
CREATE ROLE securerequest LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'app_password';
CREATE DATABASE securerequest OWNER securerequest;
REVOKE CONNECT ON DATABASE securerequest FROM PUBLIC;
SQL
