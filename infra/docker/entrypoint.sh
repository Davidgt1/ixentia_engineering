#!/bin/sh
set -eu
if [ -z "${SSL_CERTFILE:-}" ] || [ -z "${SSL_KEYFILE:-}" ] || [ -z "${SSL_CA_CERTS:-}" ]; then
  echo "certificados TLS incompletos" >&2
  exit 1
fi
if [ "${FORWARDED_ALLOW_IPS}" = "*" ]; then
  echo "forwarded-allow-ips no puede ser abierto" >&2
  exit 1
fi
exec uvicorn "${APP_MODULE}" \
  --host 0.0.0.0 \
  --port 8000 \
  --proxy-headers \
  --forwarded-allow-ips "${FORWARDED_ALLOW_IPS}" \
  --ssl-keyfile "${SSL_KEYFILE}" \
  --ssl-certfile "${SSL_CERTFILE}" \
  --ssl-ca-certs "${SSL_CA_CERTS}" \
  --ssl-cert-reqs 2
