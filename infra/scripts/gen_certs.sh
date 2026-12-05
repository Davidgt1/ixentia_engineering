#!/bin/sh
set -eu
OUT="${1:-/certs}"
JWT_DIR="${JWT_DIR:-/jwt}"
if [ ! -f "$OUT/ca.crt" ]; then
mkdir -p "$OUT"
openssl genrsa -out "$OUT/ca.key" 4096
openssl req -x509 -new -nodes -key "$OUT/ca.key" -sha256 -days 3650 \
  -subj "/CN=Ixentia Internal CA" -out "$OUT/ca.crt"

sign() {
  name="$1"
  openssl genrsa -out "$OUT/$name.key" 2048
  cat > "$OUT/$name.cnf" <<EOF
[req]
distinguished_name=req_dn
req_extensions=v3_req
prompt=no
[req_dn]
CN=$name
[v3_req]
subjectAltName=DNS:$name,DNS:localhost,IP:127.0.0.1
extendedKeyUsage=serverAuth,clientAuth
keyUsage=digitalSignature,keyEncipherment
basicConstraints=CA:FALSE
EOF
  openssl req -new -key "$OUT/$name.key" -out "$OUT/$name.csr" -config "$OUT/$name.cnf"
  openssl x509 -req -in "$OUT/$name.csr" -CA "$OUT/ca.crt" -CAkey "$OUT/ca.key" \
    -CAcreateserial -out "$OUT/$name.crt" -days 825 -sha256 \
    -extfile "$OUT/$name.cnf" -extensions v3_req
  rm -f "$OUT/$name.csr" "$OUT/$name.cnf"
}

for name in \
  nginx \
  identity-service \
  project-service \
  document-service \
  engineering-service \
  budget-service \
  quality-service \
  agent-service \
  integration-service \
  audit-service \
  notification-service \
  mock-vendor-service \
  postgres \
  redis \
  rabbitmq \
  minio
do
  sign "$name"
done

chmod 600 "$OUT/ca.key"
chmod 644 "$OUT"/*.crt
chmod 644 "$OUT"/*.key
chmod 600 "$OUT/ca.key"
echo "certificados internos generados"
else
  echo "CA interna ya presente"
fi

if [ -d "$JWT_DIR" ] && [ ! -f "$JWT_DIR/jwt.key" ]; then
  openssl genrsa -out "$JWT_DIR/jwt.key" 2048
  openssl rsa -in "$JWT_DIR/jwt.key" -pubout -out "$OUT/jwt.pub"
  chmod 644 "$JWT_DIR/jwt.key" "$OUT/jwt.pub"
  echo "claves JWT generadas"
fi
