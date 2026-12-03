import {FlightInput, Trip} from "../Models.ts";
import {useBookingImport} from "../hooks/useBookingImport.ts";
import {toLocalDateString} from "../utils/formatDate.ts";
import BookingFilePicker from "./BookingFilePicker.tsx";
import ImportedFlightCard from "./ImportedFlightCard.tsx";

const plainNumber = (flightNumber: string) => flightNumber.replace(/[\s-]/g, "").toUpperCase();

// Whether the Trip already has this flight number departing that day.
const isInTrip = (trip: Trip, flightNumber: string, departureTime: string): boolean => {
    const day = departureTime.slice(0, 10);
    if (!flightNumber || !day) return false;
    const number = plainNumber(flightNumber);
    return trip.flights.some((saved) => plainNumber(saved.flightNumber) === number
        && toLocalDateString(new Date(saved.departure.time)) === day);
};

interface Props {
    trip: Trip;
    onFlightAdd: (flight: FlightInput) => void | Promise<void>;
}

const FlightImport = ({trip, onFlightAdd}: Props) => {
    const {reading, error, foundNone, pending, read, done} = useBookingImport();
    return (
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 space-y-4">
            <BookingFilePicker disabled={reading || pending.length > 0} onFile={read}/>
            <div role="status" className="text-sm">
                {reading && <p className="text-gray-600 animate-pulse">Reading the file… this can take a minute.</p>}
                {error && <p className="text-red-600">{error}</p>}
                {foundNone && <p className="text-gray-600">No flight found in that file.</p>}
                {pending.length > 0 && (
                    <p className="text-gray-600">Check each flight, then save or discard it.</p>
                )}
            </div>
            {pending.map(({key, flight}) => (
                <ImportedFlightCard
                    key={key}
                    flight={flight}
                    isDuplicate={(number, time) => isInTrip(trip, number, time)}
                    onSave={onFlightAdd}
                    onDone={() => done(key)}
                />
            ))}
        </div>
    );
};

export default FlightImport;
