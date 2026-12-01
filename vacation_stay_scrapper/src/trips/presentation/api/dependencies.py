"""
FastAPI Dependencies

Dependency injection for trip-related components.
"""
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.infrastructure.auth.dependencies import get_current_user
from src.shared.infrastructure.database.session import get_db_session
from ...domain.value_objects.access import Caller
from ...infrastructure.persistence.postgres_trip_repository import PostgresTripRepository
from ...domain.repositories.trip_repository import ITripRepository
from ...application.use_cases.create_trip import CreateTripUseCase
from ...application.use_cases.get_trip import GetTripUseCase, GetAllTripsUseCase
from ...application.use_cases.update_trip import UpdateTripUseCase
from ...application.use_cases.delete_trip import DeleteTripUseCase
from ...application.use_cases.update_flight_status import UpdateFlightStatusUseCase
from ...application.use_cases.update_flight import UpdateFlightUseCase
from ...application.use_cases.add_flight import AddFlightUseCase
from ...application.use_cases.add_accommodation import AddAccommodationUseCase
from ...application.use_cases.add_activity import AddActivityUseCase
from ...application.use_cases.add_traveler import AddTravelerUseCase
from ...application.use_cases.update_traveler import UpdateTravelerUseCase
from ...application.use_cases.remove_traveler import RemoveTravelerUseCase
from ...application.use_cases.update_budget import UpdateBudgetUseCase
from ...application.use_cases.update_accommodation_status import UpdateAccommodationStatusUseCase
from ...application.use_cases.update_activity_status import UpdateActivityStatusUseCase


def get_caller(
    current_user: dict = Depends(get_current_user)
) -> Caller:
    """
    Describe the authenticated user to the use cases.

    verified_email is what opens shared Trips, so it is set only when the token
    says exactly that the email is verified.
    """
    email = current_user.get("email")
    return Caller(
        user_id=current_user["sub"],
        name=current_user.get("name") or current_user.get("preferred_username"),
        email=email,
        verified_email=email if current_user.get("email_verified") is True else None,
    )


def get_trip_repository(
    session: AsyncSession = Depends(get_db_session)
) -> ITripRepository:
    return PostgresTripRepository(session)


def get_create_trip_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> CreateTripUseCase:
    return CreateTripUseCase(repository)


def get_get_trip_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> GetTripUseCase:
    return GetTripUseCase(repository)


def get_get_all_trips_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> GetAllTripsUseCase:
    return GetAllTripsUseCase(repository)


def get_update_trip_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> UpdateTripUseCase:
    return UpdateTripUseCase(repository)


def get_delete_trip_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> DeleteTripUseCase:
    return DeleteTripUseCase(repository)


def get_add_flight_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> AddFlightUseCase:
    return AddFlightUseCase(repository)


def get_add_accommodation_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> AddAccommodationUseCase:
    return AddAccommodationUseCase(repository)


def get_add_activity_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> AddActivityUseCase:
    return AddActivityUseCase(repository)


def get_add_traveler_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> AddTravelerUseCase:
    return AddTravelerUseCase(repository)


def get_update_traveler_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> UpdateTravelerUseCase:
    return UpdateTravelerUseCase(repository)


def get_remove_traveler_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> RemoveTravelerUseCase:
    return RemoveTravelerUseCase(repository)


def get_update_budget_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> UpdateBudgetUseCase:
    return UpdateBudgetUseCase(repository)


def get_update_flight_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> UpdateFlightUseCase:
    return UpdateFlightUseCase(repository)


def get_update_flight_status_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> UpdateFlightStatusUseCase:
    return UpdateFlightStatusUseCase(repository)


def get_update_accommodation_status_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> UpdateAccommodationStatusUseCase:
    return UpdateAccommodationStatusUseCase(repository)


def get_update_activity_status_use_case(
    repository: ITripRepository = Depends(get_trip_repository)
) -> UpdateActivityStatusUseCase:
    return UpdateActivityStatusUseCase(repository)
