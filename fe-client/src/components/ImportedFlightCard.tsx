import {FlightInput, ImportedFlight} from "../Models.ts";
import {useSaveAction} from "../hooks/useSaveAction.ts";
import TripFlightForm from "./TripFlightForm.tsx";

interface Props {
    flight: ImportedFlight;
    // The Trip already has this flight number on that date.
    duplicate: boolean;
    onSave: (values: FlightInput) => void | Promise<void>;
    onDone: () => void;
}

// One found Flight, to be completed and saved, or discarded.
const ImportedFlightCard = ({flight, duplicate, onSave, onDone}: Props) => {
    const {saving, error, run} = useSaveAction();
    const place = (end: ImportedFlight["departure"]) => end.city ?? end.airport ?? "?";
    return (
        <div className="border border-blue-200 bg-blue-50/40 rounded-lg p-4">
            <h3 className="font-semibold text-lg">{place(flight.departure)} → {place(flight.arrival)}</h3>
            {duplicate && (
                <p className="text-sm font-medium text-amber-700">
                    This Trip already has flight {flight.flightNumber} on that date.
                </p>
            )}
            <TripFlightForm
                imported={flight}
                saving={saving}
                error={error}
                onSave={(values) => run(async () => {
                    await onSave(values);
                    onDone();
                }, "Failed to add flight")}
                onCancel={onDone}
            />
        </div>
    );
};

export default ImportedFlightCard;
