from __future__ import annotations

from datetime import UTC, datetime, timedelta


class Clock:
    """Relógio real (stream) ou simulado (backfill histórico)."""

    def __init__(self, start: datetime | None = None) -> None:
        self._simulated = start is not None
        self._now = start or datetime.now(UTC)

    @property
    def simulated(self) -> bool:
        return self._simulated

    def now(self) -> datetime:
        return self._now if self._simulated else datetime.now(UTC)

    def advance(self, seconds: float) -> None:
        if self._simulated:
            self._now += timedelta(seconds=seconds)
