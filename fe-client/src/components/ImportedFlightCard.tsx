import {FlightInput, ImportedFlight} from "../Models.ts";
import {useSaveAction} from "../hooks/useSaveAction.ts";
import TripFlightForm from "./TripFlightForm.tsx";

interface Props {
    flight: ImportedFlight;
    // Whether the Trip already has this flight number on that date.
    isDuplicate: (flightNumber: string, departureTime: string) => boolean;
    onSave: (values: FlightInput) => void | Promise<void>;
    onDone: () => void;
}

// One found Flight, to be completed and saved, or discarded.
const ImportedFlightCard = ({flight, isDuplicate, onSave, onDone}: Props) => {
    const {saving, error, run} = useSaveAction();
    const place = (end: ImportedFlight["departure"]) => end.city ?? end.airport ?? "?";
    return (
        <div className="border border-blue-200 bg-blue-50/40 rounded-lg p-4">
            <h3 className="font-semibold text-lg">{place(flight.departure)} → {place(flight.arrival)}</h3>
            <TripFlightForm
                imported={flight}
                // Not while saving: by then the Trip holds this very Flight.
                warningFor={(number, time) => !saving && isDuplicate(number, time)
                    ? `This Trip already has flight ${number} on that date.`
                    : null}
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
