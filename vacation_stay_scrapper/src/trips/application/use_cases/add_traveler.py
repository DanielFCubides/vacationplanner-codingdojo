"""
Add Traveler Use Case

Adds a single Traveler to an owner's existing trip, leaving the rest of the
trip untouched.
"""
from ..load_trip import load_trip
from ...domain.entities.trip import Trip
from ...domain.entities.traveler import Traveler
from ...domain.repositories.trip_repository import ITripRepository
from ...domain.value_objects.access import Caller, TripPermission


class AddTravelerUseCase:
    """Use case for adding a Traveler to an existing trip."""

    def __init__(self, repository: ITripRepository):
        self._repository = repository

    async def execute(
        self, trip_id: str, traveler: Traveler, caller: Caller
    ) -> Trip:
        """
        Add a Traveler to a trip. Only the Trip owner may do so.

        Raises:
            EntityNotFound: trip missing or the caller has no role on it
            PermissionDenied: the caller is not the Trip owner
            ValueError: the email is the Trip owner's or already used
        """
        trip = await load_trip(
            self._repository, trip_id, caller, TripPermission.MANAGE
        )

        # Managing the Team is owner-only, so the caller's email is the owner's.
        trip.add_traveler(traveler, owner_email=caller.email)

        return await self._repository.save(trip)
