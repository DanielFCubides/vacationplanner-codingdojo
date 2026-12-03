from abc import ABC, abstractmethod

from ..entities.extracted_flight import ExtractedFlight
from ..value_objects.booking_file import BookingFile


class IFlightExtractor(ABC):
    @abstractmethod
    def is_configured(self) -> bool:
        """False when it can't read any file, for lack of a model key."""

    @abstractmethod
    async def extract(self, file: BookingFile) -> tuple[ExtractedFlight, ...]:
        """Return the Flights in the file. Raise ExtractionFailed if it can't be read."""
