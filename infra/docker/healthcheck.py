import os
import ssl
import urllib.request

context = ssl.create_default_context(cafile=os.environ["SSL_CA_CERTS"])
context.load_cert_chain(os.environ["SSL_CERTFILE"], os.environ["SSL_KEYFILE"])
with urllib.request.urlopen(
    "https://127.0.0.1:8000/health/live",
    context=context,
    timeout=3,
) as response:
    if response.status != 200:
        raise SystemExit(1)
