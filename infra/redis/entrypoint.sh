#!/bin/sh
set -eu
cp /certs/redis.crt /tmp/redis.crt
cp /certs/redis.key /tmp/redis.key
cp /certs/ca.crt /tmp/ca.crt
chown redis:redis /tmp/redis.crt /tmp/redis.key /tmp/ca.crt
chmod 644 /tmp/redis.crt /tmp/ca.crt
chmod 600 /tmp/redis.key
cat > /tmp/users.acl <<EOF
user default off
user identity on >${IDENTITY_REDIS_PASSWORD} ~identity:* resetchannels -@all +@read +@write +ping +info +auth
user agent on >${AGENT_REDIS_PASSWORD} ~agent:* resetchannels -@all +@read +@write +ping +info +auth
EOF
chown redis:redis /tmp/users.acl
chmod 600 /tmp/users.acl
exec docker-entrypoint.sh redis-server \
  --port 0 \
  --tls-port 6379 \
  --tls-cert-file /tmp/redis.crt \
  --tls-key-file /tmp/redis.key \
  --tls-ca-cert-file /tmp/ca.crt \
  --tls-auth-clients yes \
  --aclfile /tmp/users.acl \
  --appendonly yes \
  --dir /data
