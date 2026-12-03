import logging
from io import BytesIO

from pypdf import PdfReader

from ..domain.exceptions import UnreadableFile
from ..domain.services.pdf_page_counter import IPdfPageCounter

# pypdf quotes the bytes it can't parse in its warnings, and they are personal data.
logging.getLogger("pypdf").setLevel(logging.CRITICAL + 1)

_UNREADABLE = "The PDF couldn't be opened. It may be damaged or password-protected."


class PypdfPageCounter(IPdfPageCounter):
    def count_pages(self, content: bytes) -> int:
        try:
            reader = PdfReader(BytesIO(content))
            # The model can't read an encrypted PDF, even one that opens without a password.
            if reader.is_encrypted:
                raise UnreadableFile(_UNREADABLE)
            return len(reader.pages)
        except UnreadableFile:
            raise
        except Exception as error:  # a damaged file can fail in many ways
            raise UnreadableFile(_UNREADABLE) from error


def pdf_text(content: bytes) -> str:
    """The text of every page; empty for a scan."""
    try:
        reader = PdfReader(BytesIO(content))
        return "\n".join(page.extract_text() for page in reader.pages).strip()
    except Exception:  # not chained: it can quote the file
        raise UnreadableFile(_UNREADABLE) from None
