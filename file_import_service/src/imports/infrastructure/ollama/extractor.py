"""Read Flights with a local Ollama model, from a PDF's text. For testing without cost."""
import asyncio
import logging

import httpx
from pydantic import ValidationError

from ...domain.entities.extracted_flight import ExtractedFlight
from ...domain.exceptions import ExtractionFailed, UnreadableFile
from ...domain.services.flight_extractor import IFlightExtractor
from ...domain.value_objects.booking_file import PDF, BookingFile
from ..claude.prompt import REQUEST, SYSTEM
from ..claude.schema import Extraction, to_domain
from ..pdf_pages import pdf_text

logger = logging.getLogger(__name__)

# Ollama silently cuts what doesn't fit its context, so longer text is refused.
MAX_CHARACTERS = 40_000
_OPTIONS = {"temperature": 0, "num_ctx": 16384}
_NEEDS_TEXT = "The local model can only read PDFs that contain text, not images or scans."
_TOO_MUCH = "The file has too much in it to read at once."
_UNREADABLE = "The file couldn't be read. Try again, or add the flight by hand."
_UNAVAILABLE = "The reading service is unavailable. Try again later."


class OllamaFlightExtractor(IFlightExtractor):
    def __init__(self, client: httpx.AsyncClient, model: str):
        self._client = client
        self._model = model

    def is_configured(self) -> bool:
        return True  # no key to lack

    async def extract(self, file: BookingFile) -> tuple[ExtractedFlight, ...]:
        answer = await self._ask(await self._text(file))
        try:
            return to_domain(Extraction.model_validate_json(answer))
        except ValidationError:
            # Not chained: the validation error quotes what was read.
            raise ExtractionFailed(_UNREADABLE) from None

    async def _text(self, file: BookingFile) -> str:
        if file.media_type != PDF:
            raise ExtractionFailed(_NEEDS_TEXT)
        try:
            text = await asyncio.to_thread(pdf_text, file.content)
        except UnreadableFile:
            raise ExtractionFailed(_UNREADABLE) from None
        if not text:
            raise ExtractionFailed(_NEEDS_TEXT)
        if len(text) > MAX_CHARACTERS:
            raise ExtractionFailed(_TOO_MUCH)
        return text

    async def _ask(self, text: str) -> str:
        messages = [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"<file>\n{text}\n</file>\n\n{REQUEST}"},
        ]
        try:
            response = await self._client.post("/api/chat", json={
                "model": self._model, "messages": messages, "stream": False,
                "format": Extraction.model_json_schema(), "options": _OPTIONS,
            })
            response.raise_for_status()
            body = response.json()
            answer, stopped = body["message"]["content"], body.get("done_reason")
        except httpx.TimeoutException:
            raise ExtractionFailed("Reading the file took too long. Try again.") from None
        except httpx.HTTPStatusError as error:
            # 404 usually means the model isn't pulled.
            logger.warning("Ollama request failed with status %d", error.response.status_code)
            raise ExtractionFailed(_UNAVAILABLE) from None
        except httpx.HTTPError as error:
            logger.warning("Ollama request failed: %s", type(error).__name__)
            raise ExtractionFailed(_UNAVAILABLE) from None
        except (ValueError, KeyError, TypeError):
            raise ExtractionFailed(_UNREADABLE) from None
        logger.info(
            "Model %s stopped with %s: %s input tokens, %s output tokens", self._model,
            stopped, body.get("prompt_eval_count"), body.get("eval_count"),
        )
        if stopped == "length":
            raise ExtractionFailed(_TOO_MUCH)
        return answer
