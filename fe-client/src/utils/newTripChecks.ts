import type {FlightFormData} from "../Models.ts";
import {isValidIata} from "../components/wizard-steps/FlightForm.tsx";
import {nightsBetween, toLocalDateString} from "./formatDate.ts";
import {isValidEmail, sameEmail} from "./team.ts";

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

const stayProblem = (form: NewTripForm) => {
    if (!hasStay(form)) return null;
    const {name, checkIn, checkOut, pricePerNight} = form.stays;
    if (!name.trim()) return "Enter a name for the accommodation, or leave its type unselected.";
    if (!checkIn || !checkOut) return "The accommodation needs check-in and check-out dates.";
    if (nightsBetween(checkIn, checkOut) <= 0) return "Check-out must be after check-in.";
    if (!(Number(pricePerNight) > 0)) {
        return "Enter a price per night above 0 for the accommodation.";
    }
    return null;
};

const activityProblem = (form: NewTripForm) => {
    if (!hasActivity(form)) return null;
    const {name, category, cost} = form.activities;
    if (!name.trim()) return "Enter a name for the activity, or leave its category unselected.";
    if (!category) return "Choose a category for the activity, or clear its name.";
    if (Number(cost) < 0) return "The activity cost can't be negative.";
    return null;
};

const budgetProblem = ({budget}: NewTripForm) =>
    Number(budget.totalBudget) < 0 ? "The total budget can't be negative." : null;

// A Traveler needs both a name and a usable email, or neither.
const teamProblem = ({team}: NewTripForm, ownEmail?: string) => {
    const name = team.name.trim();
    const email = team.email.trim();
    if (!!name !== !!email) {
        return "Please fill in both the traveler's name and email, or leave both empty.";
    }
    if (email && !isValidEmail(email)) return "Please enter a valid email for the traveler.";
    if (sameEmail(email, ownEmail)) {
        return "That is your own email. You're already on the Team as Trip owner.";
    }
    return null;
};

const CHECKS = [
    {stepId: "overview", check: overviewProblem},
    {stepId: "flights", check: flightsProblem},
    {stepId: "stays", check: stayProblem},
    {stepId: "activities", check: activityProblem},
    {stepId: "budget", check: budgetProblem},
    {stepId: "team", check: teamProblem},
];

// The first thing that would stop the save, in step order, or null.
export const findProblem = (form: NewTripForm, ownEmail?: string) => {
    for (const {stepId, check} of CHECKS) {
        const message = check(form, ownEmail);
        if (message) return {stepId, message};
    }
    return null;
};
