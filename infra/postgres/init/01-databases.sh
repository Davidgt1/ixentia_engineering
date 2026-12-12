#!/bin/sh
set -eu

create_db() {
  user="$1"
  password="$2"
  database="$3"
  psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres <<EOF
CREATE USER ${user} WITH PASSWORD '${password}';
CREATE DATABASE ${database} OWNER ${user};
REVOKE ALL ON DATABASE ${database} FROM PUBLIC;
GRANT CONNECT, TEMP ON DATABASE ${database} TO ${user};
EOF
  psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$database" <<EOF
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO ${user};
EOF
}

create_db identity_user "$IDENTITY_DB_PASSWORD" identity_db
create_db project_user "$PROJECT_DB_PASSWORD" project_db
create_db document_user "$DOCUMENT_DB_PASSWORD" document_db
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname document_db <<EOF
CREATE EXTENSION IF NOT EXISTS vector;
EOF
create_db engineering_user "$ENGINEERING_DB_PASSWORD" engineering_db
create_db budget_user "$BUDGET_DB_PASSWORD" budget_db
create_db quality_user "$QUALITY_DB_PASSWORD" quality_db
create_db agent_user "$AGENT_DB_PASSWORD" agent_db
create_db integration_user "$INTEGRATION_DB_PASSWORD" integration_db
create_db audit_user "$AUDIT_DB_PASSWORD" audit_db
create_db notification_user "$NOTIFICATION_DB_PASSWORD" notification_db
