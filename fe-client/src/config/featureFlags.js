// Build-time switches, read from VITE_* variables.
export const FEATURE_FLAGS = {
    TRIPS: {
        useInMemory: import.meta.env.VITE_TRIPS_USE_IN_MEMORY === 'true',
    },
};
