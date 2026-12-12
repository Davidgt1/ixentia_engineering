"""Cliente HTTP con timeout, reintentos, circuit breaker y control de destino."""

from __future__ import annotations

import asyncio
import ipaddress
import socket
import ssl
from urllib.parse import urlparse

import httpx

from ixentia_sdk.circuit import CircuitBreaker

BLOCKED_NETWORKS = [
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]
METADATA_HOSTS = {"169.254.169.254", "metadata.google.internal"}


class SsrfError(ValueError):
    """Destino no permitido."""


def assert_destination_allowed(url: str, allowed_hosts: set[str]) -> None:
    parsed = urlparse(url)
    host = parsed.hostname
    if parsed.scheme not in {"http", "https"} or not host:
        raise SsrfError("destino no permitido")
    if host.lower() in METADATA_HOSTS:
        raise SsrfError("destino no permitido")
    if host in allowed_hosts:
        return
    if parsed.scheme != "https":
        raise SsrfError("destino no permitido")
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror as exc:
        raise SsrfError("destino no permitido") from exc
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if any(ip in network for network in BLOCKED_NETWORKS):
            raise SsrfError("destino no permitido")


def _tls(verify: str | bool, cert: tuple[str, str] | None) -> ssl.SSLContext | bool:
    # Con httpx 0.29 `cert=` no presenta el certificado de cliente; para mTLS tiene que ir en el contexto.
    if verify is False:
        if cert is not None:
            raise ValueError("mTLS sin verificar el servidor no esta permitido")
        return False
    context = ssl.create_default_context(cafile=verify if isinstance(verify, str) else None)
    if cert is not None:
        context.load_cert_chain(cert[0], cert[1])
    return context


class ServiceClient:
    def __init__(
        self,
        base_url: str,
        *,
        allowed_hosts: set[str],
        timeout: float = 5.0,
        verify: str | bool = True,
        cert: tuple[str, str] | None = None,
        breaker: CircuitBreaker | None = None,
        max_retries: int = 2,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.allowed_hosts = allowed_hosts
        self.timeout = timeout
        self.verify = verify
        self.cert = cert
        self.breaker = breaker or CircuitBreaker()
        self.max_retries = max_retries

    async def request(self, method: str, path: str, **kwargs: object) -> httpx.Response:
        url = f"{self.base_url}/{path.lstrip('/')}"
        assert_destination_allowed(url, self.allowed_hosts)
        self.breaker.before_call()
        idempotent = method.upper() in {"GET", "HEAD", "PUT"}
        attempts = self.max_retries + 1 if idempotent else 1
        last_error: Exception | None = None
        async with httpx.AsyncClient(
            timeout=self.timeout,
            verify=_tls(self.verify, self.cert),
            follow_redirects=False,
        ) as client:
            for attempt in range(attempts):
                try:
                    response = await client.request(method, url, **kwargs)  # type: ignore[arg-type]
                except httpx.HTTPError as exc:
                    last_error = exc
                    self.breaker.record_failure()
                    if attempt + 1 >= attempts:
                        break
                    await asyncio.sleep(0.05 * (2**attempt))
                    continue
                if response.status_code >= 500:
                    self.breaker.record_failure()
                    last_error = httpx.HTTPStatusError(
                        "dependencia no disponible",
                        request=response.request,
                        response=response,
                    )
                    if attempt + 1 >= attempts:
                        break
                    await asyncio.sleep(0.05 * (2**attempt))
                    continue
                self.breaker.record_success()
                return response
        self.breaker.record_failure()
        raise last_error or SsrfError("destino no permitido")
