from datetime import UTC, datetime, timedelta

from src.imports.domain.entities.extracted_flight import (
    ExtractedFlight,
    FlightEndpoint,
    ForeignPrice,
)
from src.imports.domain.entities.import_job import ImportJob
from src.imports.domain.exceptions import ExtractionFailed
from tests.fakes import PNG, upload


def status(client, job_id, user="user-1"):
    return client.get(f"/api/imports/{job_id}", headers={"X-User": user})


def imported(client):
    return status(client, upload(client, PNG).json()["id"]).json()


def test_a_read_file_returns_its_flights(client, extractor):
    extractor.flights = (
        ExtractedFlight(
            airline="Example Air",
            flight_number="EX123",
            departure=FlightEndpoint("BOG", "Bogota", "2026-03-14T08:35"),
            arrival=FlightEndpoint("CDG", "Paris", "2026-03-15T01:10"),
            stops=0,
            original_price=ForeignPrice(450.5, "EUR"),
            doubtful_fields=("departure.airport",),
        ),
    )

    body = imported(client)

    assert body["status"] == "ready"
    assert body["error"] is None
    assert body["flights"] == [{
        "airline": "Example Air",
        "flightNumber": "EX123",
        "departure": {"airport": "BOG", "city": "Bogota", "time": "2026-03-14T08:35"},
        "arrival": {"airport": "CDG", "city": "Paris", "time": "2026-03-15T01:10"},
        "duration": None,
        "stops": 0,
        "price": None,
        "originalPrice": {"amount": 450.5, "currency": "EUR"},
        "cabinClass": None,
        "doubtfulFields": ["departure.airport"],
    }]


def test_a_file_with_no_flight_is_ready_and_empty(client):
    body = imported(client)

    assert (body["status"], body["flights"]) == ("ready", [])


def test_a_failed_read_shows_its_message(client, extractor):
    extractor.error = ExtractionFailed("The model declined to read this file.")

    body = imported(client)

    assert (body["status"], body["error"]) == ("failed", "The model declined to read this file.")


def test_a_timeout_fails_the_job(client, extractor):
    extractor.error = TimeoutError()

    body = imported(client)

    assert body["status"] == "failed"
    assert "too long" in body["error"]


def test_an_unexpected_error_is_neither_shown_nor_logged(client, extractor, caplog):
    extractor.error = RuntimeError("passenger Jane Doe")

    body = imported(client)

    assert body["status"] == "failed"
    assert "Jane" not in body["error"]
    assert "Jane" not in caplog.text


def test_a_job_pending_past_its_deadline_is_failed(client, jobs):
    # As left behind by a restart: stored, with nothing processing it.
    now = datetime.now(UTC)
    fresh = ImportJob.start("user-1", now - timedelta(minutes=2))
    abandoned = ImportJob.start("user-1", now - timedelta(minutes=4))
    jobs.jobs = {job.id: job for job in (fresh, abandoned)}

    assert status(client, fresh.id).json()["status"] == "pending"
    assert status(client, abandoned.id).json()["status"] == "failed"


def test_only_the_uploader_can_read_a_job(client):
    job_id = upload(client, PNG, user="user-1").json()["id"]

    other = status(client, job_id, user="user-2")

    assert other.status_code == 404
    assert other.json() == status(client, "unknown-id").json()
