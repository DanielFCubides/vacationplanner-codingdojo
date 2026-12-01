"""
Load a Trip for a caller

The one place that decides whether a caller may act on a Trip.
"""
from ..domain.entities.trip import Trip
from ..domain.repositories.trip_repository import ITripRepository
from ..domain.value_objects.access import Caller, TripPermission
from ...shared.domain.exceptions import EntityNotFound, PermissionDenied


async def load_trip(
    repository: ITripRepository,
    trip_id: str,
    caller: Caller,
    permission: TripPermission,
) -> Trip:
    """
    Return the Trip if the caller's role on it allows the permission.

    Raises:
        EntityNotFound: trip missing, or the caller has no role on it (the two
            look the same, so nobody learns which trips exist)
        PermissionDenied: the caller's role doesn't allow the permission
    """
    # Anything but viewing changes the trip: lock it before reading, so the role
    # check and the save see the same trip.
    trip = await repository.find_by_id(
        int(trip_id), for_update=permission is not TripPermission.VIEW
    )
    role = trip.role_of(caller) if trip else None
    if role is None:
        raise EntityNotFound(entity_type="Trip", entity_id=trip_id)
    if not role.allows(permission):
        raise PermissionDenied(
            "Only the Trip owner can do this"
            if permission is TripPermission.MANAGE
            else "You can only view this Trip"
        )
    return trip
