from datetime import date

from ..load_trip import load_trip
from ...domain.entities.trip import Trip
from ...domain.repositories.trip_repository import ITripRepository
from ...domain.value_objects.access import Caller, TripPermission
from ...domain.value_objects.trip_status import TripStatus
from ....shared.domain.exceptions import EntityNotFound


class UpdateTripUseCase:
    def __init__(self, repository: ITripRepository):
        self._repository = repository

    async def execute(self, trip_id: str, updated_trip: Trip, caller: Caller) -> Trip:
        """
        Save changes to a trip the caller may edit (owner or Editor).

        Args:
            trip_id: Trip identifier string
            updated_trip: Trip entity with updates applied
            caller: The authenticated user

        Returns:
            Updated trip

        Raises:
            EntityNotFound: trip missing or the caller has no role on it
            PermissionDenied: the caller may only view the trip
        """
        await load_trip(self._repository, trip_id, caller, TripPermission.EDIT)

        # Spent is derived from committed children, never taken from the client.
        updated_trip.recalculate_spent()

        return await self._repository.save(updated_trip)

    async def update_status(self, trip_id: str, caller: Caller, new_status: TripStatus) -> Trip:
        """
        Update the status of a trip the caller may edit.

        Uses the repository's update_status method to avoid SQLAlchemy
        identity map conflicts.

        Args:
            trip_id: Trip identifier string
            caller: The authenticated user
            new_status: New status to apply to the trip

        Returns:
            Updated trip

        Raises:
            EntityNotFound: trip missing or the caller has no role on it
            PermissionDenied: the caller may only view the trip
        """
        trip = await load_trip(
            self._repository, trip_id, caller, TripPermission.EDIT
        )

        updated = await self._repository.update_status(trip.id, str(new_status))

        if not updated:
            raise EntityNotFound(entity_type="Trip", entity_id=trip_id)

        trip.status = new_status
        trip.updated_at = date.today()

        return trip
