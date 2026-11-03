#!/bin/bash
# Creates least-privilege roles and the audit log. Runs after 01-schema.sql.
#   app_reader : SELECT only, read-only transactions, query timeout  -> public read page
#   app_writer : SELECT/INSERT/UPDATE on data tables                  -> write page + ingest script
set -euo pipefail

: "${APP_READER_PASSWORD:?APP_READER_PASSWORD must be set}"
: "${APP_WRITER_PASSWORD:?APP_WRITER_PASSWORD must be set}"
SCHEMA="${DB_SCHEMA:-public}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
     -v reader_pw="$APP_READER_PASSWORD" -v writer_pw="$APP_WRITER_PASSWORD" \
     -v db="$POSTGRES_DB" -v schema="$SCHEMA" -v owner="$POSTGRES_USER" <<'EOSQL'
CREATE ROLE app_reader LOGIN PASSWORD :'reader_pw';
CREATE ROLE app_writer LOGIN PASSWORD :'writer_pw';

REVOKE ALL ON DATABASE :"db" FROM PUBLIC;
REVOKE CREATE ON SCHEMA :"schema" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"db" TO app_reader, app_writer;
GRANT USAGE ON SCHEMA :"schema" TO app_reader, app_writer;

-- existing objects
GRANT SELECT ON ALL TABLES IN SCHEMA :"schema" TO app_reader;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA :"schema" TO app_writer;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA :"schema" TO app_writer;

-- objects created later by the owner (e.g. schema migrations)
ALTER DEFAULT PRIVILEGES FOR ROLE :"owner" IN SCHEMA :"schema" GRANT SELECT ON TABLES TO app_reader;
ALTER DEFAULT PRIVILEGES FOR ROLE :"owner" IN SCHEMA :"schema" GRANT SELECT, INSERT, UPDATE ON TABLES TO app_writer;
ALTER DEFAULT PRIVILEGES FOR ROLE :"owner" IN SCHEMA :"schema" GRANT USAGE, SELECT ON SEQUENCES TO app_writer;

-- protect the database from heavy anonymous queries
ALTER ROLE app_reader SET default_transaction_read_only = on;
ALTER ROLE app_reader SET statement_timeout = '30s';
ALTER ROLE app_writer SET statement_timeout = '5min';

-- audit trail of every write made through the app / ingest script
-- (separate schema, invisible to the public reader)
CREATE SCHEMA audit;
CREATE TABLE audit.write_log (
    id          BIGSERIAL PRIMARY KEY,
    at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    actor       TEXT NOT NULL,
    method      TEXT NOT NULL,          -- form | upload | script
    table_name  TEXT NOT NULL,
    n_rows      INTEGER NOT NULL,
    details     JSONB
);
GRANT USAGE ON SCHEMA audit TO app_writer;
GRANT SELECT, INSERT ON audit.write_log TO app_writer;
GRANT USAGE ON SEQUENCE audit.write_log_id_seq TO app_writer;
EOSQL
