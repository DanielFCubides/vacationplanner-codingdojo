"""
Update Flight Status Use Case (PRD-07)

Updates the status of a single flight within a trip, enforcing the
flight state machine via the Trip aggregate.
"""
from ..load_trip import load_trip
from ...domain.entities.trip import Trip
from ...domain.repositories.trip_repository import ITripRepository
from ...domain.value_objects.access import Caller, TripPermission


class UpdateFlightStatusUseCase:
    """Use case for updating a flight's status."""

    def __init__(self, repository: ITripRepository):
        self._repository = repository

    async def execute(
        self, trip_id: str, flight_id: str, new_status: str, caller: Caller
    ) -> Trip:
        """
        Update a flight's status on a trip the caller may edit.

        The Trip owner and Editors may do this.

        Raises:
            EntityNotFound: trip missing or the caller has no role on it
            PermissionDenied: the caller may only view the trip
            ChildNotFound: flight not present on the trip
            InvalidStatusTransition: illegal status move
        """
        trip = await load_trip(
            self._repository, trip_id, caller, TripPermission.EDIT
        )

        trip.update_flight_status(flight_id, new_status)

        return await self._repository.save(trip)
