import logging
from datetime import date, timedelta

from redis.asyncio import Redis
from redis.exceptions import RedisError

from ...domain.exceptions import ImportUnavailable
from ...domain.repositories.upload_counter import IUploadCounter

logger = logging.getLogger(__name__)


class RedisUploadCounter(IUploadCounter):
    def __init__(self, redis: Redis):
        self._redis = redis

    async def try_count(self, user_id: str, day: date, limit: int) -> bool:
        key = f"import-uploads:{day.isoformat()}:{user_id}"
        try:
            # INCR is atomic, so concurrent uploads can't both take the last place.
            async with self._redis.pipeline(transaction=True) as pipeline:
                pipeline.incr(key)
                pipeline.expire(key, timedelta(days=2))
                count, _ = await pipeline.execute()
            if count <= limit:
                return True
            await self._redis.decr(key)
            return False
        except RedisError as error:
            logger.warning("Counting an upload failed: %s", type(error).__name__)
            raise ImportUnavailable("Importing from a file isn't available right now.") from error
