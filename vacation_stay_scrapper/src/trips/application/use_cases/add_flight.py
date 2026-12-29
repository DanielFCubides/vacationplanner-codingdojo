"""
Add Flight Use Case

Adds a single flight to an existing trip, leaving the rest of the
trip (travelers, other flights, accommodations, activities) untouched.
"""
from ..load_trip import load_trip
from ...domain.entities.trip import Trip
from ...domain.entities.flight import Flight
from ...domain.repositories.trip_repository import ITripRepository
from ...domain.value_objects.access import Caller, TripPermission


class AddFlightUseCase:
    """Use case for adding a flight to an existing trip."""

    def __init__(self, repository: ITripRepository):
        self._repository = repository

    async def execute(
        self, trip_id: str, flight: Flight, caller: Caller
    ) -> Trip:
        """
        Append a flight to a trip the caller may edit (owner or Editor).

        Raises:
            EntityNotFound: trip missing or the caller has no role on it
            PermissionDenied: the caller may only view the trip
        """
        trip = await load_trip(
            self._repository, trip_id, caller, TripPermission.EDIT
        )

        trip.add_flight(flight)

        return await self._repository.save(trip)
