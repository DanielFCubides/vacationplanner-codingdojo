import logging
from datetime import timedelta

from pydantic import TypeAdapter, ValidationError
from redis.asyncio import Redis
from redis.exceptions import RedisError

from ...domain.entities.import_job import ImportJob
from ...domain.exceptions import ImportUnavailable
from ...domain.repositories.import_job_store import IImportJobStore

logger = logging.getLogger(__name__)

KEPT_FOR = timedelta(hours=1)
_JOB = TypeAdapter(ImportJob)
_UNAVAILABLE = "Importing from a file isn't available right now."


class RedisImportJobStore(IImportJobStore):
    def __init__(self, redis: Redis):
        self._redis = redis

    async def save(self, job: ImportJob) -> None:
        # The hour counts from the upload, so saving the result doesn't extend it.
        expires_at = int((job.created_at + KEPT_FOR).timestamp())
        try:
            await self._redis.set(f"import:{job.id}", _JOB.dump_json(job), exat=expires_at)
        except RedisError as error:
            logger.warning("Saving an import job failed: %s", type(error).__name__)
            raise ImportUnavailable(_UNAVAILABLE) from error

    async def find_by_id(self, job_id: str) -> ImportJob | None:
        try:
            stored = await self._redis.get(f"import:{job_id}")
        except RedisError as error:
            logger.warning("Reading an import job failed: %s", type(error).__name__)
            raise ImportUnavailable(_UNAVAILABLE) from error
        try:
            return None if stored is None else _JOB.validate_json(stored)
        except ValidationError:
            # Not chained or logged: the validation error quotes what was read from the file.
            logger.warning("A stored import job couldn't be read")
            raise ImportUnavailable(_UNAVAILABLE) from None
