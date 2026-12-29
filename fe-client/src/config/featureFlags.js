// Build-time switches, read from VITE_* variables.
export const FEATURE_FLAGS = {
    TRIPS: {
        useInMemory: import.meta.env.VITE_TRIPS_USE_IN_MEMORY === 'true',
    },
    // Shows the Trial and Subscription offer. Off until payments exist.
    BILLING_ENABLED: import.meta.env.VITE_BILLING_ENABLED === 'true',
};
