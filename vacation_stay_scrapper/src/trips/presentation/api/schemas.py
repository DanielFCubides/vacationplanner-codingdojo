"""
Trip API Schemas

Pydantic models for FastAPI request/response validation.
Matches frontend Models.ts interfaces exactly.
"""
from pydantic import BaseModel, Field, StringConstraints, model_validator
from datetime import date, datetime
from typing import Annotated, List, Optional, Literal

TripStatusType = Literal["planning", "confirmed", "in_progress", "completed", "cancelled"]


# ============================================================================
# REQUEST SCHEMAS FOR NESTED OBJECTS
# ============================================================================

class TravelerCreateRequest(BaseModel):
    """Request schema for creating a traveler"""
    name: str = Field(..., min_length=1)
    # Trimmed before the format check, which allows no spaces. Matches the
    # frontend's EMAIL_PATTERN.
    email: Annotated[str, StringConstraints(
        strip_whitespace=True, pattern=r'^[^@\s]+@[^@\s]+\.[^@\s]+$'
    )] = Field(..., examples=["user@example.com"])
    # A descriptive label that grants no access; "owner" cannot be assigned.
    role: Literal["editor", "viewer"] = "viewer"
    avatar: Optional[str] = None
    
    class Config:
        populate_by_name = True


class FlightLocationRequest(BaseModel):
    """Request schema for flight location (departure/arrival)"""
    airport: str = Field(..., min_length=3, max_length=3)  # IATA code
    city: str = Field(..., min_length=1)
    time: datetime


class FlightCreateRequest(BaseModel):
    """Request schema for creating a flight"""
    airline: str = Field(..., min_length=1)
    flight_number: str = Field(..., min_length=1, alias="flightNumber")
    departure: FlightLocationRequest
    arrival: FlightLocationRequest
    duration: str = Field(..., min_length=1)  # e.g., "2h 30m"
    stops: int = Field(0, ge=0)
    price: float = Field(..., ge=0)
    cabin_class: str = Field("Economy", alias="cabinClass")
    status: Literal["confirmed", "pending", "cancelled"] = "pending"
    
    class Config:
        populate_by_name = True


class FlightUpdateRequest(BaseModel):
    """Request schema for updating a single flight (all fields optional)"""
    airline: Optional[str] = Field(None, min_length=1)
    flight_number: Optional[str] = Field(None, min_length=1, alias="flightNumber")
    departure: Optional[FlightLocationRequest] = None
    arrival: Optional[FlightLocationRequest] = None
    duration: Optional[str] = Field(None, min_length=1)
    stops: Optional[int] = Field(None, ge=0)
    price: Optional[float] = Field(None, ge=0)
    cabin_class: Optional[str] = Field(None, alias="cabinClass")
    status: Optional[Literal["confirmed", "pending", "cancelled"]] = None

    class Config:
        populate_by_name = True


class AccommodationCreateRequest(BaseModel):
    """Request schema for creating an accommodation"""
    name: str = Field(..., min_length=1)
    type: Literal["hotel", "airbnb", "hostel", "resort"]
    image: Optional[str] = None
    check_in: date = Field(..., alias="checkIn")
    check_out: date = Field(..., alias="checkOut")
    price_per_night: float = Field(..., gt=0, alias="pricePerNight")
    total_price: float = Field(..., gt=0, alias="totalPrice")
    rating: Optional[float] = Field(None, ge=0, le=5)
    amenities: List[str] = Field(default_factory=list)
    status: Literal["confirmed", "pending", "cancelled"] = "pending"
    
    class Config:
        populate_by_name = True


class ActivityCreateRequest(BaseModel):
    """Request schema for creating an activity"""
    name: str = Field(..., min_length=1)
    date: date
    cost: float = Field(..., ge=0)
    status: Literal["booked", "pending", "cancelled"] = "pending"
    category: str = Field(..., min_length=1)
    description: Optional[str] = None


class BudgetCategoryRequest(BaseModel):
    """Request schema for budget category"""
    category: str = Field(..., min_length=1)
    planned: float = Field(..., ge=0)
    spent: float = Field(0, ge=0)


class BudgetRequest(BaseModel):
    """Request schema for budget"""
    total: float = Field(..., ge=0)
    spent: float = Field(0, ge=0)
    categories: List[BudgetCategoryRequest] = Field(default_factory=list)


class BudgetUpdateRequest(BaseModel):
    """Request schema for editing a trip's budget (Spent is always derived)"""
    total: float = Field(..., ge=0)
    categories: List[BudgetCategoryRequest] = Field(default_factory=list)


# ============================================================================
# RESPONSE SCHEMAS (Nested structures)
# ============================================================================

class AirportResponse(BaseModel):
    """Airport response matching frontend"""
    airport: str  # IATA code
    city: str


class FlightLocationResponse(BaseModel):
    """Flight departure/arrival location"""
    airport: str  # IATA code
    city: str
    time: datetime


class BudgetCategoryResponse(BaseModel):
    """Budget category response"""
    category: str
    planned: float
    spent: float


class BudgetResponse(BaseModel):
    """Budget response matching frontend structure"""
    total: float
    spent: float
    categories: List[BudgetCategoryResponse] = []


class TravelerResponse(BaseModel):
    """Traveler response matching frontend"""
    id: str
    name: str
    email: str
    role: Literal["owner", "editor", "viewer"]
    avatar: str


class FlightResponse(BaseModel):
    """Flight response matching frontend exactly"""
    id: str
    airline: str
    flight_number: str = Field(alias="flightNumber")
    departure: FlightLocationResponse
    arrival: FlightLocationResponse
    duration: str
    stops: int
    price: float
    cabin_class: str = Field(alias="cabinClass")
    status: Literal["confirmed", "pending", "cancelled"]
    
    class Config:
        populate_by_name = True


class AccommodationResponse(BaseModel):
    """Accommodation response matching frontend"""
    id: str
    name: str
    type: Literal["hotel", "airbnb", "hostel", "resort"]
    image: str
    check_in: date = Field(alias="checkIn")
    check_out: date = Field(alias="checkOut")
    price_per_night: float = Field(alias="pricePerNight")
    total_price: float = Field(alias="totalPrice")
    rating: Optional[float] = None
    amenities: List[str]
    status: Literal["confirmed", "pending", "cancelled"]
    
    class Config:
        populate_by_name = True


class ActivityResponse(BaseModel):
    """Activity response matching frontend"""
    id: str
    name: str
    date: date
    cost: float
    status: Literal["booked", "pending", "cancelled"]
    category: str
    description: str


class TripOwnerResponse(BaseModel):
    """How the Trip owner is shown; either may be unknown on older trips"""
    name: Optional[str] = None
    email: Optional[str] = None


class TripResponse(BaseModel):
    """Trip response matching frontend Trip interface exactly"""
    id: str
    access: Literal["owner", "editor", "viewer"]  # the caller's role
    owner: TripOwnerResponse
    name: str
    destination: str
    start_date: date = Field(alias="startDate")
    end_date: date = Field(alias="endDate")
    status: TripStatusType
    travelers: List[TravelerResponse] = []
    flights: List[FlightResponse] = []
    accommodations: List[AccommodationResponse] = []
    activities: List[ActivityResponse] = []
    budget: BudgetResponse

    class Config:
        populate_by_name = True


# ============================================================================
# MAIN REQUEST SCHEMAS
# ============================================================================

class TripCreateRequest(BaseModel):
    """
    Request schema for creating a trip with all nested objects

    Now supports creating a complete trip with flights, accommodations,
    activities, and travelers in a single request.
    """
    # Basic trip info
    name: str = Field(..., min_length=1, max_length=200)
    destination: str = Field(..., min_length=1, max_length=200)
    start_date: date = Field(alias="startDate")
    end_date: date = Field(alias="endDate")
    status: Optional[TripStatusType] = "planning"

    # Nested objects (optional, defaults to empty lists)
    travelers: Optional[List[TravelerCreateRequest]] = Field(default_factory=list)
    flights: Optional[List[FlightCreateRequest]] = Field(default_factory=list)
    accommodations: Optional[List[AccommodationCreateRequest]] = Field(default_factory=list)
    activities: Optional[List[ActivityCreateRequest]] = Field(default_factory=list)
    budget: Optional[BudgetRequest] = None

    class Config:
        populate_by_name = True


class ChildStatusUpdateRequest(BaseModel):
    """
    Request schema for updating a trip child's status (flight, accommodation,
    or activity).

    The allowed value set differs per child type (e.g. activities use
    ``booked`` instead of ``confirmed``), so the value is validated in the
    domain transition validator rather than constrained here — that keeps the
    422 message consistent with the state machine.
    """
    status: str = Field(..., min_length=1)


class TripUpdateRequest(BaseModel):
    """Request schema for updating a trip"""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    destination: Optional[str] = None
    start_date: Optional[date] = Field(None, alias="startDate")
    end_date: Optional[date] = Field(None, alias="endDate")
    status: Optional[TripStatusType] = None

    # Nested objects for update (optional). Travelers aren't among them: the
    # Team decides who can open a Trip, so it changes only through the
    # Traveler routes.
    flights: Optional[List[FlightCreateRequest]] = None
    accommodations: Optional[List[AccommodationCreateRequest]] = None
    activities: Optional[List[ActivityCreateRequest]] = None
    budget: Optional[BudgetRequest] = None

    class Config:
        populate_by_name = True

    @model_validator(mode="before")
    @classmethod
    def refuse_travelers(cls, data):
        """Fail loudly rather than silently ignoring a Team change."""
        if isinstance(data, dict) and "travelers" in data:
            raise ValueError(
                "Travelers can't be changed through a Trip update; use the Traveler routes"
            )
        return data


class UpdateTripStatusRequest(BaseModel):
    """Request schema for updating a trip's status"""
    status: TripStatusType = Field(..., description="New status for the trip")

    class Config:
        populate_by_name = True


# ============================================================================
# LIST RESPONSES
# ============================================================================

class TripListResponse(BaseModel):
    """Response schema for trip list"""
    trips: List[TripResponse]
    total: int


class MessageResponse(BaseModel):
    """Generic message response"""
    message: str
    details: Optional[dict] = None
