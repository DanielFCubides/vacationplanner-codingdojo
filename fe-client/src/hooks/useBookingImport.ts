import {useEffect, useRef, useState} from "react";
import {ImportedFlight} from "../Models.ts";
import {readBookingFile} from "../services/ImportService.ts";

// One booking file being read, then its Flights until each is saved or discarded.
export const useBookingImport = () => {
    const [reading, setReading] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [foundNone, setFoundNone] = useState(false);
    const [pending, setPending] = useState<{ key: number; flight: ImportedFlight }[]>([]);
    const upload = useRef<AbortController | null>(null);

    // Leaving the tab stops waiting, and drops what wasn't saved.
    useEffect(() => () => upload.current?.abort(), []);

    const read = async (file: File) => {
        const controller = new AbortController();
        upload.current = controller;
        setReading(true);
        setError(null);
        setFoundNone(false);
        try {
            const flights = await readBookingFile(file, controller.signal);
            setPending(flights.map((flight, key) => ({key, flight})));
            setFoundNone(flights.length === 0);
        } catch (err) {
            if (controller.signal.aborted) return;
            setError(err instanceof Error ? err.message : "The file couldn't be read. Try again.");
        }
        setReading(false);
    };

    const done = (key: number) => setPending((current) => current.filter((item) => item.key !== key));

    return {reading, error, foundNone, pending, read, done};
};
