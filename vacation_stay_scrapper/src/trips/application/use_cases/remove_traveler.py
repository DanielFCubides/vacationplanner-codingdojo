"""
Remove Traveler Use Case

Removes a single Traveler from an owner's trip, leaving the rest of the trip
untouched.
"""
from ...domain.entities.trip import Trip
from ...domain.repositories.trip_repository import ITripRepository
from ....shared.domain.exceptions import EntityNotFound


class RemoveTravelerUseCase:
    """Use case for removing a Traveler from a trip."""

    def __init__(self, repository: ITripRepository):
        self._repository = repository

    async def execute(self, trip_id: str, traveler_id: str, owner_id: str) -> Trip:
        """
        Remove a Traveler from a trip owned by the authenticated user.

        Raises:
            EntityNotFound: trip missing or not owned by the user
            ChildNotFound: Traveler not present on the trip
        """
        trip = await self._repository.find_by_owner(int(trip_id), owner_id)
        if trip is None:
            raise EntityNotFound(entity_type="Trip", entity_id=trip_id)

        trip.remove_traveler(traveler_id)

        return await self._repository.save(trip)
