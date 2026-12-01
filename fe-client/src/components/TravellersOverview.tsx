import {useState} from "react";
import type {Trip, Traveler, TravelerInput} from "../Models.ts";
import {useAuth} from "../hooks/useAuth.js";
import {buildTeam, sameEmail} from "../utils/team.ts";
import TripTravelerForm from "./TripTravelerForm.tsx";

interface Props {
    trip: Trip;
    onTravelerAdd: (traveler: TravelerInput) => Promise<void>;
    onTravelerUpdate: (travelerId: string, traveler: TravelerInput) => Promise<void>;
    onTravelerRemove: (travelerId: string) => Promise<void>;
}

// At most one row is being changed at a time.
type Action =
    | { type: "add" }
    | { type: "edit"; id: string }
    | { type: "remove"; id: string }
    | null;

const rowClass = "flex flex-wrap items-center justify-between gap-3 border border-gray-200 rounded-lg p-4";
const linkClass = "text-sm font-medium disabled:opacity-50";

const Person = ({avatar, name, email}: { avatar: string; name: string; email: string }) => (
    <div className="flex items-center gap-3 min-w-0">
        <div className="w-10 h-10 shrink-0 bg-blue-100 rounded-full flex items-center justify-center font-semibold text-blue-600">
            {avatar}
        </div>
        <div className="min-w-0">
            <p className="font-medium break-words">{name}</p>
            <p className="text-sm text-gray-600 break-all">{email}</p>
        </div>
    </div>
);

const Badge = ({text}: { text: string }) => (
    <span className="px-3 py-1 bg-gray-100 text-gray-700 rounded-full text-xs font-medium">{text}</span>
);

const TravellersOverview = ({trip, onTravelerAdd, onTravelerUpdate, onTravelerRemove}: Props) => {
    const {user} = useAuth();
    const {owner, travelers} = buildTeam(trip, user);
    // Only the Trip owner changes the Team: it decides who can open the Trip.
    const canManage = trip.access === "owner";
    const isMe = (traveler: Traveler) => !canManage && sameEmail(traveler.email, user?.email);
    const roleText = (role: Traveler["role"]) =>
        role === "owner" ? "Owner (view only)" : role.charAt(0).toUpperCase() + role.slice(1);
    const [action, setAction] = useState<Action>(null);
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const open = (next: Action) => {
        setAction(next);
        setError(null);
    };

    // Close the open row on success; keep it, with what was typed, on failure.
    const run = async (change: () => Promise<void>) => {
        setSaving(true);
        setError(null);
        try {
            await change();
            setAction(null);
        } catch (err) {
            setError(err instanceof Error ? err.message : "Failed to save the Team");
        } finally {
            setSaving(false);
        }
    };

    const addButton = (
        <button type="button" onClick={() => open({type: "add"})} disabled={saving}
                className="px-3 py-1.5 bg-blue-600 text-white text-sm rounded-md hover:bg-blue-700 disabled:opacity-50">
            + Add traveler
        </button>
    );

    const renderTraveler = (traveler: Traveler) => {
        if (action?.type === "edit" && action.id === traveler.id) {
            return (
                <div key={traveler.id} className="border border-blue-200 bg-blue-50/40 rounded-lg p-4">
                    <TripTravelerForm
                        traveler={traveler}
                        saving={saving}
                        error={error}
                        onSave={(values) => run(() => onTravelerUpdate(traveler.id, values))}
                        onCancel={() => open(null)}
                    />
                </div>
            );
        }

        const confirming = action?.type === "remove" && action.id === traveler.id;
        return (
            <div key={traveler.id} className={rowClass}>
                <Person avatar={traveler.avatar}
                        name={isMe(traveler) ? `${traveler.name} (you)` : traveler.name}
                        email={traveler.email}/>
                <div className="flex items-center gap-3">
                    {confirming ? (
                        <>
                            <span className="text-sm text-gray-700">Remove {traveler.name}?</span>
                            <button type="button" disabled={saving}
                                    className={`${linkClass} text-red-600 hover:text-red-800`}
                                    onClick={() => run(() => onTravelerRemove(traveler.id))}>
                                {saving ? "Removing…" : "Confirm"}
                            </button>
                            <button type="button" disabled={saving} onClick={() => open(null)}
                                    className={`${linkClass} text-gray-600 hover:text-gray-900`}>
                                Cancel
                            </button>
                            {error && <p className="w-full text-sm text-red-600" role="alert">{error}</p>}
                        </>
                    ) : (
                        <>
                            <Badge text={roleText(traveler.role)}/>
                            {canManage && (
                                <>
                                    <button type="button" disabled={saving}
                                            className={`${linkClass} text-blue-600 hover:text-blue-800`}
                                            onClick={() => open({type: "edit", id: traveler.id})}>
                                        Edit
                                    </button>
                                    <button type="button" disabled={saving}
                                            className={`${linkClass} text-red-600 hover:text-red-800`}
                                            onClick={() => open({type: "remove", id: traveler.id})}>
                                        Remove
                                    </button>
                                </>
                            )}
                        </>
                    )}
                </div>
            </div>
        );
    };

    const adding = action?.type === "add";

    return (
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <div className="flex justify-between items-center mb-4">
                <h2 className="text-xl font-bold">Team</h2>
                {canManage && !adding && travelers.length > 0 && addButton}
            </div>
            {canManage && (
                <p className="text-sm text-gray-600 mb-4">
                    Everyone listed here can open this Trip when they sign in with that verified email.
                </p>
            )}
            <div className="space-y-3">
                <div className={rowClass}>
                    <Person avatar={owner.avatar} name={owner.name} email={owner.email}/>
                    <Badge text={canManage ? "Trip owner (you)" : "Trip owner"}/>
                </div>
                {travelers.map(renderTraveler)}
                {adding && (
                    <div className="border border-blue-200 bg-blue-50/40 rounded-lg p-4">
                        <h3 className="font-semibold text-lg mb-3">New traveler</h3>
                        <TripTravelerForm
                            saving={saving}
                            error={error}
                            onSave={(values) => run(() => onTravelerAdd(values))}
                            onCancel={() => open(null)}
                        />
                    </div>
                )}
                {canManage && travelers.length === 0 && !adding && (
                    <div className="text-center py-8 text-gray-500">
                        <p className="mb-3">No travelers added yet</p>
                        {addButton}
                    </div>
                )}
            </div>
        </div>
    );
};

export default TravellersOverview;
