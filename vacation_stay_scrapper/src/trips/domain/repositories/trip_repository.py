"""
Trip Repository Interface

Defines the contract for trip persistence operations.
"""
from abc import ABC, abstractmethod
from typing import List, Optional

from ..entities.trip import Trip


class ITripRepository(ABC):
    """
    Trip repository interface
    
    Defines operations for persisting and retrieving trips.
    This is a port in the hexagonal architecture.
    """
    
    @abstractmethod
    async def save(self, trip: Trip) -> Trip:
        """
        Save a trip
        
        Args:
            trip: Trip to save
            
        Returns:
            Saved trip
        """
        pass
    
    @abstractmethod
    async def find_by_id(self, trip_id: int) -> Optional[Trip]:
        """
        Find trip by ID
        
        Args:
            trip_id: Trip identifier
            
        Returns:
            Trip if found, None otherwise
        """
        pass
    
    @abstractmethod
    async def find_by_owner(self, trip_id: int, owner_id: str) -> Optional[Trip]:
        """
        Find a trip by ID scoped to a specific owner.

        Args:
            trip_id: Trip identifier
            owner_id: Owner user ID

        Returns:
            Trip if found and owned by the given user, None otherwise
        """
        pass

    @abstractmethod
    async def find_all_by_owner(self, owner_id: str) -> List[Trip]:
        """
        Get all trips belonging to a specific owner.

        Args:
            owner_id: Owner user ID

        Returns:
            List of trips owned by the user
        """
        pass
    
    @abstractmethod
    async def find_all_accessible(
        self, user_id: str, verified_email: Optional[str]
    ) -> List[Trip]:
        """
        Get the trips a user owns or is a Traveler on.

        This only narrows the candidates: callers still apply
        Trip.role_of to decide who may see each one.

        Args:
            user_id: The user's ID, matched against trip owners
            verified_email: Matched against Traveler emails, ignoring case and
                surrounding spaces; None matches no Traveler

        Returns:
            Candidate trips
        """
        pass

    @abstractmethod
    async def update_owner_profile(
        self, owner_id: str, name: Optional[str], email: Optional[str]
    ) -> None:
        """
        Store how an owner is shown on all of their trips.

        Args:
            owner_id: Owner user ID
            name: New name; None keeps what is stored
            email: New email; None keeps what is stored
        """
        pass

    @abstractmethod
    async def delete(self, trip_id: int) -> bool:
        """
        Delete a trip
        
        Args:
            trip_id: Trip identifier
            
        Returns:
            True if deleted, False if not found
        """
        pass
    
    @abstractmethod
    async def exists(self, trip_id: int) -> bool:
        """
        Check if trip exists

        Args:
            trip_id: Trip identifier

        Returns:
            True if exists, False otherwise
        """
        pass

    @abstractmethod
    async def update_status(self, trip_id: int, status: str) -> bool:
        """
        Update the status of a trip

        Args:
            trip_id: Trip identifier
            status: New status value

        Returns:
            True if updated, False if not found
        """
        pass
