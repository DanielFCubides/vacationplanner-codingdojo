from typing import NoReturn

from fastapi import Depends

from ...application.use_cases.get_import import GetImportUseCase
from ...application.use_cases.process_import import ProcessImportUseCase
from ...application.use_cases.start_import import StartImportUseCase
from ...domain.exceptions import ImportUnavailable
from ...domain.repositories.import_job_store import IImportJobStore
from ...domain.repositories.upload_counter import IUploadCounter
from ...domain.services.flight_extractor import IFlightExtractor
from ...infrastructure.pdf_pages import PypdfPageCounter
from ..settings import Settings, get_settings
from .auth import current_user_id

__all__ = ["current_user_id", "get_get_import", "get_process_import", "get_start_import"]


def _not_wired() -> NoReturn:
    # Redis and the model arrive in a later change.
    raise ImportUnavailable("Importing from a file isn't available right now.")


def get_job_store() -> IImportJobStore:
    _not_wired()


def get_upload_counter() -> IUploadCounter:
    _not_wired()


def get_flight_extractor() -> IFlightExtractor:
    _not_wired()


def get_start_import(
    jobs: IImportJobStore = Depends(get_job_store),
    counter: IUploadCounter = Depends(get_upload_counter),
    extractor: IFlightExtractor = Depends(get_flight_extractor),
    settings: Settings = Depends(get_settings),
) -> StartImportUseCase:
    return StartImportUseCase(jobs, counter, extractor, PypdfPageCounter(), settings.daily_limit)


def get_process_import(
    jobs: IImportJobStore = Depends(get_job_store),
    extractor: IFlightExtractor = Depends(get_flight_extractor),
) -> ProcessImportUseCase:
    return ProcessImportUseCase(jobs, extractor)


def get_get_import(jobs: IImportJobStore = Depends(get_job_store)) -> GetImportUseCase:
    return GetImportUseCase(jobs)
