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
    
    async def execute(self, owner_id: str) -> List[Trip]:
        """
        Get all trips belonging to the authenticated owner.

        Args:
            owner_id: Authenticated user ID (JWT sub claim)

        Returns:
            List of trips owned by the user
        """
        return await self._repository.find_all_by_owner(owner_id)
