"""
Update Budget Use Case

Replaces the Budget total and Budget categories of an existing
trip. Spent is re-derived by the aggregate, never taken from the caller.
"""
from typing import List

from ..load_trip import load_trip
from ...domain.entities.trip import Trip
from ...domain.repositories.trip_repository import ITripRepository
from ...domain.value_objects.access import Caller, TripPermission
from ...domain.value_objects.budget import BudgetCategory
from ...domain.value_objects.money import Money


class UpdateBudgetUseCase:
    """Use case for editing the budget of an existing trip."""

    def __init__(self, repository: ITripRepository):
        self._repository = repository

    async def execute(
        self,
        trip_id: str,
        total: Money,
        categories: List[BudgetCategory],
        caller: Caller,
    ) -> Trip:
        """
        Set the budget of a trip the caller may edit.

        Raises:
            EntityNotFound: trip missing or the caller has no role on it
            PermissionDenied: the caller may only view the trip
            ValueError: blank or duplicate category name
        """
        trip = await load_trip(
            self._repository, trip_id, caller, TripPermission.EDIT
        )

        trip.update_budget(total, categories)

        return await self._repository.save(trip)
