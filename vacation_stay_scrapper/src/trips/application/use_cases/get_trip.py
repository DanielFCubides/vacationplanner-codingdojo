"""
Get Trip Use Cases

Handles retrieval of trips.
"""
from typing import List

from ..load_trip import load_trip
from ...domain.entities.trip import Trip
from ...domain.repositories.trip_repository import ITripRepository
from ...domain.value_objects.access import Caller, TripPermission


class GetTripUseCase:
    """Use case for getting a single trip by ID"""
    
    def __init__(self, repository: ITripRepository):
        """
        Initialize use case
        
        Args:
            repository: Trip repository implementation
        """
        self._repository = repository
    
    async def execute(
        self,
        trip_id: str,
        caller: Caller,
        permission: TripPermission = TripPermission.VIEW,
    ) -> Trip:
        """
        Get a trip the caller has a role on.

        Routes that load a trip in order to change it pass EDIT, so a caller
        who may only view it is refused before anything is changed.

        Args:
            trip_id: Trip identifier string
            caller: The authenticated user
            permission: What the caller is about to do with the trip

        Returns:
            Trip entity

        Raises:
            EntityNotFound: trip missing or the caller has no role on it (the
                two look the same, to avoid leaking trip existence)
            PermissionDenied: the caller's role doesn't allow the permission
        """
        return await load_trip(self._repository, trip_id, caller, permission)


class GetAllTripsUseCase:
    """Use case for getting all trips"""
    
    def __init__(self, repository: ITripRepository):
        """
        Initialize use case
        
        Args:
            repository: Trip repository implementation
        """
        self._repository = repository
    
    async def execute(self, caller: Caller) -> List[Trip]:
        """
        Get the trips the caller owns or is a Traveler on.

        Also refreshes how the caller is shown on the trips they own, which is
        what their Travelers see.

        Args:
            caller: The authenticated user

        Returns:
            Trips the caller has a role on
        """
        await self._repository.update_owner_profile(
            caller.user_id, caller.name, caller.email
        )
        trips = await self._repository.find_all_accessible(
            caller.user_id, caller.verified_email
        )
        # The query only narrows the candidates; the Trip's role rule decides.
        return [trip for trip in trips if trip.role_of(caller) is not None]
