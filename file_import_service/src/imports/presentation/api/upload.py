from fastapi import HTTPException, Request
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from ...domain.value_objects.booking_file import MAX_UPLOAD_BYTES

_ONE_FILE = "Attach one file in the field `file`."


async def read_upload(request: Request) -> bytes:
    """The one file of a multipart upload. Declare it after the sign-in check."""
    if not request.headers.get("content-type", "").startswith("multipart/form-data"):
        raise HTTPException(422, _ONE_FILE)

    parser = MultiPartParser(request.headers, request.stream(), max_files=1, max_fields=0)
    parser.spool_max_size = 2 * MAX_UPLOAD_BYTES  # keep the booking file off the disk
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
