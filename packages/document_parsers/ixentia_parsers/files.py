"""Validacion de tamano, extension y bytes magicos. Rechaza EICAR."""

from __future__ import annotations

import io
import zipfile

EICAR = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
MAX_BYTES = 25 * 1024 * 1024
ALLOWED = {
    "pdf": b"%PDF",
    "png": b"\x89PNG\r\n\x1a\n",
    "xlsx": b"PK\x03\x04",
    "docx": b"PK\x03\x04",
}


class FileRejected(ValueError):
    """El fichero no se acepta."""


def inspect_upload(filename: str, content: bytes) -> str:
    if not content or len(content) > MAX_BYTES:
        raise FileRejected("fichero no aceptado")
    if EICAR in content:
        raise FileRejected("fichero no aceptado")
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    signature = ALLOWED.get(extension)
    if signature is None or not content.startswith(signature):
        raise FileRejected("fichero no aceptado")
    if extension in {"docx", "xlsx"}:
        _validate_office(content, extension)
    return extension


def _validate_office(content: bytes, extension: str) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            names = set(archive.namelist())
    except zipfile.BadZipFile as exc:
        raise FileRejected("fichero no aceptado") from exc
    if "[Content_Types].xml" not in names:
        raise FileRejected("fichero no aceptado")
    marker = "word/" if extension == "docx" else "xl/"
    if not any(name.startswith(marker) for name in names):
        raise FileRejected("fichero no aceptado")
