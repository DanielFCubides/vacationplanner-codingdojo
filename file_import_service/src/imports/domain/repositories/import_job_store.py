from abc import ABC, abstractmethod

from ..entities.import_job import ImportJob


class IImportJobStore(ABC):
    """Short-lived storage: a job is forgotten an hour after it is created."""

    @abstractmethod
    async def save(self, job: ImportJob) -> None: ...

    @abstractmethod
    async def find_by_id(self, job_id: str) -> ImportJob | None: ...
