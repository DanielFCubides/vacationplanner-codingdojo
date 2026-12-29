"""
Update Traveler Use Case

Updates a single Traveler of an owner's trip by its stable ID, leaving the
rest of the trip untouched.
"""
from ..load_trip import load_trip
from ...domain.entities.trip import Trip
from ...domain.entities.traveler import Traveler
from ...domain.repositories.trip_repository import ITripRepository
from ...domain.value_objects.access import Caller, TripPermission


class UpdateTravelerUseCase:
    """Use case for updating a single Traveler within a trip."""

    def __init__(self, repository: ITripRepository):
        self._repository = repository

    async def execute(
        self, trip_id: str, traveler: Traveler, caller: Caller
    ) -> Trip:
        """
        Replace a Traveler on a trip, keeping the existing Traveler's ID.
        Only the Trip owner may do so.

        Raises:
            EntityNotFound: trip missing or the caller has no role on it
            PermissionDenied: the caller is not the Trip owner
            ChildNotFound: Traveler not present on the trip
            ValueError: the new email is the Trip owner's or already used
        """
        trip = await load_trip(
            self._repository, trip_id, caller, TripPermission.MANAGE
        )

        # Managing the Team is owner-only, so the caller's email is the owner's.
        trip.replace_traveler(traveler, owner_email=caller.email)

        return await self._repository.save(trip)
