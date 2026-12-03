"""The Ollama adapter, with its HTTP transport stubbed: no model runs."""
import asyncio
import json

import httpx
import pytest

from src.imports.domain.value_objects.booking_file import BookingFile
from src.imports.infrastructure.ollama.extractor import OllamaFlightExtractor

from tests.fakes import pdf, text_pdf
from tests.test_claude_extractor import flight

PDF_FILE = BookingFile("application/pdf", text_pdf("Flight EX 123 Bogota BOG to Paris CDG"))


def reply(*flights, done_reason="stop", content=None):
    answer = json.dumps({"flights": list(flights)}) if content is None else content
    return httpx.Response(200, json={
        "model": "llama3.1:8b", "message": {"role": "assistant", "content": answer},
        "done": True, "done_reason": done_reason, "prompt_eval_count": 900, "eval_count": 60,
    })


def extract(respond, file=PDF_FILE):
    sent = []

    def handler(request):
        sent.append(request)
        return respond(request) if callable(respond) else respond

    client = httpx.AsyncClient(
        base_url="http://ollama.test", transport=httpx.MockTransport(handler)
    )
    result = asyncio.run(OllamaFlightExtractor(client, "llama3.1:8b").extract(file))
    return result, sent


def test_the_pdf_text_is_sent_for_a_structured_answer():
    result, (request,) = extract(reply(flight()))

    body = json.loads(request.content)
    assert str(request.url) == "http://ollama.test/api/chat"
    assert (body["model"], body["stream"]) == ("llama3.1:8b", False)
    assert body["options"] == {"temperature": 0, "num_ctx": 16384}
    assert "flights" in body["format"]["properties"]
    assert "Flight EX 123 Bogota BOG to Paris CDG" in body["messages"][-1]["content"]
    assert [read.flight_number for read in result] == ["EX123"]
