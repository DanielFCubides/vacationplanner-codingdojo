"""
Update Flight Use Case

Updates a single flight of a trip by its stable ID, leaving the
rest of the trip (travelers, other flights, accommodations, activities,
budget) untouched.
"""
from ..load_trip import load_trip
from ...domain.entities.trip import Trip
from ...domain.entities.flight import Flight
from ...domain.repositories.trip_repository import ITripRepository
from ...domain.value_objects.access import Caller, TripPermission


class UpdateFlightUseCase:
    """Use case for updating a single flight within a trip."""

    def __init__(self, repository: ITripRepository):
        self._repository = repository

    async def execute(
        self, trip_id: str, flight: Flight, caller: Caller
    ) -> Trip:
        """
        Replace a single flight on a trip the caller may edit.

        The incoming flight must carry the existing flight's ID so identity
        is preserved (unlike the trip-wide update, which regenerates IDs).

        Raises:
            EntityNotFound: trip missing or the caller has no role on it
            PermissionDenied: the caller may only view the trip
            ChildNotFound: flight not present on the trip
        """
        trip = await load_trip(
            self._repository, trip_id, caller, TripPermission.EDIT
        )

        trip.replace_flight(flight)

        return await self._repository.save(trip)
