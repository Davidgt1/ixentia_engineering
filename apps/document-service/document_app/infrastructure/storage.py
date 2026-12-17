"""Objetos en MinIO o, en tests, en la tabla stored_blobs."""

from __future__ import annotations

import io
import os

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from document_app.infrastructure.models import StoredBlob


def _minio():
    import urllib3
    from minio import Minio

    http = urllib3.PoolManager(ca_certs=os.environ["SSL_CA_CERTS"])
    return Minio(
        os.environ["MINIO_ENDPOINT"],
        access_key=os.environ["MINIO_ROOT_USER"],
        secret_key=os.environ["MINIO_ROOT_PASSWORD"],
        secure=os.getenv("MINIO_SECURE", "true") == "true",
        http_client=http,
    )


async def put_object(session: AsyncSession, key: str, content: bytes) -> None:
    endpoint = os.getenv("MINIO_ENDPOINT", "").strip()
    if not endpoint:
        session.add(StoredBlob(storage_key=key, content=content))
        return
    client = _minio()
    bucket = os.getenv("MINIO_BUCKET", "documents")
    if not client.bucket_exists(bucket):
        client.make_bucket(bucket)
    client.put_object(bucket, key, io.BytesIO(content), len(content))


async def delete_object(session: AsyncSession, key: str) -> None:
    endpoint = os.getenv("MINIO_ENDPOINT", "").strip()
    if not endpoint:
        blob = await session.scalar(select(StoredBlob).where(StoredBlob.storage_key == key))
        if blob is not None:
            await session.delete(blob)
        return
    _minio().remove_object(os.getenv("MINIO_BUCKET", "documents"), key)


async def get_object(session: AsyncSession, key: str) -> bytes:
    endpoint = os.getenv("MINIO_ENDPOINT", "").strip()
    if not endpoint:
        blob = await session.scalar(select(StoredBlob).where(StoredBlob.storage_key == key))
        if blob is None:
            raise FileNotFoundError(key)
        return bytes(blob.content)
    client = _minio()
    bucket = os.getenv("MINIO_BUCKET", "documents")
    response = client.get_object(bucket, key)
    try:
        return response.read()
    finally:
        response.close()
        response.release_conn()
