import type {Accommodation, TravelerRole} from "../Models.ts";

// The choices offered both by the new trip wizard and the Trip details forms.

export const ACTIVITY_CATEGORIES = [
    "Sightseeing",
    "Adventure",
    "Food & Dining",
    "Entertainment",
    "Relaxation",
    "Shopping",
];

export const ACCOMMODATION_TYPES: { value: Accommodation["type"]; label: string }[] = [
    {value: "hotel", label: "Hotel"},
    {value: "airbnb", label: "Airbnb"},
    {value: "hostel", label: "Hostel"},
    {value: "resort", label: "Resort"},
];

export const TRAVELER_ROLE_OPTIONS: { value: TravelerRole; label: string }[] = [
    {value: "viewer", label: "Viewer: can see everything"},
    {value: "editor", label: "Editor: can also change the plan"},
];
