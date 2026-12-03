from abc import ABC, abstractmethod
from datetime import date


class IUploadCounter(ABC):
    @abstractmethod
    async def try_count(self, user_id: str, day: date, limit: int) -> bool:
        """Count one upload for that day, or return False if the limit is reached."""
