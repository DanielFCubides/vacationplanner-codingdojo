import {useState} from "react";
import {Trip, ActivityInput} from "../Models.ts";
import {formatDate} from "../utils/formatDate.ts";
import ChildStatusControl from "./ChildStatusControl.tsx";
import TripActivityForm from "./TripActivityForm.tsx";
import ChildSection from "./ChildSection.tsx";
import {useSaveAction} from "../hooks/useSaveAction.ts";

interface Props {
    trip: Trip;
    editable: boolean;
    onStatusChange: (activityId: string, newStatus: string) => void | Promise<void>;
    onActivityAdd: (activity: ActivityInput) => void | Promise<void>;
}

const byDate = (a: Trip["activities"][number], b: Trip["activities"][number]) =>
    new Date(a.date).getTime() - new Date(b.date).getTime();

const ActivitiesOverview = ({trip, editable, onStatusChange, onActivityAdd}: Props) => {
    const [adding, setAdding] = useState(false);
    const {saving, error, clearError, run} = useSaveAction();
    const activities = [...trip.activities].sort(byDate);

    const openAddForm = () => {
        setAdding(true);
        clearError();
    };

    const handleAdd = (activity: ActivityInput) => run(async () => {
        await onActivityAdd(activity);
        setAdding(false);
    }, "Failed to add activity");

    return (
        <ChildSection
            title="Activities"
            addLabel="+ Add activity"
            newTitle="New activity"
            emptyText="No activities yet"
            isEmpty={activities.length === 0}
            canAdd={editable}
            adding={adding}
            onAdd={openAddForm}
            addForm={
                <TripActivityForm
                    saving={saving}
                    error={error}
                    onSave={handleAdd}
                    onCancel={() => {
                        setAdding(false);
                        clearError();
                    }}
                />
            }
        >
            {activities.map((activity) => {
                const cancelled = activity.status === 'cancelled';
                return (
                <div
                    key={activity.id}
                    className={`border border-gray-200 rounded-lg p-4 ${cancelled ? 'opacity-60' : ''}`}
                >
                    <div className="flex justify-between items-start mb-2">
                        <div>
                            <h3 className="font-semibold text-lg">{activity.name}</h3>
                            <p className="text-sm text-gray-600">{activity.category}</p>
                        </div>
                        <ChildStatusControl
                            childType="activity"
                            status={activity.status}
                            editable={editable}
                            onSelect={(next) => onStatusChange(activity.id, next)}
                        />
                    </div>
                    <div className="grid grid-cols-2 gap-4 text-sm mt-3">
                        <div>
                            <p className="text-gray-500">Date</p>
                            <p className="font-medium">{formatDate(activity.date)}</p>
                        </div>
                        <div>
                            <p className="text-gray-500">Cost</p>
                            <p className={`font-medium text-green-600 ${cancelled ? 'line-through' : ''}`}>
                                {activity.cost === 0 ? 'Free' : `$${activity.cost}`}
                            </p>
                        </div>
                    </div>
                    <p className="text-sm text-gray-600 mt-2">{activity.description}</p>
                </div>
                );
            })}
        </ChildSection>
    )
}

export default ActivitiesOverview;
