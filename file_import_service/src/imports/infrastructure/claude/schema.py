"""The shape the model answers in, and its translation to the domain."""
import re
from datetime import datetime
from typing import Annotated, Literal, get_args

from pydantic import BaseModel, BeforeValidator

from ...domain.entities.extracted_flight import ExtractedFlight, FlightEndpoint, ForeignPrice

CabinClass = Literal["Economy", "Business", "First"]
DoubtfulName = Literal[
    "airline", "flightNumber", "departure.airport", "departure.city", "departure.time",
    "arrival.airport", "arrival.city", "arrival.time", "duration", "stops", "price", "cabinClass",
]


def _any_case(choices):
    """The API doesn't guarantee the capitalisation of a fixed value."""
    by_lower = {choice.lower(): choice for choice in get_args(choices)}
    return BeforeValidator(
        lambda value: by_lower.get(value.lower(), value) if isinstance(value, str) else value
    )


class _Endpoint(BaseModel):
    airport: str | None
    city: str | None
    time: str | None


class _Price(BaseModel):
    amount: float
    currency: str


class _Flight(BaseModel):
    airline: str | None
    flight_number: str | None
    departure: _Endpoint
    arrival: _Endpoint
    duration: str | None
    stops: int | None
    price_usd: float | None
    other_currency_price: _Price | None
    cabin_class: Annotated[CabinClass, _any_case(CabinClass)] | None
    doubtful_fields: list[Annotated[DoubtfulName, _any_case(DoubtfulName)]]


class Extraction(BaseModel):
    flights: list[_Flight]


def _text(value: str | None) -> str | None:
    return (value or "").strip() or None


def _airport(value: str | None) -> str | None:
    code = (value or "").strip().upper()
    return code if re.fullmatch(r"[A-Z]{3}", code) else None


def _local_time(value: str | None) -> str | None:
    if not value or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", value):
        return None
    try:
        datetime.fromisoformat(value)
    except ValueError:
        return None
    return value


def _not_negative(value):
    return value if value is not None and value >= 0 else None


def _endpoint(endpoint: _Endpoint) -> FlightEndpoint:
    return FlightEndpoint(
        _airport(endpoint.airport), _text(endpoint.city), _local_time(endpoint.time)
    )


def to_domain(extraction: Extraction) -> tuple[ExtractedFlight, ...]:
    """Blank anything the flight form couldn't hold; the user then types it."""
    flights = []
    for read in extraction.flights:
        price, original = _not_negative(read.price_usd), None
        other = read.other_currency_price
        if price is None and other and other.amount >= 0:
            currency = other.currency.strip().upper()
            if currency == "USD":
                price = other.amount
            else:
                original = ForeignPrice(other.amount, currency)
        flights.append(ExtractedFlight(
            airline=_text(read.airline),
            flight_number=_text(read.flight_number),
            departure=_endpoint(read.departure),
            arrival=_endpoint(read.arrival),
            duration=_text(read.duration),
            stops=_not_negative(read.stops),
            price=price,
            original_price=original,
            cabin_class=read.cabin_class,
            doubtful_fields=tuple(read.doubtful_fields),
        ))
    return tuple(flights)
