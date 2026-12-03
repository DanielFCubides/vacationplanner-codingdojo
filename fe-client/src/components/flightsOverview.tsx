import {useState} from "react";
import {Trip, FlightInput} from "../Models.ts";
import {formatDate} from "../utils/formatDate.ts";
import ChildStatusControl from "./ChildStatusControl.tsx";
import TripFlightForm from "./TripFlightForm.tsx";
import ChildSection from "./ChildSection.tsx";
import FlightImport from "./FlightImport.tsx";
import {FEATURE_FLAGS} from "../config/featureFlags";
import {useSaveAction} from "../hooks/useSaveAction.ts";

interface Props {
    trip: Trip;
    editable: boolean;
    onStatusChange: (flightId: string, newStatus: string) => void | Promise<void>;
    onFlightUpdate: (flightId: string, updates: FlightInput) => void | Promise<void>;
    onFlightAdd: (flight: FlightInput) => void | Promise<void>;
}

const byDepartureTime = (a: Trip["flights"][number], b: Trip["flights"][number]) =>
    new Date(a.departure.time).getTime() - new Date(b.departure.time).getTime();

const TripFlightsOverview = ({trip, editable, onStatusChange, onFlightUpdate, onFlightAdd}: Props) => {
    const [editingId, setEditingId] = useState<string | null>(null);
    const [adding, setAdding] = useState(false);
    // Adding and editing share one state: only one form is saved at a time.
    const {saving, error, clearError, run} = useSaveAction();
    const flights = [...trip.flights].sort(byDepartureTime);

    const openAddForm = () => {
        setAdding(true);
        setEditingId(null);
        clearError();
    };

    const handleAdd = (flight: FlightInput) => run(async () => {
        await onFlightAdd(flight);
        setAdding(false);
    }, "Failed to add flight");

    const handleSave = (flightId: string, updates: FlightInput) => run(async () => {
        await onFlightUpdate(flightId, updates);
        setEditingId(null);
    }, "Failed to update flight");

    return (
        <div className="space-y-4">
        {editable && FEATURE_FLAGS.FILE_IMPORT && (
            <FlightImport key={trip.id} trip={trip} onFlightAdd={onFlightAdd}/>
        )}
        <ChildSection
            title="Flights"
            addLabel="+ Add flight"
            newTitle="New flight"
            emptyText="No flights yet"
            isEmpty={flights.length === 0}
            canAdd={editable}
            adding={adding}
            onAdd={openAddForm}
            addForm={
                <TripFlightForm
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
            {flights.map((flight) => {
                const cancelled = flight.status === 'cancelled';
                const isEditing = editingId === flight.id;
                return (
                <div
                    key={flight.id}
                    className={`border border-gray-200 rounded-lg p-4 ${cancelled ? 'opacity-60' : ''}`}
                >
                    <div className="flex justify-between items-start mb-2">
                        <div>
                            <h3 className="font-semibold text-lg">
                                {flight.departure.city} → {flight.arrival.city}
                            </h3>
                            <p className="text-sm text-gray-600">
                                {flight.airline} {flight.flightNumber}
                            </p>
                        </div>
                        <div className="flex items-center gap-2">
                            {editable && !isEditing && (
                                <button
                                    type="button"
                                    onClick={() => {
                                        setEditingId(flight.id);
                                        setAdding(false);
                                        clearError();
                                    }}
                                    className="text-sm text-blue-600 hover:underline"
                                >
                                    Edit
                                </button>
                            )}
                            <ChildStatusControl
                                childType="flight"
                                status={flight.status}
                                editable={editable}
                                onSelect={(next) => onStatusChange(flight.id, next)}
                            />
                        </div>
                    </div>
                    {isEditing ? (
                        <TripFlightForm
                            flight={flight}
                            saving={saving}
                            error={error}
                            onSave={(updates) => handleSave(flight.id, updates)}
                            onCancel={() => {
                                setEditingId(null);
                                clearError();
                            }}
                        />
                    ) : (
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm mt-3">
                        <div>
                            <p className="text-gray-500">Departure</p>
                            <p className="font-medium">{formatDate(flight.departure.time)}</p>
                            <p className="text-xs text-gray-600">{flight.departure.airport}</p>
                        </div>
                        <div>
                            <p className="text-gray-500">Arrival</p>
                            <p className="font-medium">{formatDate(flight.arrival.time)}</p>
                            <p className="text-xs text-gray-600">{flight.arrival.airport}</p>
                        </div>
                        <div>
                            <p className="text-gray-500">Duration</p>
                            <p className="font-medium">{flight.duration}</p>
                            <p className="text-xs text-gray-600">{flight.stops} stop{flight.stops !== 1 ? 's' : ''}</p>
                        </div>
                        <div>
                            <p className="text-gray-500">Price</p>
                            <p className={`font-medium text-green-600 ${cancelled ? 'line-through' : ''}`}>${flight.price}</p>
                            <p className="text-xs text-gray-600">{flight.cabinClass}</p>
                        </div>
                    </div>
                    )}
                </div>
                );
            })}
        </ChildSection>
        </div>
    );
}

export default TripFlightsOverview;
