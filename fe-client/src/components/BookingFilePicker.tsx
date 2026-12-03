import {useRef} from "react";

interface Props {
    disabled: boolean;
    onFile: (file: File) => void;
}

// The "Import from file" button and what it accepts.
const BookingFilePicker = ({disabled, onFile}: Props) => {
    const input = useRef<HTMLInputElement>(null);
    return (
        <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-gray-600">
                Have a booking confirmation? Upload the PDF, PNG or JPEG.
                Nothing is added to the Trip until you check and save it.
            </p>
            <button
                type="button"
                onClick={() => input.current?.click()}
                disabled={disabled}
                className="px-3 py-1.5 border border-blue-600 text-blue-600 text-sm rounded-md hover:bg-blue-50 disabled:opacity-50"
            >
                Import from file
            </button>
            <input
                ref={input}
                type="file"
                accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
                className="hidden"
                onChange={(e) => {
                    const file = e.target.files?.[0];
                    e.target.value = "";  // so the same file can be chosen again
                    if (file) onFile(file);
                }}
            />
        </div>
    );
};

export default BookingFilePicker;
