from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import uuid4

from .extracted_flight import ExtractedFlight

# Reading a file is given up well before its job counts as abandoned.
PROCESSING_TIMEOUT = timedelta(minutes=2)
PENDING_DEADLINE = timedelta(minutes=3)


class ImportStatus(StrEnum):
    PENDING = "pending"
    READY = "ready"
    FAILED = "failed"


@dataclass
class ImportJob:
    id: str
    owner_id: str
    created_at: datetime
    status: ImportStatus = ImportStatus.PENDING
    flights: tuple[ExtractedFlight, ...] = ()
    error: str | None = None

    @classmethod
    def start(cls, owner_id: str, now: datetime) -> "ImportJob":
        return cls(id=uuid4().hex, owner_id=owner_id, created_at=now)

    def complete(self, flights: tuple[ExtractedFlight, ...]) -> None:
        """No flights means the file isn't a flight confirmation."""
        self.status = ImportStatus.READY
        self.flights = flights

    def fail(self, message: str) -> None:
        self.status = ImportStatus.FAILED
        self.error = message

    def is_overdue(self, now: datetime) -> bool:
        return self.status is ImportStatus.PENDING and now - self.created_at > PENDING_DEADLINE
