from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from ...application.use_cases.get_import import GetImportUseCase
from ...application.use_cases.process_import import ProcessImportUseCase
from ...application.use_cases.start_import import StartImportUseCase
from ..settings import Settings, get_settings
from .dependencies import (
    current_user_id,
    get_get_import,
    get_process_import,
    get_start_import,
)
from .schemas import ImportCreatedResponse, ImportResponse
from .upload import read_upload


def require_file_import(settings: Settings = Depends(get_settings)) -> None:
    """404 while the feature is off, before the caller or the body is looked at."""
    if not settings.enabled:
        raise HTTPException(status_code=404)


router = APIRouter(
    prefix="/api/imports", tags=["imports"], dependencies=[Depends(require_file_import)]
)


@router.post("", status_code=202, response_model=ImportCreatedResponse)
async def create_import(
    background: BackgroundTasks,
    # Order matters: nothing is read from the body before the user is known.
    user_id: str = Depends(current_user_id),
    content: bytes = Depends(read_upload),
    start: StartImportUseCase = Depends(get_start_import),
    process: ProcessImportUseCase = Depends(get_process_import),
):
    job, file = await start.execute(user_id, content)
    # Reading takes longer than the proxy waits, so it runs after the response.
    background.add_task(process.execute, job, file)
    return ImportCreatedResponse(id=job.id)


@router.get("/{job_id}", response_model=ImportResponse)
async def read_import(
    job_id: str,
    user_id: str = Depends(current_user_id),
    get: GetImportUseCase = Depends(get_get_import),
):
    return ImportResponse.model_validate(await get.execute(user_id, job_id))
