"""
Trip API Routes

FastAPI routes for trip management CRUD operations.
"""
import logging

from fastapi import APIRouter, Depends, status, HTTPException, Request
from typing import List, Annotated

from fastapi.security import HTTPBearer

from src.shared.infrastructure.telemetry.span_enrichment import enrich_span, EntityContext


def enrich_span_with_entity_ids(request: Request) -> None:
    """Enrich the current span with entity IDs from the request path."""
    path_params = getattr(request, "path_params", None) or {}
    enrich_span(EntityContext(path_params))
from src.shared.domain.exceptions import EntityNotFound
from .schemas import (
    TripCreateRequest,
    TripUpdateRequest,
    UpdateTripStatusRequest,
    TripResponse,
    TripListResponse,
    MessageResponse,
    ChildStatusUpdateRequest,
    FlightCreateRequest,
    FlightUpdateRequest,
    AccommodationCreateRequest,
    ActivityCreateRequest,
    BudgetUpdateRequest,
    TravelerCreateRequest
)
from .dependencies import (
    get_create_trip_use_case,
    get_get_trip_use_case,
    get_get_all_trips_use_case,
    get_update_trip_use_case,
    get_delete_trip_use_case,
    get_add_flight_use_case,
    get_update_flight_use_case,
    get_add_accommodation_use_case,
    get_add_activity_use_case,
    get_add_traveler_use_case,
    get_update_traveler_use_case,
    get_remove_traveler_use_case,
    get_caller,
    get_update_budget_use_case,
    get_update_flight_status_use_case,
    get_update_accommodation_status_use_case,
    get_update_activity_status_use_case
)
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
from ...domain.value_objects.trip_status import TripStatus
from ...domain.value_objects.access import Caller, TripPermission
from ..mappers.trip_mapper import TripMapper

# Create router
router = APIRouter(
    prefix="/api/trips",
    tags=["trips"],
    dependencies=[Depends(enrich_span_with_entity_ids)],
)
@router.post(
    "",
    response_model=TripResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new trip"
)
async def create_trip(
        request: TripCreateRequest,
        use_case: CreateTripUseCase = Depends(get_create_trip_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Create a new trip

    The owner of the trip is automatically set to the authenticated user.

    Args:
        request: Trip creation request
        use_case: Create trip use case (injected)
        caller: The authenticated user

    Returns:
        Created trip details
    """
    try:
        trip = TripMapper.from_create_request(
            request,
            owner_id=caller.user_id,
            owner_email=caller.email,
            owner_name=caller.name,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )

    created_trip = await use_case.execute(trip)

    return TripMapper.to_response(created_trip, caller)


@router.get(
    "",
    response_model=TripListResponse,
    summary="Get all trips"
)
async def get_all_trips(
        use_case: GetAllTripsUseCase = Depends(get_get_all_trips_use_case),
        caller: Caller = Depends(get_caller)
) -> TripListResponse:
    """
    Get the trips the authenticated user owns or is a Traveler on.

    Args:
        use_case: Get all trips use case (injected)
        caller: The authenticated user

    Returns:
        The user's own trips and the ones shared with them
    """
    trips = await use_case.execute(caller)

    return TripListResponse(
        trips=[TripMapper.to_response(trip, caller) for trip in trips],
        total=len(trips)
    )


@router.get(
    "/{trip_id}",
    response_model=TripResponse,
    summary="Get trip by ID"
)
async def get_trip(
        trip_id: str,
        use_case: GetTripUseCase = Depends(get_get_trip_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Get a trip by ID. The trip owner and its Travelers may see it.

    Args:
        trip_id: Trip identifier
        use_case: Get trip use case (injected)
        caller: The authenticated user

    Returns:
        Trip details
    """
    trip = await use_case.execute(trip_id, caller=caller)
    return TripMapper.to_response(trip, caller)


@router.put(
    "/{trip_id}",
    response_model=TripResponse,
    summary="Update trip"
)
async def update_trip(
        trip_id: str,
        request: TripUpdateRequest,
        use_case: UpdateTripUseCase = Depends(get_update_trip_use_case),
        get_use_case: GetTripUseCase = Depends(get_get_trip_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Update an existing trip. The trip owner and Editors may do so.

    Args:
        trip_id: Trip identifier
        request: Trip update request
        use_case: Update trip use case (injected)
        get_use_case: Get trip use case (injected)
        caller: The authenticated user

    Returns:
        Updated trip details
    """
    # Refuse anyone who may not edit before changing the loaded trip
    existing_trip = await get_use_case.execute(
        trip_id, caller=caller, permission=TripPermission.EDIT
    )

    # Apply changes from request onto a copy of the existing entity
    try:
        updated_trip = TripMapper.update_from_request(existing_trip, request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )

    result = await use_case.execute(trip_id, updated_trip, caller=caller)

    return TripMapper.to_response(result, caller)


@router.post(
    "/{trip_id}/flights",
    response_model=TripResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a flight to an existing trip"
)
async def add_flight(
        trip_id: str,
        request: FlightCreateRequest,
        use_case: AddFlightUseCase = Depends(get_add_flight_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Add a single flight to a trip. The trip owner and Editors may do so. New
    flights always start as pending; status changes go through the
    flight status endpoint.
    """
    try:
        flight = TripMapper._flight_from_request(request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    flight.status = "pending"
    result = await use_case.execute(trip_id, flight, caller=caller)
    return TripMapper.to_response(result, caller)


@router.put(
    "/{trip_id}/flights/{flight_id}",
    response_model=TripResponse,
    summary="Update a single flight"
)
async def update_flight(
        trip_id: str,
        flight_id: str,
        request: FlightUpdateRequest,
        use_case: UpdateFlightUseCase = Depends(get_update_flight_use_case),
        get_use_case: GetTripUseCase = Depends(get_get_trip_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Update a single flight within a trip by its stable ID. The trip owner and
    Editors may do so. Other flights and collections are left untouched.
    """
    trip = await get_use_case.execute(
        trip_id, caller=caller, permission=TripPermission.EDIT
    )
    flight = next((f for f in trip.flights if f.id == flight_id), None)
    if flight is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Flight {flight_id} not found"
        )

    try:
        updated_flight = TripMapper.apply_flight_update(flight, request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    result = await use_case.execute(trip_id, updated_flight, caller=caller)
    return TripMapper.to_response(result, caller)


@router.patch(
    "/{trip_id}/flights/{flight_id}/status",
    response_model=TripResponse,
    summary="Update a flight's status"
)
async def update_flight_status(
        trip_id: str,
        flight_id: str,
        request: ChildStatusUpdateRequest,
        use_case: UpdateFlightStatusUseCase = Depends(get_update_flight_status_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Update the status of a flight within a trip. The trip owner and Editors may do so.

    Args:
        trip_id: Trip identifier
        flight_id: Flight identifier within the trip
        request: New status
        use_case: Update flight status use case (injected)
        caller: The authenticated user

    Returns:
        The updated full trip
    """
    trip = await use_case.execute(trip_id, flight_id, request.status, caller=caller)
    return TripMapper.to_response(trip, caller)


@router.post(
    "/{trip_id}/accommodations",
    response_model=TripResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add an accommodation to an existing trip"
)
async def add_accommodation(
        trip_id: str,
        request: AccommodationCreateRequest,
        use_case: AddAccommodationUseCase = Depends(get_add_accommodation_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Add a single accommodation to a trip. The trip owner and Editors may do so.
    New accommodations always start as pending; status changes go through
    the accommodation status endpoint.
    """
    try:
        accommodation = TripMapper._accommodation_from_request(request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    accommodation.status = "pending"
    result = await use_case.execute(trip_id, accommodation, caller=caller)
    return TripMapper.to_response(result, caller)


@router.put(
    "/{trip_id}/budget",
    response_model=TripResponse,
    summary="Edit the budget of an existing trip"
)
async def update_budget(
        trip_id: str,
        request: BudgetUpdateRequest,
        use_case: UpdateBudgetUseCase = Depends(get_update_budget_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Replace the Budget total and Budget categories of a trip. The trip owner and
    Editors may do so. Spent is always re-derived from committed children.
    """
    total, categories = TripMapper.budget_update_from_request(request)
    try:
        result = await use_case.execute(trip_id, total, categories, caller=caller)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    return TripMapper.to_response(result, caller)


@router.patch(
    "/{trip_id}/accommodations/{accommodation_id}/status",
    response_model=TripResponse,
    summary="Update an accommodation's status"
)
async def update_accommodation_status(
        trip_id: str,
        accommodation_id: str,
        request: ChildStatusUpdateRequest,
        use_case: UpdateAccommodationStatusUseCase = Depends(get_update_accommodation_status_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Update the status of an accommodation within a trip. The trip owner and Editors may do so.
    """
    trip = await use_case.execute(trip_id, accommodation_id, request.status, caller=caller)
    return TripMapper.to_response(trip, caller)


@router.post(
    "/{trip_id}/activities",
    response_model=TripResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add an activity to an existing trip"
)
async def add_activity(
        trip_id: str,
        request: ActivityCreateRequest,
        use_case: AddActivityUseCase = Depends(get_add_activity_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Add a single activity to a trip. The trip owner and Editors may do so. New
    activities always start as pending; booking goes through the activity
    status endpoint.
    """
    try:
        activity = TripMapper._activity_from_request(request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    activity.status = "pending"
    result = await use_case.execute(trip_id, activity, caller=caller)
    return TripMapper.to_response(result, caller)


@router.patch(
    "/{trip_id}/activities/{activity_id}/status",
    response_model=TripResponse,
    summary="Update an activity's status"
)
async def update_activity_status(
        trip_id: str,
        activity_id: str,
        request: ChildStatusUpdateRequest,
        use_case: UpdateActivityStatusUseCase = Depends(get_update_activity_status_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Update the status of an activity within a trip. The trip owner and Editors may do so.
    """
    trip = await use_case.execute(trip_id, activity_id, request.status, caller=caller)
    return TripMapper.to_response(trip, caller)


@router.post(
    "/{trip_id}/travelers",
    response_model=TripResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a Traveler to an existing trip"
)
async def add_traveler(
        trip_id: str,
        request: TravelerCreateRequest,
        use_case: AddTravelerUseCase = Depends(get_add_traveler_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Add a single Traveler to a trip. Only the trip owner may do so.
    """
    try:
        result = await use_case.execute(
            trip_id,
            TripMapper._traveler_from_request(request),
            caller=caller,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    return TripMapper.to_response(result, caller)


@router.put(
    "/{trip_id}/travelers/{traveler_id}",
    response_model=TripResponse,
    summary="Update a single Traveler"
)
async def update_traveler(
        trip_id: str,
        traveler_id: str,
        request: TravelerCreateRequest,
        use_case: UpdateTravelerUseCase = Depends(get_update_traveler_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Replace a Traveler's name, email and role, keeping its id. Owner only.
    """
    try:
        result = await use_case.execute(
            trip_id,
            TripMapper._traveler_from_request(request, traveler_id=traveler_id),
            caller=caller,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e)
        )
    return TripMapper.to_response(result, caller)


@router.delete(
    "/{trip_id}/travelers/{traveler_id}",
    response_model=TripResponse,
    summary="Remove a Traveler"
)
async def remove_traveler(
        trip_id: str,
        traveler_id: str,
        use_case: RemoveTravelerUseCase = Depends(get_remove_traveler_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Remove a Traveler from a trip. Owner only.
    """
    result = await use_case.execute(trip_id, traveler_id, caller=caller)
    return TripMapper.to_response(result, caller)


@router.delete(
    "/{trip_id}",
    response_model=MessageResponse,
    summary="Delete trip"
)
async def delete_trip(
        trip_id: str,
        use_case: DeleteTripUseCase = Depends(get_delete_trip_use_case),
        caller: Caller = Depends(get_caller)
) -> MessageResponse:
    """
    Delete a trip. Only the owner can delete their trip.

    Args:
        trip_id: Trip identifier
        use_case: Delete trip use case (injected)
        caller: The authenticated user

    Returns:
        Success message
    """
    await use_case.execute(trip_id, caller=caller)

    return MessageResponse(
        message=f"Trip {trip_id} deleted successfully"
    )


@router.patch(
    "/{trip_id}/status",
    response_model=TripResponse,
    summary="Update trip status"
)
async def update_trip_status(
        trip_id: str,
        request: UpdateTripStatusRequest,
        use_case: UpdateTripUseCase = Depends(get_update_trip_use_case),
        caller: Caller = Depends(get_caller)
) -> TripResponse:
    """
    Update the status of a trip. The trip owner and Editors may do so.

    Args:
        trip_id: Trip identifier
        request: Update trip status request
        use_case: Update trip use case (injected)
        caller: The authenticated user

    Returns:
        Updated trip details

    Raises:
        HTTPException: 404 if trip not found or the caller has no role on it
        PermissionDenied: 403 if the caller may only view the trip
    """
    try:
        new_status = TripStatus.from_string(request.status)
        updated_trip = await use_case.update_status(trip_id, caller, new_status)
        return TripMapper.to_response(updated_trip, caller)
    except EntityNotFound as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
