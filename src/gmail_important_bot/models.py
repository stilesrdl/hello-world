from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True)
class EmailMessage:
    """Minimal normalized representation of a Gmail message."""

    id: str
    thread_id: str
    sender: str
    subject: str
    snippet: str
    labels: tuple[str, ...] = field(default_factory=tuple)
    received_at: datetime | None = None
    has_attachment: bool = False

    @property
    def display_date(self) -> str:
        if self.received_at is None:
            return "unknown date"
        received_at = self.received_at.astimezone(timezone.utc)
        return received_at.strftime("%Y-%m-%d %H:%M UTC")


@dataclass(frozen=True)
class ImportantMessage:
    """A message that met the configured review threshold."""

    message: EmailMessage
    score: int
    reasons: tuple[str, ...]
