interface Props {
    saving: boolean;
    onCancel: () => void;
    cancelLabel?: string;
}

// The Save and Cancel buttons that end each inline form.
const FormActions = ({saving, onCancel, cancelLabel = "Cancel"}: Props) => (
    <div className="flex gap-2">
        <button type="submit" disabled={saving}
                className="px-3 py-1.5 bg-blue-600 text-white text-sm rounded-md hover:bg-blue-700 disabled:opacity-50">
            {saving ? "Saving…" : "Save"}
        </button>
        <button type="button" onClick={onCancel} disabled={saving}
                className="px-3 py-1.5 bg-gray-200 text-gray-700 text-sm rounded-md hover:bg-gray-300 disabled:opacity-50">
            {cancelLabel}
        </button>
    </div>
);

export default FormActions;
