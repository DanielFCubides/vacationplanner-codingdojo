import asyncio
import logging
import time
from datetime import timedelta

from ...domain.entities.import_job import PROCESSING_TIMEOUT, ImportJob
from ...domain.exceptions import ExtractionFailed
from ...domain.repositories.import_job_store import IImportJobStore
from ...domain.services.flight_extractor import IFlightExtractor
from ...domain.value_objects.booking_file import BookingFile

logger = logging.getLogger(__name__)


class ProcessImportUseCase:
    """Read the file and record the outcome. The file is kept nowhere."""

    def __init__(
        self,
        jobs: IImportJobStore,
        extractor: IFlightExtractor,
        timeout: timedelta = PROCESSING_TIMEOUT,
    ):
        self._jobs = jobs
        self._extractor = extractor
        self._timeout = timeout

    async def execute(self, job: ImportJob, file: BookingFile) -> None:
        started = time.monotonic()
        try:
            async with asyncio.timeout(self._timeout.total_seconds()):
                flights = await self._extractor.extract(file)
        except ExtractionFailed as error:
            job.fail(str(error))
        except TimeoutError:
            job.fail("Reading the file took too long. Try again.")
        except Exception as error:
            # Log the class only: a message or traceback could quote the file.
            logger.error("Import %s raised %s", job.id, type(error).__name__)
            job.fail("The file couldn't be read. Try again.")
        else:
            job.complete(flights)

        logger.info("Import %s %s in %.1fs", job.id, job.status, time.monotonic() - started)
        await self._jobs.save(job)
