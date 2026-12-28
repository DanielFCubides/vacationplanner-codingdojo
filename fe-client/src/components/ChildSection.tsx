import type {ReactNode} from "react";

interface Props {
    title: string;
    addLabel: string;
    newTitle: string;
    emptyText: string;
    isEmpty: boolean;
    canAdd: boolean;
    adding: boolean;
    onAdd: () => void;
    addForm: ReactNode;
    children: ReactNode;
}

// The card listing one kind of Trip child, with its add form and empty state.
const ChildSection = ({
    title, addLabel, newTitle, emptyText, isEmpty, canAdd, adding, onAdd, addForm, children,
}: Props) => {
    const addButton = (
        <button
            type="button"
            onClick={onAdd}
            className="px-3 py-1.5 bg-blue-600 text-white text-sm rounded-md hover:bg-blue-700"
        >
            {addLabel}
        </button>
    );

    return (
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
            <div className="flex justify-between items-center mb-4">
                <h2 className="text-xl font-bold">{title}</h2>
                {canAdd && !adding && !isEmpty && addButton}
            </div>
            <div className="space-y-4">
                {adding && (
                    <div className="border border-blue-200 bg-blue-50/40 rounded-lg p-4">
                        <h3 className="font-semibold text-lg">{newTitle}</h3>
                        {addForm}
                    </div>
                )}
                {isEmpty && !adding && (
                    <div className="text-center py-8 text-gray-500">
                        <p className="mb-3">{emptyText}</p>
                        {canAdd && addButton}
                    </div>
                )}
                {children}
            </div>
        </div>
    );
};

export default ChildSection;
