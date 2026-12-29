"""
Trip access value objects

Who is asking, what role they hold on a Trip, and what that role allows.
"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional


@dataclass(frozen=True)
class Caller:
    """
    The authenticated user making a request.

    ``verified_email`` is set only when the login confirms the email belongs to
    this user. It is the only email that may grant access to a shared Trip.
    """
    user_id: str
    name: Optional[str] = None
    email: Optional[str] = None
    verified_email: Optional[str] = None


class TripPermission(Enum):
    """What an action on a Trip needs"""

    VIEW = "view"
    EDIT = "edit"      # change the plan
    MANAGE = "manage"  # change the Team or delete the Trip


class TripRole(str, Enum):
    """The role a Caller holds on one Trip"""

    OWNER = "owner"
    EDITOR = "editor"
    VIEWER = "viewer"

    def allows(self, permission: TripPermission) -> bool:
        return permission in _ALLOWED[self]


_ALLOWED = {
    TripRole.OWNER: frozenset(TripPermission),
    TripRole.EDITOR: frozenset({TripPermission.VIEW, TripPermission.EDIT}),
    TripRole.VIEWER: frozenset({TripPermission.VIEW}),
}
