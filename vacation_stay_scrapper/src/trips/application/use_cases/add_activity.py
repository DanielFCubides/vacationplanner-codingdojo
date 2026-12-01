"""
Add Activity Use Case

Adds a single activity to an existing trip, leaving the rest of the
trip (travelers, flights, accommodations, other activities) untouched.
"""
from ..load_trip import load_trip
from ...domain.entities.trip import Trip
from ...domain.entities.activity import Activity
from ...domain.repositories.trip_repository import ITripRepository
from ...domain.value_objects.access import Caller, TripPermission


class AddActivityUseCase:
    """Use case for adding an activity to an existing trip."""

    def __init__(self, repository: ITripRepository):
        self._repository = repository

    async def execute(
        self, trip_id: str, activity: Activity, caller: Caller
    ) -> Trip:
        """
        Append an activity to a trip the caller may edit.

        Raises:
            EntityNotFound: trip missing or the caller has no role on it
            PermissionDenied: the caller may only view the trip
        """
        trip = await load_trip(
            self._repository, trip_id, caller, TripPermission.EDIT
        )

        trip.add_activity(activity)

        return await self._repository.save(trip)
