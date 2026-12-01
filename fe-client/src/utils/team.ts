import type {Traveler} from "../Models.ts";

// A Trip's Team is the Trip owner plus its Travelers. The owner isn't stored:
// the row comes from the login, which works because only the owner can open
// a Trip. Sharing Trips would move this to the trip service.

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

export const buildTeam = (travelers: Traveler[], user?: LoginUser | null) => {
    const email = user?.email?.trim() ?? "";
    const name = user?.name?.trim() || user?.preferred_username || user?.username || email || "You";
    return {
        owner: {name, email, avatar: initialsFor(name)},
        // A saved Traveler with the owner's email is the owner, so it is hidden.
        travelers: travelers
            .filter((traveler) => !sameEmail(traveler.email, email))
            // Email and id break ties, so equal names don't swap after a save.
            .sort((a, b) => a.name.localeCompare(b.name)
                || a.email.localeCompare(b.email)
                || a.id.localeCompare(b.id)),
    };
};

export const teamSize = (travelers: Traveler[], user?: LoginUser | null) =>
    1 + buildTeam(travelers, user).travelers.length;
