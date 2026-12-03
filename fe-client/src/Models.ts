// What the logged-in user may do with a Trip.
export type TripAccess = 'owner' | 'editor' | 'viewer';

// How the Trip owner is shown. Older Trips lack it until their owner signs in.
export interface TripOwner {
    name: string | null;
    email: string | null;
}

export interface Trip {
    id: string;
    access: TripAccess;
    owner: TripOwner;
    name: string;
    destination: string;
    startDate: Date;
    endDate: Date;
    status: 'planning' | 'confirmed' | 'in_progress' | 'completed' | 'cancelled';
    travelers: Traveler[];
    flights: Flight[];
    accommodations: Accommodation[];
    activities: Activity[];
    budget: {
        total: number;
        spent: number;
        categories: BudgetCategory[];
    };
}

export interface Traveler {
    id: string;
    name: string;
    email: string;
    role: 'owner' | 'editor' | 'viewer';
    avatar: string;
}

// A Traveler's role decides what they may do with the Trip: a viewer reads it,
// an editor also changes the plan. ('owner' only appears on older saved
// Travelers, who get viewer access.)
export type TravelerRole = 'editor' | 'viewer';

// What the Trip owner enters for a Traveler; the server assigns id and initials.
export type TravelerInput = {
    name: string;
    email: string;
    role: TravelerRole;
};

export interface FlightFormData {
    airline: string;
    flightNumber: string;
    departureAirport: string;
    departureTime: string;
    arrivalAirport: string;
    arrivalTime: string;
}

export interface Flight {
    id: string;
    airline: string;
    flightNumber: string;
    departure: {
        airport: string;
        city: string;
        time: Date;
    };
    arrival: {
        airport: string;
        city: string;
        time: Date;
    };
    duration: string;
    stops: number;
    price: number;
    cabinClass: string;
    status: 'confirmed' | 'pending' | 'cancelled';
}

type FlightLocationInput = { airport: string; city: string; time: string };

// Flight data sent to the backend: ISO string times; id and status are
// owned by the backend (new flights always start pending).
export type FlightInput = Omit<Flight, 'id' | 'status' | 'departure' | 'arrival'> & {
    departure: FlightLocationInput;
    arrival: FlightLocationInput;
};

// A value of an imported Flight that the user should check.
export type ImportedFlightField =
    | 'airline' | 'flightNumber'
    | 'departure.airport' | 'departure.city' | 'departure.time'
    | 'arrival.airport' | 'arrival.city' | 'arrival.time'
    | 'duration' | 'stops' | 'price' | 'cabinClass';

// time is the local time as printed, YYYY-MM-DDTHH:MM.
type ImportedEndpoint = { airport: string | null; city: string | null; time: string | null };

// A Flight read from a booking file, not yet saved. null: the file doesn't say.
export interface ImportedFlight {
    airline: string | null;
    flightNumber: string | null;
    departure: ImportedEndpoint;
    arrival: ImportedEndpoint;
    duration: string | null;
    stops: number | null;
    price: number | null;  // USD
    originalPrice: { amount: number; currency: string } | null;  // in another currency
    cabinClass: string | null;
    doubtfulFields: ImportedFlightField[];
}

// The file import service's job for one uploaded file.
export interface FileImport {
    id: string;
    status: 'pending' | 'ready' | 'failed';
    flights: ImportedFlight[];
    error: string | null;
}

export interface Accommodation {
    id: string;
    name: string;
    type: 'hotel' | 'airbnb' | 'hostel' | 'resort';
    image: string;
    checkIn: Date;
    checkOut: Date;
    pricePerNight: number;
    totalPrice: number;
    rating: number | null;
    amenities: string[];
    status: 'confirmed' | 'pending' | 'cancelled';
}

// Accommodation payload sent when adding; the server assigns id and status.
export type AccommodationInput = Omit<Accommodation, 'id' | 'status' | 'image' | 'checkIn' | 'checkOut'> & {
    checkIn: string;  // YYYY-MM-DD
    checkOut: string; // YYYY-MM-DD
};

export interface Activity {
    id: string;
    name: string;
    date: Date;
    cost: number;
    status: 'booked' | 'pending' | 'cancelled';
    category: string;
    description: string;
}

// Activity payload sent when adding; the server assigns id and status.
export type ActivityInput = Omit<Activity, 'id' | 'status' | 'date'> & {
    date: string; // YYYY-MM-DD
};

export interface BudgetCategory {
    category: string;
    planned: number;
    spent: number;
}

// What the traveler edits on the Budget tab; Spent is always derived.
export type BudgetInput = {
    total: number;
    categories: BudgetCategory[];
};