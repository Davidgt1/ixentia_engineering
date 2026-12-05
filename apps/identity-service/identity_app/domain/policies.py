"""Reglas de contraseña y bloqueo. No dependen de la base de datos."""

from __future__ import annotations

from datetime import datetime, timedelta


def lock_seconds(failed_attempts: int) -> int:
    if failed_attempts >= 15:
        return 900
    if failed_attempts >= 10:
        return 300
    if failed_attempts >= 5:
        return 60
    return 0


def locked_until(failed_attempts: int, now: datetime) -> datetime | None:
    seconds = lock_seconds(failed_attempts)
    if seconds == 0:
        return None
    return now + timedelta(seconds=seconds)


def password_accepted(password: str) -> bool:
    if len(password) < 12 or len(password) > 128:
        return False
    has_letter = any(character.isalpha() for character in password)
    has_digit = any(character.isdigit() for character in password)
    return has_letter and has_digit
