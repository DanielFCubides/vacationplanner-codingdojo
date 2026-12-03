from fastapi import APIRouter, BackgroundTasks, Depends

from ...application.use_cases.process_import import ProcessImportUseCase
from ...application.use_cases.start_import import StartImportUseCase
from .dependencies import current_user_id, get_process_import, get_start_import
from .schemas import ImportCreatedResponse
from .upload import read_upload

router = APIRouter(prefix="/api/imports", tags=["imports"])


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
