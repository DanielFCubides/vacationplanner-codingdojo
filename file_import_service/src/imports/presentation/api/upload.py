from collections.abc import AsyncGenerator

from fastapi import HTTPException, Request
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from ...domain.exceptions import FileTooLarge
from ...domain.value_objects.booking_file import MAX_UPLOAD_BYTES, MEGABYTE

_ONE_FILE = "Attach one file in the field `file`."
# Room for the multipart boundaries and headers around the largest file.
_MAX_BODY_BYTES = MAX_UPLOAD_BYTES + 64 * 1024


async def _capped_body(request: Request) -> AsyncGenerator[bytes, None]:
    received = 0
    async for chunk in request.stream():
        received += len(chunk)
        if received <= _MAX_BODY_BYTES:
            yield chunk
    # The rest is read and dropped: answering while the proxy is still sending
    # would reach the browser as "service unavailable".
    if received > _MAX_BODY_BYTES:
        raise FileTooLarge(f"The file is larger than {MAX_UPLOAD_BYTES // MEGABYTE} MB.")


async def read_upload(request: Request) -> bytes:
    """The one file of a multipart upload. Declare it after the sign-in check."""
    if not request.headers.get("content-type", "").startswith("multipart/form-data"):
        raise HTTPException(422, _ONE_FILE)

    parser = MultiPartParser(request.headers, _capped_body(request), max_files=1, max_fields=0)
    parser.spool_max_size = _MAX_BODY_BYTES  # keep the booking file off the disk
    try:
        form = await parser.parse()
    except MultiPartException:
        raise HTTPException(422, _ONE_FILE)

    try:
        file = form.get("file")
        if not isinstance(file, UploadFile):
            raise HTTPException(422, _ONE_FILE)
        return await file.read()
    finally:
        await form.close()
