"""In-memory stand-ins for the model, Redis and the signed-in user."""
from io import BytesIO

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from src.imports.domain.repositories.import_job_store import IImportJobStore
from src.imports.domain.repositories.upload_counter import IUploadCounter
from src.imports.domain.services.flight_extractor import IFlightExtractor

PNG = b"\x89PNG\r\n\x1a\nsynthetic"
JPEG = b"\xff\xd8\xffsynthetic"


def pdf(pages: int = 1, password: str | None = None) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    if password is not None:
        writer.encrypt(password)
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def text_pdf(line: str) -> bytes:
    """A one-page PDF that has this line as its text."""
    writer = PdfWriter()
    page = writer.add_blank_page(width=600, height=200)
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
    )
    content = DecodedStreamObject()
    content.set_data(f"BT /F1 11 Tf 20 100 Td ({line}) Tj ET".encode("latin-1"))
    page[NameObject("/Contents")] = writer._add_object(content)
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def upload(client, content: bytes, name: str = "booking.pdf", user: str = "user-1"):
    return client.post("/api/imports", files={"file": (name, content)}, headers={"X-User": user})


class InMemoryJobStore(IImportJobStore):
    def __init__(self):
        self.jobs = {}

    async def save(self, job):
        self.jobs[job.id] = job

    async def find_by_id(self, job_id):
        return self.jobs.get(job_id)


class InMemoryUploadCounter(IUploadCounter):
    def __init__(self):
        self.counts = {}

    async def try_count(self, user_id, day, limit):
        count = self.counts.get((user_id, day), 0)
        if count >= limit:
            return False
        self.counts[(user_id, day)] = count + 1
        return True


class FakeExtractor(IFlightExtractor):
    def __init__(self):
        self.configured = True
        self.flights = ()
        self.error: Exception | None = None
        self.read = []

    def is_configured(self):
        return self.configured

    async def extract(self, file):
        self.read.append(file)
        if self.error:
            raise self.error
        return self.flights
