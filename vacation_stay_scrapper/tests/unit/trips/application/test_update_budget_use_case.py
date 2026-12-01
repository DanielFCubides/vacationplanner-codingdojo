"""
Unit tests for UpdateBudgetUseCase.

Mock repository + real Trip aggregate, mirroring the AddFlightUseCase
tests, so the aggregate's budget rules are genuinely exercised.
"""
import asyncio
from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock

import pytest

from src.shared.domain.exceptions import EntityNotFound
from src.trips.application.use_cases.update_budget import UpdateBudgetUseCase
from src.trips.domain.entities.trip import Trip
from src.trips.domain.value_objects.budget import BudgetCategory
from src.trips.domain.value_objects.money import Money
from src.trips.domain.value_objects.trip_status import TripStatus
from src.trips.domain.value_objects.access import Caller

OWNER = Caller(user_id="user-1")


def make_trip() -> Trip:
    return Trip(
        id=1,
        owner_id="user-1",
        name="Summer Holiday",
        destination="Barcelona",
        start_date=date(2025, 7, 1),
        end_date=date(2025, 7, 8),
        status=TripStatus.PLANNING,
    )


def make_repo(**method_returns) -> AsyncMock:
    repo = AsyncMock()
    for method, return_value in method_returns.items():
        getattr(repo, method).return_value = return_value
    return repo


FOOD = BudgetCategory(
    category="Food", planned=Money.from_float(300), spent=Money.from_float(40)
)


class TestUpdateBudgetUseCase:

    def test_updates_budget_and_saves_trip(self):
        trip = make_trip()
        repo = make_repo(find_by_id=trip, save=trip)

        result = asyncio.run(
            UpdateBudgetUseCase(repo).execute("1", Money.from_float(2000), [FOOD], OWNER)
        )

        assert result.budget.total.amount == Decimal("2000")
        assert [c.category for c in result.budget.categories] == ["Food"]
        repo.save.assert_called_once_with(trip)

    def test_a_user_who_is_not_on_the_trip_is_refused(self):
        repo = make_repo(find_by_id=make_trip())

        with pytest.raises(EntityNotFound):
            asyncio.run(
                UpdateBudgetUseCase(repo).execute(
                    "1", Money.from_float(100), [], Caller(user_id="user-9")
                )
            )
        repo.save.assert_not_called()

    def test_raises_entity_not_found_when_trip_missing_or_not_owned(self):
        repo = make_repo(find_by_id=None)

        with pytest.raises(EntityNotFound):
            asyncio.run(
                UpdateBudgetUseCase(repo).execute("999", Money.from_float(100), [], OWNER)
            )
        repo.save.assert_not_called()

    def test_does_not_save_when_budget_is_invalid(self):
        trip = make_trip()
        repo = make_repo(find_by_id=trip, save=trip)

        with pytest.raises(ValueError):
            asyncio.run(
                UpdateBudgetUseCase(repo).execute(
                    "1", Money.from_float(100), [FOOD, FOOD], OWNER
                )
            )
        repo.save.assert_not_called()
