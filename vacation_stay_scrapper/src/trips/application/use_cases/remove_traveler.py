"""
Remove Traveler Use Case

Removes a single Traveler from an owner's trip, leaving the rest of the trip
untouched.
"""
from ..load_trip import load_trip
from ...domain.entities.trip import Trip
from ...domain.repositories.trip_repository import ITripRepository
from ...domain.value_objects.access import Caller, TripPermission


class RemoveTravelerUseCase:
    """Use case for removing a Traveler from a trip."""

    def __init__(self, repository: ITripRepository):
        self._repository = repository

    async def execute(self, trip_id: str, traveler_id: str, caller: Caller) -> Trip:
        """
        Remove a Traveler from a trip. Only the Trip owner may do so.

        Raises:
            EntityNotFound: trip missing or the caller has no role on it
            PermissionDenied: the caller is not the Trip owner
            ChildNotFound: Traveler not present on the trip
        """
        trip = await load_trip(
            self._repository, trip_id, caller, TripPermission.MANAGE
        )

        trip.remove_traveler(traveler_id)

        return await self._repository.save(trip)
