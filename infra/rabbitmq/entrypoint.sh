#!/bin/sh
set -eu
mkdir -p /var/lib/rabbitmq/tls
cp /certs/rabbitmq.crt /var/lib/rabbitmq/tls/server.crt
cp /certs/rabbitmq.key /var/lib/rabbitmq/tls/server.key
cp /certs/ca.crt /var/lib/rabbitmq/tls/ca.crt
chown -R rabbitmq:rabbitmq /var/lib/rabbitmq/tls
chmod 644 /var/lib/rabbitmq/tls/server.crt /var/lib/rabbitmq/tls/ca.crt
chmod 600 /var/lib/rabbitmq/tls/server.key

docker-entrypoint.sh rabbitmq-server &
server_pid=$!

ctl() {
  su-exec rabbitmq rabbitmqctl "$@"
}

i=0
until ctl await_startup; do
  i=$((i + 1))
  if [ "$i" -gt 30 ]; then
    echo "rabbitmq no arranco" >&2
    exit 1
  fi
  sleep 2
done

add_user() {
  name="$1"
  configure="$2"
  write="$3"
  read_perm="$4"
  if ctl list_users | grep -q "^${name}[[:space:]]"; then
    ctl change_password "$name" "$RABBITMQ_DEFAULT_PASSWORD"
  else
    ctl add_user "$name" "$RABBITMQ_DEFAULT_PASSWORD"
  fi
  ctl set_permissions -p / "$name" "$configure" "$write" "$read_perm"
}

add_user identity_user '^(ixentia\.events)$' '^(ixentia\.events)$' '^$'
add_user project_user '^(ixentia\.events)$' '^(ixentia\.events)$' '^$'
add_user document_user '^(ixentia\.events)$' '^(ixentia\.events)$' '^$'
add_user engineering_user '^(ixentia\.events)$' '^(ixentia\.events)$' '^$'
add_user budget_user '^(ixentia\.events)$' '^(ixentia\.events)$' '^$'
add_user quality_user '^(ixentia\.events)$' '^(ixentia\.events)$' '^$'
add_user agent_user '^(ixentia\.events)$' '^(ixentia\.events)$' '^$'
add_user integration_user '^(ixentia\.events)$' '^(ixentia\.events)$' '^$'
add_user notification_user '^(ixentia\.events)$' '^(ixentia\.events)$' '^$'
add_user audit_user '^(audit|ixentia\.events)$' '^$' '^(audit)$'

wait "$server_pid"
