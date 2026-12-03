import {useState} from "react";
import {inputClass, labelClass} from "./formStyles.ts";
import FormActions from "./FormActions.tsx";
import {Flight, FlightInput, ImportedFlight, ImportedFlightField} from "../Models.ts";
import {isValidIata} from "./wizard-steps/FlightForm.tsx";

interface Props {
    // Omit both to add a new flight. `flight` edits one; `imported` reviews one read from a file.
    flight?: Flight;
    imported?: ImportedFlight;
    // A warning about what the form holds now; it doesn't stop saving.
    warningFor?: (flightNumber: string, departureTime: string) => string | null;
    saving: boolean;
    error: string | null;
    onSave: (values: FlightInput) => void;
    onCancel: () => void;
}

const toInputValue = (time?: Date | string): string => {
    if (!time) return "";
    const d = new Date(time);
    const pad = (n: number) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
};

const toIso = (value: string): string => new Date(value).toISOString();

// What the fields start with. A flight typed by hand starts as a nonstop in Economy;
// an imported one leaves blank whatever its file didn't state.
const initialValues = (flight?: Flight, imported?: ImportedFlight) => {
    const source = imported ?? flight;
    const time = (end: "departure" | "arrival") =>
        imported ? imported[end].time ?? "" : toInputValue(flight?.[end].time);
    return {
        airline: source?.airline ?? "",
        flightNumber: source?.flightNumber ?? "",
        departureAirport: source?.departure.airport ?? "",
        departureCity: source?.departure.city ?? "",
        departureTime: time("departure"),
        arrivalAirport: source?.arrival.airport ?? "",
        arrivalCity: source?.arrival.city ?? "",
        arrivalTime: time("arrival"),
        duration: source?.duration ?? "",
        stops: String(source?.stops ?? (imported ? "" : 0)),
        price: String(source?.price ?? ""),
        cabinClass: source?.cabinClass ?? (imported ? "" : "Economy"),
    };
};

const TripFlightForm = ({flight, imported, warningFor, saving, error, onSave, onCancel}: Props) => {
    const initial = initialValues(flight, imported);
    const [airline, setAirline] = useState(initial.airline);
    const [flightNumber, setFlightNumber] = useState(initial.flightNumber);
    const [departureAirport, setDepartureAirport] = useState(initial.departureAirport);
    const [departureCity, setDepartureCity] = useState(initial.departureCity);
    const [departureTime, setDepartureTime] = useState(initial.departureTime);
    const [arrivalAirport, setArrivalAirport] = useState(initial.arrivalAirport);
    const [arrivalCity, setArrivalCity] = useState(initial.arrivalCity);
    const [arrivalTime, setArrivalTime] = useState(initial.arrivalTime);
    const [duration, setDuration] = useState(initial.duration);
    const [stops, setStops] = useState(initial.stops);
    const [price, setPrice] = useState(initial.price);
    const [cabinClass, setCabinClass] = useState(initial.cabinClass);
    const [validationError, setValidationError] = useState<string | null>(null);

    const doubtful = new Set(imported?.doubtfulFields);
    const label = (text: string, field: ImportedFlightField) => (
        <label className={labelClass}>
            {text}
            {doubtful.has(field) && <span className="ml-1 font-semibold text-amber-700">· check this</span>}
        </label>
    );

    const warning = warningFor?.(flightNumber, departureTime);

    const handleSubmit = (e: React.FormEvent) => {
        e.preventDefault();
        const departureCode = departureAirport.toUpperCase();
        const arrivalCode = arrivalAirport.toUpperCase();
        if (!isValidIata(departureCode) || !isValidIata(arrivalCode)) {
            setValidationError("Airport codes must be 3-letter IATA codes (e.g. BOG, CDG).");
            return;
        }
        setValidationError(null);
        onSave({
            airline,
            flightNumber,
            departure: {
                airport: departureCode,
                city: departureCity,
                time: toIso(departureTime),
            },
            arrival: {
                airport: arrivalCode,
                city: arrivalCity,
                time: toIso(arrivalTime),
            },
            duration,
            stops: Number(stops),
            price: Number(price),
            cabinClass,
        });
    };

    return (
        <form onSubmit={handleSubmit} className="mt-3 space-y-3 border-t border-gray-200 pt-3">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                    {label("Airline", "airline")}
                    <input className={inputClass} value={airline}
                           onChange={(e) => setAirline(e.target.value)} required/>
                </div>
                <div>
                    {label("Flight number", "flightNumber")}
                    <input className={inputClass} value={flightNumber}
                           onChange={(e) => setFlightNumber(e.target.value)} required/>
                </div>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div>
                    {label("Departure airport", "departure.airport")}
                    <input className={inputClass} value={departureAirport} maxLength={3}
                           onChange={(e) => setDepartureAirport(e.target.value)} required/>
                </div>
                <div>
                    {label("Departure city", "departure.city")}
                    <input className={inputClass} value={departureCity}
                           onChange={(e) => setDepartureCity(e.target.value)} required/>
                </div>
                <div>
                    {label("Departure time", "departure.time")}
                    <input type="datetime-local" className={inputClass} value={departureTime}
                           onChange={(e) => setDepartureTime(e.target.value)} required/>
                </div>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div>
                    {label("Arrival airport", "arrival.airport")}
                    <input className={inputClass} value={arrivalAirport} maxLength={3}
                           onChange={(e) => setArrivalAirport(e.target.value)} required/>
                </div>
                <div>
                    {label("Arrival city", "arrival.city")}
                    <input className={inputClass} value={arrivalCity}
                           onChange={(e) => setArrivalCity(e.target.value)} required/>
                </div>
                <div>
                    {label("Arrival time", "arrival.time")}
                    <input type="datetime-local" className={inputClass} value={arrivalTime}
                           onChange={(e) => setArrivalTime(e.target.value)} required/>
                </div>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <div>
                    {label("Duration", "duration")}
                    <input className={inputClass} value={duration}
                           onChange={(e) => setDuration(e.target.value)} required/>
                </div>
                <div>
                    {label("Stops", "stops")}
                    <input type="number" min={0} className={inputClass} value={stops}
                           onChange={(e) => setStops(e.target.value)} required/>
                </div>
                <div>
                    {label("Price (USD)", "price")}
                    <input type="number" min={0} step="0.01" className={inputClass} value={price}
                           onChange={(e) => setPrice(e.target.value)} required/>
                    {imported?.originalPrice && (
                        <p className="mt-1 text-xs text-amber-700">
                            The booking says {imported.originalPrice.amount.toLocaleString()}{" "}
                            {imported.originalPrice.currency}
                        </p>
                    )}
                </div>
                <div>
                    {label("Cabin class", "cabinClass")}
                    <select className={inputClass} value={cabinClass}
                            onChange={(e) => setCabinClass(e.target.value)} required>
                        {imported && <option value="" disabled>Choose…</option>}
                        <option value="Economy">Economy</option>
                        <option value="Business">Business</option>
                        <option value="First">First</option>
                    </select>
                </div>
            </div>
            {warning && <p role="alert" className="text-sm font-medium text-amber-700">{warning}</p>}
            {(validationError || error) && (
                <p className="text-sm text-red-600">{validationError || error}</p>
            )}
            <FormActions saving={saving} onCancel={onCancel}
                         cancelLabel={imported ? "Discard" : undefined}/>
        </form>
    );
};

export default TripFlightForm;
