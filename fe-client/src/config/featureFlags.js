// Build-time switches, read from VITE_* variables.
export const FEATURE_FLAGS = {
    // "Import from file" on a Trip's Flights tab.
    FILE_IMPORT: import.meta.env.VITE_FILE_IMPORT_ENABLED === 'true',
    TRIPS: {
        useInMemory: import.meta.env.VITE_TRIPS_USE_IN_MEMORY === 'true',
    },
};
