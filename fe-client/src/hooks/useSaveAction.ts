import {useState} from "react";

// Saving and error state for a form that stays open when its save fails.
export const useSaveAction = () => {
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState<string | null>(null);

    // `change` does the save and, once it succeeds, closes the form.
    const run = async (change: () => Promise<void>, fallback: string) => {
        setSaving(true);
        setError(null);
        try {
            await change();
        } catch (err) {
            setError(err instanceof Error ? err.message : fallback);
        } finally {
            setSaving(false);
        }
    };

    return {saving, error, clearError: () => setError(null), run};
};
