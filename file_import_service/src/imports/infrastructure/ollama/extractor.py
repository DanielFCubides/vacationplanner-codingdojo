"""Read Flights with a local Ollama model, from a PDF's text. For testing without cost."""
import asyncio

import httpx

from ...domain.entities.extracted_flight import ExtractedFlight
from ...domain.services.flight_extractor import IFlightExtractor
from ...domain.value_objects.booking_file import BookingFile
from ..claude.prompt import REQUEST, SYSTEM
from ..claude.schema import Extraction, to_domain
from ..pdf_pages import pdf_text

_OPTIONS = {"temperature": 0, "num_ctx": 16384}


class OllamaFlightExtractor(IFlightExtractor):
    def __init__(self, client: httpx.AsyncClient, model: str):
        self._client = client
        self._model = model

    def is_configured(self) -> bool:
        return True  # no key to lack

    async def extract(self, file: BookingFile) -> tuple[ExtractedFlight, ...]:
        text = await asyncio.to_thread(pdf_text, file.content)
        messages = [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"<file>\n{text}\n</file>\n\n{REQUEST}"},
        ]
        response = await self._client.post("/api/chat", json={
            "model": self._model, "messages": messages, "stream": False,
            "format": Extraction.model_json_schema(), "options": _OPTIONS,
        })
        answer = response.json()["message"]["content"]
        return to_domain(Extraction.model_validate_json(answer))
