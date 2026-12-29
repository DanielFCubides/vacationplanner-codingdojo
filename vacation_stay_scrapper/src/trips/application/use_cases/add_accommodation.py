"""
Add Accommodation Use Case

Adds a single accommodation to an existing trip, leaving the rest of
the trip (travelers, flights, other accommodations, activities) untouched.
"""
from ..load_trip import load_trip
from ...domain.entities.trip import Trip
from ...domain.entities.accommodation import Accommodation
from ...domain.repositories.trip_repository import ITripRepository
from ...domain.value_objects.access import Caller, TripPermission


class AddAccommodationUseCase:
    """Use case for adding an accommodation to an existing trip."""

    def __init__(self, repository: ITripRepository):
        self._repository = repository

    async def execute(
        self, trip_id: str, accommodation: Accommodation, caller: Caller
    ) -> Trip:
        """
        Append an accommodation to a trip the caller may edit.

        Raises:
            EntityNotFound: trip missing or the caller has no role on it
            PermissionDenied: the caller may only view the trip
        """
        trip = await load_trip(
            self._repository, trip_id, caller, TripPermission.EDIT
        )

        trip.add_accommodation(accommodation)

        return await self._repository.save(trip)
