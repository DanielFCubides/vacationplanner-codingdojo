"""
Delete Trip Use Case

Handles trip deletion.
"""
from ..load_trip import load_trip
from ...domain.repositories.trip_repository import ITripRepository
from ...domain.value_objects.access import Caller, TripPermission


class DeleteTripUseCase:
    """Use case for deleting a trip"""

    def __init__(self, repository: ITripRepository):
        """
        Initialize use case

        Args:
            repository: Trip repository implementation
        """
        self._repository = repository

    async def execute(self, trip_id: str, caller: Caller) -> bool:
        """
        Delete a trip. Only the Trip owner may do so.

        Args:
            trip_id: Trip identifier string
            caller: The authenticated user

        Returns:
            True if deleted successfully

        Raises:
            EntityNotFound: trip missing or the caller has no role on it
            PermissionDenied: the caller is not the Trip owner
        """
        trip = await load_trip(
            self._repository, trip_id, caller, TripPermission.MANAGE
        )

        return await self._repository.delete(trip.id)
