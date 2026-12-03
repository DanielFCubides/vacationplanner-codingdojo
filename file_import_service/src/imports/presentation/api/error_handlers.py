from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ...domain import exceptions as errors

_STATUS: dict[type[Exception], int] = {
    errors.ImportNotFound: 404,
    errors.FileTooLarge: 413,
    errors.UnsupportedFileType: 415,
    errors.UnreadableFile: 422,
    errors.TooManyPages: 422,
    errors.DailyLimitReached: 429,
    errors.ImportUnavailable: 503,
}


async def _answer(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=_STATUS[type(error)])


def register_error_handlers(app: FastAPI) -> None:
    for error in _STATUS:
        app.add_exception_handler(error, _answer)
