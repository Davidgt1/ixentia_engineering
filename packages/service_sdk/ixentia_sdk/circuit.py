"""Circuit breaker sencillo para llamadas entre servicios."""

from __future__ import annotations

import time


class CircuitOpenError(RuntimeError):
    """La dependencia esta abierta. La operacion se deniega."""


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 5, reset_seconds: float = 30.0) -> None:
        self.failure_threshold = failure_threshold
        self.reset_seconds = reset_seconds
        self.failures = 0
        self.opened_at: float | None = None

    def before_call(self) -> None:
        if self.opened_at is None:
            return
        if time.monotonic() - self.opened_at < self.reset_seconds:
            raise CircuitOpenError("circuito abierto")
        self.opened_at = None
        self.failures = 0

    def record_success(self) -> None:
        self.failures = 0
        self.opened_at = None

    def record_failure(self) -> None:
        self.failures += 1
        if self.failures >= self.failure_threshold:
            self.opened_at = time.monotonic()
