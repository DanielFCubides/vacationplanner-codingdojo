import type {Trip} from "../Models.ts";

// A Trip's Team is the Trip owner plus its Travelers. The owner isn't stored as
// a Traveler: the trip service sends how to show them with each Trip.

// The shape the backend accepts for a Traveler's email.
export const EMAIL_PATTERN = "[^@\\s]+@[^@\\s]+\\.[^@\\s]+";

export interface LoginUser {
    name?: string;
    preferred_username?: string;
    username?: string;
    email?: string;
}

export const isValidEmail = (email: string) => new RegExp(`^${EMAIL_PATTERN}$`).test(email.trim());

export const sameEmail = (a?: string, b?: string) =>
    !!a && !!b && a.trim().toLowerCase() === b.trim().toLowerCase();

// Initials of the first and last words of a name, as the backend derives them.
export const initialsFor = (name: string) => {
    const words = name.split(/\s+/).filter(Boolean);
    const picked = words.length < 2 ? words : [words[0], words[words.length - 1]];
    return picked.map((word) => word[0]).join("").toUpperCase();
};

type TeamTrip = Pick<Trip, "travelers" | "owner" | "access">;

export const buildTeam = (trip: TeamTrip, user?: LoginUser | null) => {
    const isOwner = trip.access === "owner";
    // Only the owner's own login may stand in for details the Trip doesn't have.
    const own = isOwner ? user : undefined;
    const email = trip.owner?.email?.trim() || own?.email?.trim() || "";
    const name = trip.owner?.name?.trim()
        || own?.name?.trim() || own?.preferred_username || own?.username
        || email || (isOwner ? "You" : "Trip owner");
    return {
        owner: {name, email, avatar: initialsFor(name)},
        // A saved Traveler with the owner's email is the owner, so it is hidden.
        travelers: trip.travelers
            .filter((traveler) => !sameEmail(traveler.email, email))
            // Email and id break ties, so equal names don't swap after a save.
            .sort((a, b) => a.name.localeCompare(b.name)
                || a.email.localeCompare(b.email)
                || a.id.localeCompare(b.id)),
    };
};

export const teamSize = (trip: TeamTrip, user?: LoginUser | null) =>
    1 + buildTeam(trip, user).travelers.length;

// How a shared Trip is marked; null on the user's own Trips.
export const sharedLabel = (trip: Pick<Trip, "owner" | "access">) => {
    if (trip.access === "owner") return null;
    return trip.owner?.name ? `Shared by ${trip.owner.name}` : "Shared with you";
};
