import React from 'react';
import { TRAVELER_ROLE_OPTIONS } from '../../config/tripOptions';

interface TeamStepProps {
    data: {
        name?: string;
        email?: string;
        role?: string;
    };
    onChange: (field: string, value: any) => void;
}

const TeamStep: React.FC<TeamStepProps> = ({ data, onChange }) => {
    return (
        <div className="space-y-6">
            <div>
                <h2 className="text-2xl font-bold text-gray-800 mb-2">Team</h2>
                <p className="text-gray-600">Add travelers to your trip (optional)</p>
            </div>

            {/* Traveler Name */}
            <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                    Traveler Name
                </label>
                <input
                    type="text"
                    value={data.name || ''}
                    onChange={(e) => onChange('name', e.target.value)}
                    placeholder="e.g., John Doe"
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
            </div>

            {/* Email and Role Row */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* Email */}
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                        Email
                    </label>
                    <input
                        type="email"
                        value={data.email || ''}
                        onChange={(e) => onChange('email', e.target.value)}
                        placeholder="john@example.com"
                        className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    />
                </div>

                {/* Access Dropdown */}
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                        Access
                    </label>
                    <select
                        value={data.role || 'viewer'}
                        onChange={(e) => onChange('role', e.target.value)}
                        className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    >
                        {TRAVELER_ROLE_OPTIONS.map(({ value, label }) => (
                            <option key={value} value={value}>{label}</option>
                        ))}
                    </select>
                </div>
            </div>

            <p className="text-sm text-gray-600">
                You're on the Team already as Trip owner. Fill in both name and email to add a
                traveler, or leave both empty. Adding a traveler shares the Trip with them: they can
                open it when they sign in with that verified email.
            </p>
        </div>
    );
};

export default TeamStep;
