from collections.abc import Callable
from datetime import UTC, datetime

from ...domain.entities.import_job import ImportJob
from ...domain.exceptions import ImportNotFound
from ...domain.repositories.import_job_store import IImportJobStore


class GetImportUseCase:
    def __init__(
        self,
        jobs: IImportJobStore,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ):
        self._jobs = jobs
        self._clock = clock

    async def execute(self, user_id: str, job_id: str) -> ImportJob:
        job = await self._jobs.find_by_id(job_id)
        # Someone else's job answers like a missing one.
        if job is None or job.owner_id != user_id:
            raise ImportNotFound("This import doesn't exist or has expired.")
        if job.is_overdue(self._clock()):
            # For example, the service restarted while reading the file.
            job.fail("Reading the file didn't finish. Upload it again.")
        return job
