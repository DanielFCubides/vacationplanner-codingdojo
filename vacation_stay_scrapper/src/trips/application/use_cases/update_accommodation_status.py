"""
Update Accommodation Status Use Case (PRD-07)

Updates the status of a single accommodation within a trip, enforcing
the accommodation state machine via the Trip aggregate.
"""
from ..load_trip import load_trip
from ...domain.entities.trip import Trip
from ...domain.repositories.trip_repository import ITripRepository
from ...domain.value_objects.access import Caller, TripPermission


class UpdateAccommodationStatusUseCase:
    """Use case for updating an accommodation's status."""

    def __init__(self, repository: ITripRepository):
        self._repository = repository

    async def execute(
        self, trip_id: str, accommodation_id: str, new_status: str, caller: Caller
    ) -> Trip:
        """
        Update an accommodation's status on a trip the caller may edit.

        Raises:
            EntityNotFound: trip missing or the caller has no role on it
            PermissionDenied: the caller may only view the trip
            ChildNotFound: accommodation not present on the trip
            InvalidStatusTransition: illegal status move
        """
        trip = await load_trip(
            self._repository, trip_id, caller, TripPermission.EDIT
        )

        trip.update_accommodation_status(accommodation_id, new_status)

        return await self._repository.save(trip)
