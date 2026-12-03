"""The Ollama adapter, with its HTTP transport stubbed: no model runs."""
import asyncio
import json
import logging
import traceback

import httpx
import pytest

from src.imports.domain.exceptions import ExtractionFailed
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


def refusal_of(respond, file=PDF_FILE) -> str:
    with pytest.raises(ExtractionFailed) as error:
        extract(respond, file)
    return str(error.value)


def timed_out(request):
    raise httpx.ReadTimeout("slow", request=request)


def down(request):
    raise httpx.ConnectError("refused", request=request)


@pytest.mark.parametrize("respond, said", [
    (reply(done_reason="length"), "too much"),
    (reply(content="not json"), "couldn't be read"),
    (httpx.Response(200, json={"error": "no message"}), "couldn't be read"),
    (httpx.Response(404, json={"error": "model not found"}), "unavailable"),
    (down, "unavailable"),
    (timed_out, "too long"),
])
def test_a_failed_reading_says_why(respond, said):
    assert said in refusal_of(respond)


@pytest.mark.parametrize("file, said", [
    (BookingFile("image/png", b"synthetic"), "contain text"),
    (BookingFile("application/pdf", pdf()), "contain text"),  # a scan has no text
    (BookingFile("application/pdf", text_pdf("x" * 40_001)), "too much"),
    (BookingFile("application/pdf", b"%PDF-damaged"), "couldn't be read"),
])
def test_what_the_model_cannot_read_is_never_sent(file, said):
    def unexpected(request):
        raise AssertionError("the model was called")

    assert said in refusal_of(unexpected, file)


def test_what_was_read_reaches_neither_the_logs_nor_the_error(caplog):
    answer = '{"flights": [{"airline": "SECRET-PASSENGER"}]}'

    with caplog.at_level(logging.DEBUG), pytest.raises(ExtractionFailed) as error:
        extract(reply(content=answer))

    shown = "".join(traceback.format_exception(error.value))
    assert "SECRET-PASSENGER" not in shown + caplog.text
