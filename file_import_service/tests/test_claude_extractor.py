"""The Claude adapter, with the SDK's network transport stubbed: no real calls."""
import asyncio
import base64
import json
import logging

import httpx2
import pytest
from anthropic import AsyncAnthropic, DefaultAsyncHttpxClient

from src.imports.domain.entities.extracted_flight import FlightEndpoint, ForeignPrice
from src.imports.domain.exceptions import ExtractionFailed
from src.imports.domain.value_objects.booking_file import BookingFile
from src.imports.infrastructure.claude.extractor import ClaudeFlightExtractor

PDF_FILE = BookingFile("application/pdf", b"%PDF-synthetic")


def flight(**changes):
    values = {
        "airline": "Example Air",
        "flight_number": "EX123",
        "departure": {"airport": "BOG", "city": "Bogota", "time": "2026-03-14T08:35"},
        "arrival": {"airport": "CDG", "city": "Paris", "time": "2026-03-15T01:10"},
        "duration": "11h 35m",
        "stops": 0,
        "price_usd": 820.5,
        "other_currency_price": None,
        "cabin_class": "Economy",
        "doubtful_fields": [],
    }
    return {**values, **changes}


def reply(*flights, stop_reason="end_turn", content=None):
    text = {"type": "text", "text": json.dumps({"flights": list(flights)})}
    return httpx2.Response(200, json={
        "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
        "content": [text] if content is None else content,
        "stop_reason": stop_reason, "stop_sequence": None,
        "usage": {"input_tokens": 1234, "output_tokens": 56},
    })


def extractor(respond):
    sent = []

    def handler(request):
        sent.append(request)
        return respond(request) if callable(respond) else respond

    client = AsyncAnthropic(
        api_key="test-key",
        max_retries=0,
        http_client=DefaultAsyncHttpxClient(transport=httpx2.MockTransport(handler)),
    )
    return ClaudeFlightExtractor(client, "claude-opus-5-5"), sent


def extract(respond, file=PDF_FILE):
    return asyncio.run(extractor(respond)[0].extract(file))


def only_flight(**changes):
    (result,) = extract(reply(flight(**changes)))
    return result


def test_without_a_key_it_is_not_configured():
    assert ClaudeFlightExtractor(None, "claude-opus-5-5").is_configured() is False
    assert extractor(reply())[0].is_configured() is True


@pytest.mark.parametrize("media_type, block", [
    ("application/pdf", "document"),
    ("image/png", "image"),
    ("image/jpeg", "image"),
])
def test_the_file_is_sent_for_a_structured_answer_with_a_fallback(media_type, block):
    adapter, sent = extractor(reply())

    asyncio.run(adapter.extract(BookingFile(media_type, b"synthetic bytes")))

    (request,) = sent
    body = json.loads(request.content)
    assert body["model"] == "claude-opus-5-5"
    assert body["fallbacks"] == "default"
    assert "server-side-fallback-2026-07-01" in request.headers["anthropic-beta"]
    assert body["output_config"]["format"]["type"] == "json_schema"
    assert body["output_config"]["effort"] == "medium"
    assert body["messages"][0]["content"][0] == {
        "type": block,
        "source": {
            "type": "base64",
            "media_type": media_type,
            "data": base64.b64encode(b"synthetic bytes").decode(),
        },
    }


def test_the_schema_stays_within_the_limit_on_nullable_fields():
    adapter, sent = extractor(reply())
    asyncio.run(adapter.extract(PDF_FILE))
    schema = json.loads(sent[0].content)["output_config"]["format"]["schema"]

    def unions(node):
        if "$ref" in node:
            return unions(schema["$defs"][node["$ref"].rsplit("/", 1)[1]])
        own = int("anyOf" in node or isinstance(node.get("type"), list))
        children = [*node.get("properties", {}).values(), *node.get("anyOf", [])]
        if "items" in node:
            children.append(node["items"])
        return own + sum(unions(child) for child in children)

    assert unions(schema) <= 16  # the API rejects more


def test_a_flight_is_returned_as_stated():
    result = only_flight(doubtful_fields=["departure.city"])

    assert (result.airline, result.flight_number) == ("Example Air", "EX123")
    assert result.departure == FlightEndpoint("BOG", "Bogota", "2026-03-14T08:35")
    assert result.arrival == FlightEndpoint("CDG", "Paris", "2026-03-15T01:10")
    assert (result.duration, result.stops, result.cabin_class) == ("11h 35m", 0, "Economy")
    assert (result.price, result.original_price) == (820.5, None)
    assert result.doubtful_fields == ("departure.city",)


def test_every_flight_in_the_file_is_returned():
    results = extract(reply(flight(flight_number="EX1"), flight(flight_number="EX2")))

    assert [result.flight_number for result in results] == ["EX1", "EX2"]


def test_a_file_with_no_flight_returns_none():
    assert extract(reply()) == ()


def test_values_the_form_could_not_hold_are_left_blank():
    result = only_flight(
        airline="  ",
        departure={"airport": "bog", "city": None, "time": "14 March, 08:35"},
        arrival={"airport": "Paris", "city": " Paris ", "time": "2026-13-40T99:99"},
        stops=-1,
        price_usd=-5,
    )

    assert result.airline is None
    assert result.departure == FlightEndpoint("BOG", None, None)
    assert result.arrival == FlightEndpoint(None, "Paris", None)
    assert (result.stops, result.price) == (None, None)


def test_capitalisation_of_fixed_values_is_not_relied_on():
    result = only_flight(cabin_class="business", doubtful_fields=["flightnumber", "Price"])

    assert result.cabin_class == "Business"
    assert result.doubtful_fields == ("flightNumber", "price")


@pytest.mark.parametrize("usd, other, price, original", [
    (None, {"amount": 450000, "currency": "cop"}, None, ForeignPrice(450000, "COP")),
    (None, {"amount": 99.0, "currency": "USD"}, 99.0, None),
    (120.0, {"amount": 110.0, "currency": "EUR"}, 120.0, None),
    (None, None, None, None),
])
def test_only_a_price_in_us_dollars_fills_the_price(usd, other, price, original):
    result = only_flight(price_usd=usd, other_currency_price=other)

    assert (result.price, result.original_price) == (price, original)


def test_an_answer_continued_by_the_fallback_model_is_read_after_the_switch():
    content = [
        {"type": "text", "text": '{"flights": [{"airline": "Cut'},
        {"type": "fallback", "from": {"model": "claude-opus-5-5"},
         "to": {"model": "claude-opus-4-8"}, "trigger": {"type": "refusal", "category": None}},
        {"type": "text", "text": json.dumps({"flights": [flight()]})},
    ]

    (result,) = extract(reply(content=content))

    assert result.airline == "Example Air"


@pytest.mark.parametrize("response, message", [
    (reply(stop_reason="refusal", content=[]), "declined"),
    (reply(flight(), stop_reason="max_tokens"), "too much"),
    (reply(content=[]), "couldn't be read"),
    (reply(content=[{"type": "text", "text": "Jane Doe flies on Friday"}]), "couldn't be read"),
    (httpx2.Response(400, json={"error": {"message": "bad image"}}), "couldn't be read"),
    (httpx2.Response(401, json={"error": {"message": "bad key sk-x"}}), "unavailable"),
    (httpx2.Response(429, json={}), "unavailable"),
    (httpx2.Response(529, json={}), "unavailable"),
], ids=["refusal", "truncated", "empty", "not json", "400", "401", "429", "529"])
def test_a_failure_has_a_message_safe_to_show(response, message):
    with pytest.raises(ExtractionFailed) as failure:
        extract(response)

    assert message in str(failure.value)
    for secret in ("Jane", "sk-x", "bad image"):
        assert secret not in str(failure.value)


@pytest.mark.parametrize("error, message", [
    (httpx2.ReadTimeout, "too long"),
    (httpx2.ConnectError, "unavailable"),
])
def test_a_network_failure_has_a_message_safe_to_show(error, message):
    def fail(request):
        raise error("boom", request=request)

    with pytest.raises(ExtractionFailed, match=message):
        extract(fail)


def test_token_counts_are_logged_and_extracted_values_are_not(caplog):
    caplog.set_level(logging.DEBUG, logger="src")

    extract(reply(flight()))

    ours = " ".join(r.getMessage() for r in caplog.records if r.name.startswith("src"))
    assert "1234" in ours and "56" in ours
    assert "Example Air" not in ours and "EX123" not in ours
