import {useState} from "react";
import {Trip, AccommodationInput} from "../Models.ts";
import {formatDate, parseDate} from "../utils/formatDate.ts";
import ChildStatusControl from "./ChildStatusControl.tsx";
import TripAccommodationForm from "./TripAccommodationForm.tsx";
import ChildSection from "./ChildSection.tsx";
import {useSaveAction} from "../hooks/useSaveAction.ts";

interface Props {
    trip: Trip;
    editable: boolean;
    onStatusChange: (accommodationId: string, newStatus: string) => void | Promise<void>;
    onAccommodationAdd: (accommodation: AccommodationInput) => void | Promise<void>;
}

const byCheckIn = (a: Trip["accommodations"][number], b: Trip["accommodations"][number]) =>
    parseDate(a.checkIn).getTime() - parseDate(b.checkIn).getTime();

const StaysOverview = ({trip, editable, onStatusChange, onAccommodationAdd}: Props) => {
    const [adding, setAdding] = useState(false);
    const {saving, error, clearError, run} = useSaveAction();
    const accommodations = [...trip.accommodations].sort(byCheckIn);

    const openAddForm = () => {
        setAdding(true);
        clearError();
    };

    const handleAdd = (accommodation: AccommodationInput) => run(async () => {
        await onAccommodationAdd(accommodation);
        setAdding(false);
    }, "Failed to add accommodation");

    return (
        <ChildSection
            title="Accommodations"
            addLabel="+ Add accommodation"
            newTitle="New accommodation"
            emptyText="No accommodations yet"
            isEmpty={accommodations.length === 0}
            canAdd={editable}
            adding={adding}
            onAdd={openAddForm}
            addForm={
                <TripAccommodationForm
                    saving={saving}
                    error={error}
                    onSave={handleAdd}
                    onCancel={() => {
                        setAdding(false);
                        clearError();
                    }}
                />
            }
        >
            {accommodations.map((accommodation) => {
                const cancelled = accommodation.status === 'cancelled';
                return (
                <div
                    key={accommodation.id}
                    className={`border border-gray-200 rounded-lg p-4 ${cancelled ? 'opacity-60' : ''}`}
                >
                    <div className="flex justify-between items-start mb-2">
                        <div>
                            <h3 className="font-semibold text-lg">{accommodation.name}</h3>
                            <p className="text-sm text-gray-600 capitalize">{accommodation.type}</p>
                        </div>
                        <ChildStatusControl
                            childType="accommodation"
                            status={accommodation.status}
                            editable={editable}
                            onSelect={(next) => onStatusChange(accommodation.id, next)}
                        />
                    </div>
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm mt-3">
                        <div>
                            <p className="text-gray-500">Check-in</p>
                            <p className="font-medium">{formatDate(accommodation.checkIn)}</p>
                        </div>
                        <div>
                            <p className="text-gray-500">Check-out</p>
                            <p className="font-medium">{formatDate(accommodation.checkOut)}</p>
                        </div>
                        <div>
                            <p className="text-gray-500">Price/Night</p>
                            <p className="font-medium">${accommodation.pricePerNight}</p>
                        </div>
                        <div>
                            <p className="text-gray-500">Total</p>
                            <p className={`font-medium text-green-600 ${cancelled ? 'line-through' : ''}`}>${accommodation.totalPrice}</p>
                        </div>
                    </div>
                    <div className="mt-3">
                        <p className="text-sm text-gray-600">
                            ⭐ {accommodation.rating ?? '—'}
                            {accommodation.amenities.length > 0 && ` • ${accommodation.amenities.slice(0, 3).join(' • ')}`}
                        </p>
                    </div>
                </div>
                );
            })}
        </ChildSection>
    )
}

export default StaysOverview;
