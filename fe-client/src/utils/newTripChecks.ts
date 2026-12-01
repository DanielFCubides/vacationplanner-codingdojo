import type {FlightFormData} from "../Models.ts";
import {isValidIata} from "../components/wizard-steps/FlightForm.tsx";
import {toLocalDateString} from "./formatDate.ts";

// What the new trip wizard collects, as typed.
export interface NewTripForm {
    overview: { name: string; destination: string; startDate: string; endDate: string };
    flights: FlightFormData[];
    stays: { name: string; type: string; checkIn: string; checkOut: string; pricePerNight: string };
    activities: { name: string; date: string; category: string; cost: string };
    budget: { totalBudget: string };
    team: { name: string; email: string; role: string };
}

// A flight, stay or activity is sent once the user starts describing it.
export const filledFlights = ({flights}: NewTripForm) =>
    flights.filter((f) => f.airline || f.flightNumber);
export const hasStay = ({stays}: NewTripForm) => !!(stays.name || stays.type);
export const hasActivity = ({activities}: NewTripForm) =>
    !!(activities.name || activities.category);

// The checks below mirror what the trip service refuses, so the wizard can say
// what to fix instead of failing on save.

const overviewProblem = ({overview}: NewTripForm) => {
    const {name, destination, startDate, endDate} = overview;
    if (name.trim().length > 200 || destination.trim().length > 200) {
        return "The trip name and destination can have at most 200 characters.";
    }
    const today = toLocalDateString();
    if ((endDate || today) < (startDate || today)) {
        return "The trip can't end before it starts. A date left empty counts as today.";
    }
    return null;
};

const flightsProblem = (form: NewTripForm) => {
    for (const f of filledFlights(form)) {
        if (!f.airline || !f.flightNumber) {
            return "Each flight needs both an airline and a flight number.";
        }
        if (!isValidIata(f.departureAirport) || !isValidIata(f.arrivalAirport)) {
            return "Please enter a valid 3-letter airport code (e.g., JFK) for each flight.";
        }
        if (!f.departureTime || !f.arrivalTime) {
            return "Each flight needs a departure time and an arrival time.";
        }
        if (new Date(f.arrivalTime) <= new Date(f.departureTime)) {
            return "Each flight must arrive after it departs.";
        }
    }
    return null;
};
