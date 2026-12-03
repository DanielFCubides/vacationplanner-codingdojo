from collections.abc import Callable
from datetime import UTC, datetime

from ...domain.entities.import_job import ImportJob
from ...domain.exceptions import DailyLimitReached, ImportUnavailable
from ...domain.repositories.import_job_store import IImportJobStore
from ...domain.repositories.upload_counter import IUploadCounter
from ...domain.services.flight_extractor import IFlightExtractor
from ...domain.services.pdf_page_counter import IPdfPageCounter
from ...domain.value_objects.booking_file import BookingFile


class StartImportUseCase:
    """Accept an upload. Only an accepted one counts against the daily limit."""

    def __init__(
        self,
        jobs: IImportJobStore,
        counter: IUploadCounter,
        extractor: IFlightExtractor,
        pdf_pages: IPdfPageCounter,
        daily_limit: int,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ):
        self._jobs = jobs
        self._counter = counter
        self._extractor = extractor
        self._pdf_pages = pdf_pages
        self._daily_limit = daily_limit
        self._clock = clock

    async def execute(self, user_id: str, content: bytes) -> tuple[ImportJob, BookingFile]:
        if not self._extractor.is_configured():
            raise ImportUnavailable("Importing from a file isn't available right now.")
        file = BookingFile.accept(content, self._pdf_pages)

        now = self._clock()  # UTC, so the limit resets at midnight UTC
        if not await self._counter.try_count(user_id, now.date(), self._daily_limit):
            raise DailyLimitReached(
                f"You've reached the limit of {self._daily_limit} imports a day. "
                "Try again after midnight UTC."
            )

        job = ImportJob.start(user_id, now)
        await self._jobs.save(job)
        return job, file
