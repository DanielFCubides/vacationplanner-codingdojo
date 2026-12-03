from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from ...domain.entities.import_job import ImportStatus


class _Response(BaseModel):
    """camelCase on the wire, like the trip service."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class FlightEndpointResponse(_Response):
    airport: str | None
    city: str | None
    time: str | None


class ForeignPriceResponse(_Response):
    amount: float
    currency: str


class ExtractedFlightResponse(_Response):
    airline: str | None
    flight_number: str | None
    departure: FlightEndpointResponse
    arrival: FlightEndpointResponse
    duration: str | None
    stops: int | None
    price: float | None
    original_price: ForeignPriceResponse | None
    cabin_class: str | None
    doubtful_fields: list[str]


class ImportCreatedResponse(_Response):
    id: str


class ImportResponse(_Response):
    id: str
    status: ImportStatus
    flights: list[ExtractedFlightResponse]
    error: str | None
