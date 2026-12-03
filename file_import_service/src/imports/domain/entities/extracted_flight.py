from dataclasses import dataclass


@dataclass(frozen=True)
class FlightEndpoint:
    """A departure or an arrival, as the document states it."""

    airport: str | None = None
    city: str | None = None
    time: str | None = None  # local time as printed, YYYY-MM-DDTHH:MM


@dataclass(frozen=True)
class ForeignPrice:
    amount: float
    currency: str


@dataclass(frozen=True)
class ExtractedFlight:
    """A Flight read from a booking file. None means the document doesn't say."""

    airline: str | None = None
    flight_number: str | None = None
    departure: FlightEndpoint = FlightEndpoint()
    arrival: FlightEndpoint = FlightEndpoint()
    duration: str | None = None
    stops: int | None = None
    price: float | None = None  # USD only
    original_price: ForeignPrice | None = None  # a price in another currency
    cabin_class: str | None = None
    doubtful_fields: tuple[str, ...] = ()
