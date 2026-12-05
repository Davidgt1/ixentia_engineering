"""Motores asincronos. TLS solo en PostgreSQL."""

from __future__ import annotations

import os
import ssl

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import StaticPool


def make_async_engine(url: str) -> AsyncEngine:
    connect_args: dict[str, object] = {}
    kwargs: dict[str, object] = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        kwargs["poolclass"] = StaticPool
    elif url.startswith("postgresql") and os.getenv("DB_SSL", "true") == "true":
        context = ssl.create_default_context(cafile=os.environ["SSL_CA_CERTS"])
        context.verify_mode = ssl.CERT_REQUIRED
        context.check_hostname = True
        certfile = os.getenv("SSL_CERTFILE", "")
        keyfile = os.getenv("SSL_KEYFILE", "")
        if certfile and keyfile:
            context.load_cert_chain(certfile, keyfile)
        connect_args["ssl"] = context
    return create_async_engine(url, connect_args=connect_args, **kwargs)
