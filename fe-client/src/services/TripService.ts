import { Trip, FlightInput, AccommodationInput, ActivityInput, BudgetInput, TravelerInput } from "../Models";
import { initialsFor } from "../utils/team.ts";
import { FEATURE_FLAGS } from "../config/featureFlags";
import { BACKEND_URL } from "../config/constants.js";

// ============================================
// INTERFACE - Contract for trip operations
// ============================================

export interface ITripService {
    serviceName?: string;
    getAllTrips(): Promise<Trip[]>;

    getTripById(id: string): Promise<Trip | null>;

    createTrip(trip: Partial<Trip>): Promise<Trip>;

    updateTrip(id: string, updates: Partial<Trip>): Promise<Trip>;

    updateTripStatus(id: string, status: string): Promise<Trip>;

    deleteTrip(id: string): Promise<boolean>;

    updateFlightStatus(tripId: string, flightId: string, status: string): Promise<Trip>;

    updateFlight(tripId: string, flightId: string, updates: FlightInput): Promise<Trip>;

    addFlight(tripId: string, flight: FlightInput): Promise<Trip>;

    addAccommodation(tripId: string, accommodation: AccommodationInput): Promise<Trip>;

    addActivity(tripId: string, activity: ActivityInput): Promise<Trip>;

    updateBudget(tripId: string, budget: BudgetInput): Promise<Trip>;

    addTraveler(tripId: string, traveler: TravelerInput): Promise<Trip>;

    updateTraveler(tripId: string, travelerId: string, traveler: TravelerInput): Promise<Trip>;

    removeTraveler(tripId: string, travelerId: string): Promise<Trip>;

    updateAccommodationStatus(tripId: string, accommodationId: string, status: string): Promise<Trip>;

    updateActivityStatus(tripId: string, activityId: string, status: string): Promise<Trip>;
}

// ============================================
// SIMPLE IN-MEMORY IMPLEMENTATION
// ============================================

class SimpleTripService implements ITripService {
    public readonly serviceName = "trips";
    private trips: Trip[] = [];

    /**
     * Get all trips
     */
    async getAllTrips(): Promise<Trip[]> {
        await this.delay(300);
        return [...this.trips]; // Return copy to prevent direct mutation
    }

    /**
     * Get trip by ID
     */
    async getTripById(id: string): Promise<Trip | null> {
        await this.delay(200);
        const trip = this.trips.find(t => t.id === id);
        return trip || null;
    }

    /**
     * Create new trip
     */
    async createTrip(tripData: Partial<Trip>): Promise<Trip> {
        await this.delay(400);

        // Generate ID if not provided
        const newId = tripData.id || `trip_${Date.now()}`;

        // Create full trip object with defaults
        const newTrip: Trip = {
            id: newId,
            // Mock Trips belong to whoever is using them.
            access: 'owner',
            owner: {name: null, email: null},
            name: tripData.name || 'Untitled Trip',
            destination: tripData.destination || 'TBD',
            startDate: tripData.startDate || new Date(),
            endDate: tripData.endDate || new Date(),
            status: tripData.status || 'planning',
            travelers: tripData.travelers || [],
            flights: tripData.flights || [],
            accommodations: tripData.accommodations || [],
            activities: tripData.activities || [],
            budget: tripData.budget || {
                total: 0,
                spent: 0,
                categories: [],
            },
        };

        this.trips.push(newTrip);

        console.log('✅ Trip created:', newTrip);
        console.log('📋 Total trips:', this.trips.length);

        return newTrip;
    }


    /**
     * Update existing trip
     */
    async updateTrip(id: string, updates: Partial<Trip>): Promise<Trip> {
        await this.delay(300);

        const index = this.trips.findIndex(t => t.id === id);
        if (index === -1) {
            throw new Error(`Trip with id ${id} not found`);
        }

        // Merge updates with existing trip
        const updatedTrip = {
            ...this.trips[index],
            ...updates,
            id, // Ensure ID doesn't change
        };

        this.trips[index] = updatedTrip;

        console.log('✅ Trip updated:', updatedTrip);

        return updatedTrip;
    }

    /**
     * Update trip status
     */
    async updateTripStatus(id: string, status: string): Promise<Trip> {
        await this.delay(200);

        const index = this.trips.findIndex(t => t.id === id);
        if (index === -1) {
            throw new Error(`Trip with id ${id} not found`);
        }

        // Update status
        const updatedTrip = {
            ...this.trips[index],
            status: status as Trip['status'],
        };

        this.trips[index] = updatedTrip;

        console.log('✅ Trip status updated:', updatedTrip);

        return updatedTrip;
    }

    /**
     * Delete trip
     */
    async deleteTrip(id: string): Promise<boolean> {
        await this.delay(200);

        const index = this.trips.findIndex(t => t.id === id);
        if (index === -1) {
            return false;
        }

        this.trips.splice(index, 1);

        console.log('🗑️ Trip deleted:', id);
        console.log('📋 Remaining trips:', this.trips.length);

        return true;
    }

    async updateFlightStatus(tripId: string, flightId: string, status: string): Promise<Trip> {
        await this.delay(200);
        const trip = this.requireTrip(tripId);
        const flight = trip.flights.find(f => f.id === flightId);
        if (!flight) throw new Error('Flight not found in this trip');
        flight.status = status as Trip['flights'][number]['status'];
        return trip;
    }

    async updateFlight(tripId: string, flightId: string, updates: FlightInput): Promise<Trip> {
        await this.delay(200);
        const trip = this.requireTrip(tripId);
        const flight = trip.flights.find(f => f.id === flightId);
        if (!flight) throw new Error('Flight not found in this trip');
        Object.assign(flight, updates, { id: flightId });
        return trip;
    }

    async addFlight(tripId: string, flight: FlightInput): Promise<Trip> {
        await this.delay(200);
        const trip = this.requireTrip(tripId);
        trip.flights.push({
            ...flight,
            id: crypto.randomUUID(),
            status: 'pending',
            departure: { ...flight.departure, time: new Date(flight.departure.time) },
            arrival: { ...flight.arrival, time: new Date(flight.arrival.time) },
        });
        return trip;
    }

    async addAccommodation(tripId: string, accommodation: AccommodationInput): Promise<Trip> {
        await this.delay(200);
        const trip = this.requireTrip(tripId);
        trip.accommodations.push({
            ...accommodation,
            id: crypto.randomUUID(),
            status: 'pending',
            image: '',
            checkIn: new Date(accommodation.checkIn),
            checkOut: new Date(accommodation.checkOut),
        });
        return trip;
    }

    async updateBudget(tripId: string, budget: BudgetInput): Promise<Trip> {
        await this.delay(200);
        const trip = this.requireTrip(tripId);
        trip.budget = { ...trip.budget, total: budget.total, categories: budget.categories };
        return trip;
    }

    async updateAccommodationStatus(tripId: string, accommodationId: string, status: string): Promise<Trip> {
        await this.delay(200);
        const trip = this.requireTrip(tripId);
        const accommodation = trip.accommodations.find(a => a.id === accommodationId);
        if (!accommodation) throw new Error('Accommodation not found in this trip');
        accommodation.status = status as Trip['accommodations'][number]['status'];
        return trip;
    }

    async addActivity(tripId: string, activity: ActivityInput): Promise<Trip> {
        await this.delay(200);
        const trip = this.requireTrip(tripId);
        trip.activities.push({
            ...activity,
            id: crypto.randomUUID(),
            status: 'pending',
            date: new Date(activity.date),
        });
        return trip;
    }

    async updateActivityStatus(tripId: string, activityId: string, status: string): Promise<Trip> {
        await this.delay(200);
        const trip = this.requireTrip(tripId);
        const activity = trip.activities.find(a => a.id === activityId);
        if (!activity) throw new Error('Activity not found in this trip');
        activity.status = status as Trip['activities'][number]['status'];
        return trip;
    }

    async addTraveler(tripId: string, traveler: TravelerInput): Promise<Trip> {
        await this.delay(200);
        const trip = this.requireTrip(tripId);
        trip.travelers = [...trip.travelers, {
            ...traveler,
            id: crypto.randomUUID(),
            avatar: initialsFor(traveler.name),
        }];
        return {...trip};
    }

    async updateTraveler(tripId: string, travelerId: string, traveler: TravelerInput): Promise<Trip> {
        await this.delay(200);
        const trip = this.requireTrip(tripId);
        if (!trip.travelers.some(t => t.id === travelerId)) {
            throw new Error('Traveler not found in this trip');
        }
        trip.travelers = trip.travelers.map(t => t.id === travelerId
            ? {...traveler, id: travelerId, avatar: initialsFor(traveler.name)}
            : t);
        return {...trip};
    }

    async removeTraveler(tripId: string, travelerId: string): Promise<Trip> {
        await this.delay(200);
        const trip = this.requireTrip(tripId);
        if (!trip.travelers.some(t => t.id === travelerId)) {
            throw new Error('Traveler not found in this trip');
        }
        trip.travelers = trip.travelers.filter(t => t.id !== travelerId);
        return {...trip};
    }

    private requireTrip(tripId: string): Trip {
        const trip = this.trips.find(t => t.id === tripId);
        if (!trip) throw new Error(`Trip with id ${tripId} not found`);
        return trip;
    }

    /**
     * Simulate network delay
     */
    private delay(ms: number): Promise<void> {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
}

// ============================================
// API IMPLEMENTATION
// ============================================
class ApiTripService implements ITripService {
    public readonly serviceName = "vacation-planner";
    private baseUrl: string;
    private host: string;
    private path: string;

    constructor() {
        this.host = BACKEND_URL;
        this.path = `api/trips`
        this.baseUrl = `${this.host}/${this.serviceName}/${this.path}`
    }

    async getAllTrips(): Promise<Trip[]> {
        const response = await fetch(this.baseUrl, {
            method: 'GET',
            credentials: 'include',
        });
        if (!response.ok) throw new Error('Failed to fetch trips');
        return response.json();
    }

    async getTripById(id: string): Promise<Trip | null> {
        const response = await fetch(`${this.baseUrl}/${id}`, {
            method: 'GET',
            credentials: 'include',
        });
        if (response.status === 404) return null;
        if (!response.ok) throw new Error('Failed to fetch trip');
        return response.json();
    }

    async createTrip(tripData: Partial<Trip>): Promise<Trip> {
        // Note: owner_id is never sent in the request body.
        // The backend derives it automatically from the session cookie.
        const response = await fetch(this.baseUrl, {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(tripData),
        });
        if (!response.ok) throw new Error('Failed to create trip');
        return response.json();
    }

    async updateTrip(id: string, updates: Partial<Trip>): Promise<Trip> {
        const response = await fetch(`${this.baseUrl}/${id}`, {
            method: 'PUT',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(updates),
        });
        if (!response.ok) throw new Error('Failed to update trip');
        return response.json();
    }

    async updateTripStatus(id: string, status: string): Promise<Trip> {
        const response = await fetch(`${this.baseUrl}/${id}/status`, {
            method: 'PATCH',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status }),
        });
        if (!response.ok) {
            // e.g. 403 when the caller's role no longer allows changes
            const body = await response.json().catch(() => null);
            throw new Error(body?.message || 'Failed to update trip status');
        }
        return response.json();
    }

    async deleteTrip(id: string): Promise<boolean> {
        const response = await fetch(`${this.baseUrl}/${id}`, {
            method: 'DELETE',
            credentials: 'include',
        });
        return response.ok;
    }

    async updateFlightStatus(tripId: string, flightId: string, status: string): Promise<Trip> {
        return this.patchChildStatus(`${tripId}/flights/${flightId}/status`, status);
    }

    async updateFlight(tripId: string, flightId: string, updates: FlightInput): Promise<Trip> {
        const response = await fetch(`${this.baseUrl}/${tripId}/flights/${flightId}`, {
            method: 'PUT',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(updates),
        });
        if (!response.ok) {
            // Surface the backend's descriptive message (404 trip/flight
            // not found, 422 validation) so the caller can show it inline.
            let detail = 'Failed to update flight';
            try {
                const body = await response.json();
                detail = body.details || body.message || detail;
            } catch {
                // response had no JSON body; keep the default message
            }
            throw new Error(detail);
        }
        return response.json();
    }

    async addFlight(tripId: string, flight: FlightInput): Promise<Trip> {
        const response = await fetch(`${this.baseUrl}/${tripId}/flights`, {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(flight),
        });
        if (!response.ok) {
            // 404 trip not found, 422 validation (e.g. arrival before departure)
            let detail = 'Failed to add flight';
            try {
                const body = await response.json();
                if (typeof body.detail === 'string') {
                    detail = body.detail;
                } else {
                    detail = body.details || body.message || detail;
                }
            } catch {
                // response had no JSON body; keep the default message
            }
            throw new Error(detail);
        }
        return response.json();
    }

    async addAccommodation(tripId: string, accommodation: AccommodationInput): Promise<Trip> {
        const response = await fetch(`${this.baseUrl}/${tripId}/accommodations`, {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(accommodation),
        });
        if (!response.ok) {
            // 404 trip not found, 422 validation (e.g. check-out before check-in)
            let detail = 'Failed to add accommodation';
            try {
                const body = await response.json();
                if (typeof body.detail === 'string') {
                    detail = body.detail;
                } else {
                    detail = body.details || body.message || detail;
                }
            } catch {
                // response had no JSON body; keep the default message
            }
            throw new Error(detail);
        }
        return response.json();
    }

    async updateBudget(tripId: string, budget: BudgetInput): Promise<Trip> {
        const response = await fetch(`${this.baseUrl}/${tripId}/budget`, {
            method: 'PUT',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(budget),
        });
        if (!response.ok) {
            // 404 trip not found, 422 validation (e.g. duplicate category name)
            let detail = 'Failed to update budget';
            try {
                const body = await response.json();
                if (typeof body.detail === 'string') {
                    detail = body.detail;
                } else {
                    detail = body.details || body.message || detail;
                }
            } catch {
                // response had no JSON body; keep the default message
            }
            throw new Error(detail);
        }
        return response.json();
    }

    async updateAccommodationStatus(tripId: string, accommodationId: string, status: string): Promise<Trip> {
        return this.patchChildStatus(`${tripId}/accommodations/${accommodationId}/status`, status);
    }

    async addActivity(tripId: string, activity: ActivityInput): Promise<Trip> {
        const response = await fetch(`${this.baseUrl}/${tripId}/activities`, {
            method: 'POST',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(activity),
        });
        if (!response.ok) {
            // 404 trip not found, 422 validation (e.g. negative cost)
            let detail = 'Failed to add activity';
            try {
                const body = await response.json();
                if (typeof body.detail === 'string') {
                    detail = body.detail;
                } else {
                    detail = body.details || body.message || detail;
                }
            } catch {
                // response had no JSON body; keep the default message
            }
            throw new Error(detail);
        }
        return response.json();
    }

    async updateActivityStatus(tripId: string, activityId: string, status: string): Promise<Trip> {
        return this.patchChildStatus(`${tripId}/activities/${activityId}/status`, status);
    }

    async addTraveler(tripId: string, traveler: TravelerInput): Promise<Trip> {
        return this.sendTravelerChange(
            `${tripId}/travelers`, 'POST', 'Failed to add traveler', traveler);
    }

    async updateTraveler(tripId: string, travelerId: string, traveler: TravelerInput): Promise<Trip> {
        return this.sendTravelerChange(
            `${tripId}/travelers/${travelerId}`, 'PUT', 'Failed to update traveler', traveler);
    }

    async removeTraveler(tripId: string, travelerId: string): Promise<Trip> {
        return this.sendTravelerChange(
            `${tripId}/travelers/${travelerId}`, 'DELETE', 'Failed to remove traveler');
    }

    private async sendTravelerChange(
        path: string, method: string, fallback: string, traveler?: TravelerInput,
    ): Promise<Trip> {
        const response = await fetch(`${this.baseUrl}/${path}`, {
            method,
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: traveler && JSON.stringify(traveler),
        });
        if (!response.ok) {
            // 404 trip or Traveler not found, 422 duplicate or invalid details
            let detail = fallback;
            try {
                const body = await response.json();
                if (typeof body.detail === 'string') {
                    detail = body.detail;
                } else if (Array.isArray(body.detail)) {
                    // Schema errors arrive as a list; name the rejected fields.
                    const fields = body.detail.map(
                        (e: { loc: string[] }) => e.loc[e.loc.length - 1]);
                    detail = `${fallback}: check the ${fields.join(', ')}`;
                } else {
                    detail = body.details || body.message || detail;
                }
            } catch {
                // response had no JSON body; keep the default message
            }
            throw new Error(detail);
        }
        return response.json();
    }

    private async patchChildStatus(path: string, status: string): Promise<Trip> {
        const response = await fetch(`${this.baseUrl}/${path}`, {
            method: 'PATCH',
            credentials: 'include',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status }),
        });
        if (!response.ok) {
            // Surface the backend's descriptive message (422 invalid transition,
            // 404 child not found, etc.) so the caller can show it to the user.
            let detail = 'Failed to update status';
            try {
                const body = await response.json();
                detail = body.details || body.message || detail;
            } catch {
                // response had no JSON body; keep the default message
            }
            throw new Error(detail);
        }
        return response.json();
    }
}

// ============================================
// SERVICE FACTORY
// ============================================

function createTripService(): ITripService {
    if (FEATURE_FLAGS.TRIPS?.useInMemory) {
        console.log('🔧 Using Simple In-Memory Trip Service');
        return new SimpleTripService();
    } else {
        console.log('🔗 Using API Trip Service');
        return new ApiTripService();
    }
}

export const tripService = createTripService();
