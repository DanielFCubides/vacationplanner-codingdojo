"""
Trip Aggregate Root

Main entity representing a complete trip with all its components.
Matches frontend Trip model in Models.ts
"""
from dataclasses import dataclass, field, replace
from datetime import date
from typing import List, Optional

from ..value_objects.trip_status import TripStatus
from ..value_objects.access import Caller, TripRole
from ..value_objects.budget import Budget, BudgetCategory
from ..value_objects.money import Money
from ..services.child_status_transition import (
    FlightStatusTransitionValidator,
    AccommodationStatusTransitionValidator,
    ActivityStatusTransitionValidator,
)
from .flight import Flight
from .traveler import Traveler
from .activity import Activity
from .accommodation import Accommodation
from ....shared.domain.exceptions import ChildNotFound


@dataclass
class Trip:
    """
    Trip aggregate root
    
    Central entity that encapsulates all trip-related data and behavior.
    Matches the frontend Trip interface for seamless integration.
    """
    # Core properties
    id: Optional[int]
    owner_id: str
    name: str
    destination: str
    start_date: date
    end_date: date
    status: TripStatus
    
    # Collections (match frontend model exactly)
    travelers: List[Traveler] = field(default_factory=list)
    flights: List[Flight] = field(default_factory=list)
    accommodations: List[Accommodation] = field(default_factory=list)
    activities: List[Activity] = field(default_factory=list)
    
    # Budget (match frontend budget structure)
    budget: Optional[Budget] = None
    
    # How the Trip owner is shown to Travelers. Unknown for trips saved before
    # these were stored, until the owner lists their trips.
    owner_name: Optional[str] = None
    owner_email: Optional[str] = None

    # Metadata
    created_at: Optional[date] = None
    updated_at: Optional[date] = None
    
    def __post_init__(self):
        self.validate()

    def validate(self):
        """
        Check the rules every stored trip must meet to be loaded again.

        Raises:
            ValueError: a required field is blank or the dates are reversed
        """
        if not self.owner_id or not self.owner_id.strip():
            raise ValueError("Trip owner_id cannot be empty")
        if not self.name or not self.name.strip():
            raise ValueError("Trip name cannot be empty")
        if not self.destination or not self.destination.strip():
            raise ValueError("Destination cannot be empty")
        if self.start_date > self.end_date:
            raise ValueError("End date must be after start date")
    
    @property
    def duration_days(self) -> int:
        """Calculate trip duration in days"""
        return (self.end_date - self.start_date).days + 1
    
    # Access

    def role_of(self, caller: Caller) -> Optional[TripRole]:
        """
        The caller's role on this trip, or None if they have no access.

        The Trip owner is matched by user id. Anyone else needs a verified
        email that equals a traveler's, ignoring capitalization. Editor applies
        only if every matching traveler is an editor, so conflicting records
        and the old "owner" label give Viewer.
        """
        if caller.user_id == self.owner_id:
            return TripRole.OWNER
        verified = (caller.verified_email or "").strip()
        if not verified:
            return None
        # lower(), not casefold(): casefold equates different addresses
        # (ß and ss), which must never grant access. lower() still turns a few
        # non-ASCII lookalikes into ASCII (the Kelvin sign into "k"), so an
        # ASCII address only ever matches another ASCII address.
        roles = {
            t.role for t in self.travelers
            if t.email.isascii() == verified.isascii()
            and t.email.lower() == verified.lower()
        }
        if not roles:
            return None
        return TripRole.EDITOR if roles == {"editor"} else TripRole.VIEWER

    # Traveler management
    
    def add_traveler(self, traveler: Traveler, owner_email: Optional[str] = None):
        """
        Add a traveler to the trip.

        Raises:
            ValueError: the email belongs to the Trip owner or to another
                traveler on this trip (ignoring case)
        """
        self._ensure_email_available(traveler.email, owner_email)
        self.travelers.append(traveler)

    def replace_traveler(self, traveler: Traveler, owner_email: Optional[str] = None):
        """
        Replace the traveler with the same id, keeping its position.

        The email rules apply only when the email changes, so travelers that
        already share an email can still be edited.

        Raises:
            ChildNotFound: if no traveler with the same id exists on this trip
            ValueError: the new email is the Trip owner's or already used
        """
        index = next(
            (i for i, t in enumerate(self.travelers) if t.id == traveler.id), None
        )
        if index is None:
            raise ChildNotFound("Traveler", traveler.id)
        if traveler.email.casefold() != self.travelers[index].email.casefold():
            self._ensure_email_available(traveler.email, owner_email)
        self.travelers[index] = traveler

    def _ensure_email_available(self, email: str, owner_email: Optional[str]):
        wanted = email.casefold()
        if owner_email and wanted == owner_email.strip().casefold():
            raise ValueError(
                f"{email} is the Trip owner's email; you are already on the Team"
            )
        if any(t.email.casefold() == wanted for t in self.travelers):
            raise ValueError(f"Traveler {email} already added")
    
    def remove_traveler(self, traveler_id: str):
        """
        Remove a traveler from the trip.

        Raises:
            ChildNotFound: if no traveler with the given id exists on this trip
        """
        remaining = [t for t in self.travelers if t.id != traveler_id]
        if len(remaining) == len(self.travelers):
            raise ChildNotFound("Traveler", traveler_id)
        self.travelers = remaining
    
    def get_owner(self) -> Optional[Traveler]:
        """Get the trip owner"""
        return next((t for t in self.travelers if t.is_owner()), None)
    
    # Flight management
    
    def add_flight(self, flight: Flight):
        """Add a flight to the trip and recalculate the budget"""
        self.flights.append(flight)
        self._recalculate_budget()
    
    def remove_flight(self, flight_id: str):
        """Remove a flight from the trip and recalculate the budget"""
        self.flights = [f for f in self.flights if f.id != flight_id]
        self._recalculate_budget()
    
    def get_confirmed_flights(self) -> List[Flight]:
        """Get all confirmed flights"""
        return [f for f in self.flights if f.status == "confirmed"]

    def replace_flight(self, flight: Flight):
        """
        Replace an existing flight with an updated instance, keeping its
        position among the trip's flights and recalculating the budget.

        Raises:
            ChildNotFound: if no flight with the same id exists on this trip
        """
        index = next(
            (i for i, f in enumerate(self.flights) if f.id == flight.id), None
        )
        if index is None:
            raise ChildNotFound("Flight", flight.id)
        self.flights[index] = flight
        self._recalculate_budget()

    def update_flight_status(self, flight_id: str, new_status: str):
        """
        Update a flight's status, enforcing the flight state machine.

        Raises:
            ChildNotFound: if no flight with the given id exists on this trip
            InvalidStatusTransition: if the move is not a legal transition
        """
        flight = next((f for f in self.flights if f.id == flight_id), None)
        if flight is None:
            raise ChildNotFound("Flight", flight_id)
        FlightStatusTransitionValidator().validate(flight.status, new_status)
        flight.status = new_status
        self._recalculate_budget()
    
    # Accommodation management
    
    def add_accommodation(self, accommodation: Accommodation):
        """Add an accommodation to the trip and recalculate the budget"""
        self.accommodations.append(accommodation)
        self._recalculate_budget()
    
    def remove_accommodation(self, accommodation_id: str):
        """Remove an accommodation from the trip and recalculate the budget"""
        self.accommodations = [
            a for a in self.accommodations if a.id != accommodation_id
        ]
        self._recalculate_budget()
    
    def get_confirmed_accommodations(self) -> List[Accommodation]:
        """Get all confirmed accommodations"""
        return [a for a in self.accommodations if a.is_confirmed()]

    def update_accommodation_status(self, accommodation_id: str, new_status: str):
        """
        Update an accommodation's status, enforcing the accommodation state machine.

        Raises:
            ChildNotFound: if no accommodation with the given id exists
            InvalidStatusTransition: if the move is not a legal transition
        """
        accommodation = next(
            (a for a in self.accommodations if a.id == accommodation_id), None
        )
        if accommodation is None:
            raise ChildNotFound("Accommodation", accommodation_id)
        AccommodationStatusTransitionValidator().validate(
            accommodation.status, new_status
        )
        accommodation.status = new_status
        self._recalculate_budget()
    
    @property
    def total_accommodation_cost(self) -> float:
        """Calculate total accommodation cost"""
        return sum(a.total_price.amount for a in self.accommodations)
    
    # Activity management
    
    def add_activity(self, activity: Activity):
        """Add an activity to the trip and recalculate the budget"""
        self.activities.append(activity)
        self._recalculate_budget()
    
    def remove_activity(self, activity_id: str):
        """Remove an activity from the trip and recalculate the budget"""
        self.activities = [a for a in self.activities if a.id != activity_id]
        self._recalculate_budget()
    
    def get_booked_activities(self) -> List[Activity]:
        """Get all booked activities"""
        return [a for a in self.activities if a.is_booked()]

    def update_activity_status(self, activity_id: str, new_status: str):
        """
        Update an activity's status, enforcing the activity state machine.

        Raises:
            ChildNotFound: if no activity with the given id exists
            InvalidStatusTransition: if the move is not a legal transition
        """
        activity = next(
            (a for a in self.activities if a.id == activity_id), None
        )
        if activity is None:
            raise ChildNotFound("Activity", activity_id)
        ActivityStatusTransitionValidator().validate(activity.status, new_status)
        activity.status = new_status
        self._recalculate_budget()
    
    # Budget management
    
    def set_budget(self, budget: Budget):
        """Set the trip budget"""
        self.budget = budget

    def update_budget(self, total: Money, categories: List[BudgetCategory]):
        """
        Replace the Budget total and Budget categories set by the traveler.

        Category names are trimmed and must be non-empty and unique
        (ignoring case). Spent is always re-derived from committed
        children, never taken from the caller.

        Raises:
            ValueError: blank or duplicate category name
        """
        cleaned = []
        seen = set()
        for cat in categories:
            name = cat.category.strip()
            if not name:
                raise ValueError("Budget category name cannot be blank")
            if name.lower() in seen:
                raise ValueError(f"Duplicate budget category: {name}")
            seen.add(name.lower())
            cleaned.append(replace(cat, category=name))

        self.budget = Budget(
            total=total, spent=Money.zero(total.currency), categories=cleaned
        )
        self._recalculate_budget()

    def recalculate_spent(self):
        """Re-derive Spent from committed children (e.g. after a bulk update)."""
        self._recalculate_budget()

    def _recalculate_budget(self):
        """
        Recompute budget.spent from the current child statuses.

        No-op when the trip has no budget. Called after any child status
        change so that spent reflects only committed children (ADR-003).
        """
        if self.budget is not None:
            self.budget = self.budget.recalculate_spent(
                self.flights, self.accommodations, self.activities
            )
    
    @property
    def total_spent(self) -> float:
        """Calculate total amount spent"""
        if self.budget:
            return self.budget.spent.amount
        return 0.0
    
    @property
    def is_over_budget(self) -> bool:
        """Check if trip is over budget"""
        if not self.budget:
            return False
        return self.budget.is_over_budget
    
    # Status checks
    
    def is_confirmed(self) -> bool:
        """Check if trip is confirmed"""
        return self.status == TripStatus.CONFIRMED
    
    def is_planning(self) -> bool:
        """Check if trip is in planning stage"""
        return self.status == TripStatus.PLANNING
    
    def is_completed(self) -> bool:
        """Check if trip is completed"""
        return self.status == TripStatus.COMPLETED
    
    # Summary methods
    
    @property
    def summary(self) -> dict:
        """Get trip summary"""
        return {
            "name": self.name,
            "destination": self.destination,
            "duration": self.duration_days,
            "travelers": len(self.travelers),
            "flights": len(self.flights),
            "accommodations": len(self.accommodations),
            "activities": len(self.activities),
            "status": self.status.value,
            "budget_spent": self.total_spent if self.budget else 0
        }
    
    def __str__(self) -> str:
        return f"{self.name} to {self.destination} ({self.start_date} - {self.end_date})"
