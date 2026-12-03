import {useState} from "react";
import {inputClass, labelClass} from "./formStyles.ts";
import FormActions from "./FormActions.tsx";
import {TRAVELER_ROLE_OPTIONS} from "../config/tripOptions.ts";
import type {Traveler, TravelerInput, TravelerRole} from "../Models.ts";
import {EMAIL_PATTERN} from "../utils/team.ts";

interface Props {
    traveler?: Traveler; // present when editing
    saving: boolean;
    error: string | null;
    onSave: (values: TravelerInput) => void;
    onCancel: () => void;
}

const TripTravelerForm = ({traveler, saving, error, onSave, onCancel}: Props) => {
    const [name, setName] = useState(traveler?.name ?? "");
    const [email, setEmail] = useState(traveler?.email ?? "");
    // An older 'owner' role can't be saved again, so the choice starts empty.
    const [role, setRole] = useState<TravelerRole | "">(() => {
        if (!traveler) return "viewer";
        return traveler.role === "owner" ? "" : traveler.role;
    });

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        if (!role) return;
        onSave({name, email, role});
    };

    return (
        <form onSubmit={handleSubmit} className="space-y-3">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <label>
                    <span className={labelClass}>Name</span>
                    <input className={inputClass} value={name} placeholder="e.g. John Doe"
                           pattern=".*\S.*" title="A name that isn't only spaces"
                           onChange={(e) => setName(e.target.value)} required/>
                </label>
                <label>
                    <span className={labelClass}>Email</span>
                    <input type="email" className={inputClass} value={email} placeholder="john@example.com"
                           pattern={EMAIL_PATTERN} title="An email such as john@example.com"
                           onChange={(e) => setEmail(e.target.value)} required/>
                </label>
                <label>
                    <span className={labelClass}>Access</span>
                    <select className={inputClass} value={role}
                            onChange={(e) => setRole(e.target.value as TravelerRole)} required>
                        {!role && <option value="">Choose access…</option>}
                        {TRAVELER_ROLE_OPTIONS.map(({value, label}) => (
                            <option key={value} value={value}>{label}</option>
                        ))}
                    </select>
                </label>
            </div>
            {error && <p className="text-sm text-red-600" role="alert">{error}</p>}
            <FormActions saving={saving} onCancel={onCancel}/>
        </form>
    );
};

export default TripTravelerForm;
