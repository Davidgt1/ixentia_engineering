#!/bin/sh
set -eu
mkdir -p /tmp/minio-home/.minio/certs/CAs
cp /certs/minio.crt /tmp/minio-home/.minio/certs/public.crt
cp /certs/minio.key /tmp/minio-home/.minio/certs/private.key
cp /certs/ca.crt /tmp/minio-home/.minio/certs/CAs/ca.crt
chmod 600 /tmp/minio-home/.minio/certs/private.key
export HOME=/tmp/minio-home
exec docker-entrypoint.sh minio server /data --console-address ":9001"
