from functools import lru_cache

import httpx
from anthropic import AsyncAnthropic
from fastapi import Depends
from redis.asyncio import Redis

from ...application.use_cases.get_import import GetImportUseCase
from ...application.use_cases.process_import import ProcessImportUseCase
from ...application.use_cases.start_import import StartImportUseCase
from ...domain.repositories.import_job_store import IImportJobStore
from ...domain.repositories.upload_counter import IUploadCounter
from ...domain.services.flight_extractor import IFlightExtractor
from ...infrastructure.claude.extractor import ClaudeFlightExtractor
from ...infrastructure.ollama.extractor import OllamaFlightExtractor
from ...infrastructure.pdf_pages import PypdfPageCounter
from ...infrastructure.redis.job_store import RedisImportJobStore
from ...infrastructure.redis.upload_counter import RedisUploadCounter
from ..settings import Settings, get_settings
from .auth import current_user_id

__all__ = ["current_user_id", "get_get_import", "get_process_import", "get_start_import"]


@lru_cache
def _redis(settings: Settings) -> Redis:
    # The timeouts stay below the proxy's 5 seconds.
    return Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        db=settings.redis_db,
        password=settings.redis_password,
        socket_timeout=3,
        socket_connect_timeout=3,
    )


@lru_cache
def _claude(api_key: str | None) -> AsyncAnthropic | None:
    # Without a key, don't let the SDK look for credentials elsewhere.
    return AsyncAnthropic(api_key=api_key, timeout=90.0, max_retries=1) if api_key else None


@lru_cache
def _ollama(url: str) -> httpx.AsyncClient:
    # Inside the 2 minutes a job may take. The environment's proxies are ignored:
    # the file's text must go to this address and nowhere else.
    return httpx.AsyncClient(base_url=url, timeout=90.0, trust_env=False)


def get_job_store(settings: Settings = Depends(get_settings)) -> IImportJobStore:
    return RedisImportJobStore(_redis(settings))


def get_upload_counter(settings: Settings = Depends(get_settings)) -> IUploadCounter:
    return RedisUploadCounter(_redis(settings))


def get_flight_extractor(settings: Settings = Depends(get_settings)) -> IFlightExtractor:
    if settings.provider == "ollama":
        return OllamaFlightExtractor(_ollama(settings.ollama_url), settings.ollama_model)
    return ClaudeFlightExtractor(_claude(settings.anthropic_api_key), settings.model)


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
