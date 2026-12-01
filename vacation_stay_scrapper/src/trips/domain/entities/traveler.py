"""
Traveler Entity

Represents a person traveling on the trip.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class Traveler:
    """
    Traveler entity
    
    Represents a person participating in the trip.
    """
    id: str
    name: str
    email: str
    role: str = "viewer"  # owner, editor, viewer
    avatar: Optional[str] = None
    
    def __post_init__(self):
        """Trim and validate traveler data"""
        self.name = (self.name or "").strip()
        self.email = (self.email or "").strip()
        if not self.name:
            raise ValueError("Traveler name cannot be empty")
        if not self.email or "@" not in self.email:
            raise ValueError("Valid email is required")
        if self.role not in ["owner", "editor", "viewer"]:
            raise ValueError(f"Invalid role: {self.role}")
    
    @staticmethod
    def initials_for(name: str) -> str:
        """Initials of the first and last words of a name, e.g. "AG"."""
        words = name.split()
        picked = words if len(words) < 2 else [words[0], words[-1]]
        return "".join(word[0] for word in picked).upper()

    def is_owner(self) -> bool:
        """Check if traveler is the trip owner"""
        return self.role == "owner"
    
    def can_edit(self) -> bool:
        """Check if traveler can edit the trip"""
        return self.role in ["owner", "editor"]
    
    def __str__(self) -> str:
        return f"{self.name} ({self.email})"
