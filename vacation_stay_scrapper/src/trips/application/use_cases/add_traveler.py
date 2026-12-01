"""
Add Traveler Use Case

Adds a single Traveler to an owner's existing trip, leaving the rest of the
trip untouched.
"""
from typing import Optional

from ...domain.entities.trip import Trip
from ...domain.entities.traveler import Traveler
from ...domain.repositories.trip_repository import ITripRepository
from ....shared.domain.exceptions import EntityNotFound


class AddTravelerUseCase:
    """Use case for adding a Traveler to an existing trip."""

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
        Add a Traveler to a trip owned by the authenticated user.

        Raises:
            EntityNotFound: trip missing or not owned by the user
            ValueError: the email is the Trip owner's or already used
        """
        trip = await self._repository.find_by_owner(int(trip_id), owner_id)
        if trip is None:
            raise EntityNotFound(entity_type="Trip", entity_id=trip_id)

        trip.add_traveler(traveler, owner_email=owner_email)

        return await self._repository.save(trip)
