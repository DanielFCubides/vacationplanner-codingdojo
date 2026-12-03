from dataclasses import dataclass, field

from ..exceptions import FileTooLarge, TooManyPages, UnreadableFile, UnsupportedFileType
from ..services.pdf_page_counter import IPdfPageCounter

PDF = "application/pdf"
PNG = "image/png"
JPEG = "image/jpeg"

_SIGNATURES = {b"%PDF-": PDF, b"\x89PNG\r\n\x1a\n": PNG, b"\xff\xd8\xff": JPEG}

MEGABYTE = 1024 * 1024
# The model's API caps a base64 image at 10 MB, hence the lower image limit.
MAX_BYTES = {PDF: 10 * MEGABYTE, PNG: 7 * MEGABYTE, JPEG: 7 * MEGABYTE}
MAX_UPLOAD_BYTES = max(MAX_BYTES.values())
MAX_PDF_PAGES = 10


@dataclass(frozen=True)
class BookingFile:
    media_type: str
    content: bytes = field(repr=False)  # personal data: keep it out of logs

    @classmethod
    def accept(cls, content: bytes, pdf_pages: IPdfPageCounter) -> "BookingFile":
        """Judge the file by its content, never by its name or declared type."""
        media_type = next(
            (kind for start, kind in _SIGNATURES.items() if content.startswith(start)), None
        )
        if media_type is None:
            raise UnsupportedFileType("Upload a PDF, PNG or JPEG file.")

        if len(content) > MAX_BYTES[media_type]:
            limit = MAX_BYTES[media_type] // MEGABYTE
            kind = "PDF" if media_type == PDF else "image"
            raise FileTooLarge(f"The {kind} is larger than {limit} MB.")

        if media_type == PDF:
            pages = pdf_pages.count_pages(content)
            if pages < 1:
                raise UnreadableFile("The PDF has no pages.")
            if pages > MAX_PDF_PAGES:
                raise TooManyPages(f"The PDF has more than {MAX_PDF_PAGES} pages.")

        return cls(media_type=media_type, content=content)
