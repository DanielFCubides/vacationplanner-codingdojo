"""
Update Traveler Use Case

Updates a single Traveler of an owner's trip by its stable ID, leaving the
rest of the trip untouched.
"""
from typing import Optional

from ...domain.entities.trip import Trip
from ...domain.entities.traveler import Traveler
from ...domain.repositories.trip_repository import ITripRepository
from ....shared.domain.exceptions import EntityNotFound


class UpdateTravelerUseCase:
    """Use case for updating a single Traveler within a trip."""

    def __init__(self, repository: ITripRepository):
        self._repository = repository

    async def execute(
        self,
        trip_id: str,
        traveler: Traveler,
        owner_id: str,
        owner_email: Optional[str] = None,
    ) -> Trip:
        """
        Replace a Traveler on a trip owned by the authenticated user.

        The incoming Traveler must carry the existing Traveler's ID.

        Raises:
            EntityNotFound: trip missing or not owned by the user
            ChildNotFound: Traveler not present on the trip
            ValueError: the new email is the Trip owner's or already used
        """
        trip = await self._repository.find_by_owner(int(trip_id), owner_id)
        if trip is None:
            raise EntityNotFound(entity_type="Trip", entity_id=trip_id)

        trip.replace_traveler(traveler, owner_email=owner_email)

        return await self._repository.save(trip)
