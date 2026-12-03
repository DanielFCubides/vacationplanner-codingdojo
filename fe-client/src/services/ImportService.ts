import {FileImport, ImportedFlight} from "../Models.ts";
import {BACKEND_URL} from "../config/constants.js";

const IMPORTS_URL = `${BACKEND_URL}/file-import/api/imports`;
const POLL_EVERY_MS = 1500;
// The service gives up on a file after three minutes; wait a little longer.
const GIVE_UP_AFTER_MS = 4 * 60 * 1000;
const FAILED = "The file couldn't be read. Try again.";

const refusal = async (response: Response): Promise<string> => {
    if (response.status === 401) return "Your session has expired. Sign in again.";
    const {detail} = await response.json().catch(() => ({detail: null}));
    // The proxy's own 503 carries a raw connection error: don't show it.
    if (typeof detail === "string" && !detail.startsWith("Service unavailable")) return detail;
    return "Importing from a file isn't available right now.";
};

const call = async <T>(url: string, init: RequestInit): Promise<T> => {
    const response = await fetch(url, {...init, credentials: "include"}).catch((error) => {
        if (init.signal?.aborted) throw error;
        throw new Error("Couldn't reach the server. Check your connection and try again.");
    });
    if (!response.ok) throw new Error(await refusal(response));
    return response.json();
};

const pause = (ms: number, signal: AbortSignal) => new Promise<void>((resolve, reject) => {
    signal.throwIfAborted();
    const stop = () => {
        clearTimeout(timer);
        reject(signal.reason);
    };
    const timer = setTimeout(() => {
        signal.removeEventListener("abort", stop);
        resolve();
    }, ms);
    signal.addEventListener("abort", stop, {once: true});
});

/**
 * Upload a booking file and wait for the Flights read from it; none means the
 * file books no flight. Rejects with a message to show. Aborting stops waiting.
 */
export const readBookingFile = async (file: File, signal: AbortSignal): Promise<ImportedFlight[]> => {
    const body = new FormData();
    body.append("file", file);
    const {id} = await call<{ id: string }>(IMPORTS_URL, {method: "POST", body, signal});

    const deadline = Date.now() + GIVE_UP_AFTER_MS;
    while (Date.now() < deadline) {
        await pause(POLL_EVERY_MS, signal);
        const job = await call<FileImport>(`${IMPORTS_URL}/${id}`, {signal});
        if (job.status === "ready") return job.flights;
        if (job.status === "failed") throw new Error(job.error ?? FAILED);
    }
    throw new Error(FAILED);
};
