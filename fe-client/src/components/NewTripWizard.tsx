import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { tripService } from '../services/TripService';
import { useAuth } from '../hooks/useAuth';
import { nightsBetween, toLocalDateString } from '../utils/formatDate';
import { initialsFor } from '../utils/team.ts';
import { NewTripForm, filledFlights, findProblem, hasActivity, hasStay } from '../utils/newTripChecks.ts';

// Import step components
import OverviewStep from './wizard-steps/OverviewStep';
import FlightsStep, { emptyFlight } from './wizard-steps/FlightsStep';
import StaysStep from './wizard-steps/StaysStep';
import ActivitiesStep from './wizard-steps/ActivitiesStep';
import BudgetStep from './wizard-steps/BudgetStep';
import TeamStep from './wizard-steps/TeamStep';

// Step configuration
const STEPS = [
    { id: 'overview', label: 'Overview', component: OverviewStep },
    { id: 'flights', label: 'Flights', component: FlightsStep },
    { id: 'stays', label: 'Stays', component: StaysStep },
    { id: 'activities', label: 'Activities', component: ActivitiesStep },
    { id: 'budget', label: 'Budget', component: BudgetStep },
    { id: 'team', label: 'Team', component: TeamStep },
];

const NewTripWizard = () => {
    const navigate = useNavigate();
    const { user } = useAuth();
    const [currentStep, setCurrentStep] = useState(0);
    const [formData, setFormData] = useState<NewTripForm>({
        overview: {
            name: '',
            destination: '',
            startDate: '',
            endDate: '',
        },
        flights: [emptyFlight()],
        stays: {
            name: '',
            type: '',
            checkIn: '',
            checkOut: '',
            pricePerNight: '',
        },
        activities: {
            name: '',
            date: '',
            category: '',
            cost: '',
        },
        budget: {
            totalBudget: '',
        },
        team: {
            name: '',
            email: '',
            role: '',
        },
    });

    // Handle field changes
    const handleFieldChange = (field: string, value: any) => {
        const stepId = STEPS[currentStep].id;

        // The flights step passes the full updated array directly
        if (stepId === 'flights') {
            setFormData(prev => ({ ...prev, flights: value }));
            return;
        }

        setFormData(prev => ({
            ...prev,
            [stepId]: {
                ...prev[stepId],
                [field]: value,
            },
        }));
    };

    // Navigation handlers
    const goToNextStep = () => {
        if (currentStep < STEPS.length - 1) {
            setCurrentStep(prev => prev + 1);
        }
    };

    const goToPreviousStep = () => {
        if (currentStep > 0) {
            setCurrentStep(prev => prev - 1);
        }
    };

    // Save trip
    const handleSaveTrip = async () => {
        // Say what would stop the save and go back to the step that fixes it.
        const problem = findProblem(formData, user?.email);
        if (problem) {
            alert(problem.message);
            setCurrentStep(STEPS.findIndex(s => s.id === problem.stepId));
            return;
        }

        try {
            // Date inputs already give YYYY-MM-DD, which the backend expects;
            // an empty Trip or activity date means today.
            const dateOrToday = (d: string): string => d || toLocalDateString();

            // Parse budget value
            const totalBudget = formData.budget.totalBudget
                ? parseFloat(formData.budget.totalBudget) 
                : 0;
            
            // Create flights array from all filled-in flight entries
            const flights = filledFlights(formData)
                .map((f, i) => ({
                    id: `flight_${Date.now()}_${i}`,
                    airline: f.airline,
                    flightNumber: f.flightNumber,
                    departure: {
                        airport: f.departureAirport,
                        city: f.departureAirport,
                        time: new Date(f.departureTime),
                    },
                    arrival: {
                        airport: f.arrivalAirport,
                        city: f.arrivalAirport,
                        time: new Date(f.arrivalTime),
                    },
                    duration: '1',
                    stops: 0,
                    price: 0,
                    cabinClass: 'Economy',
                    status: 'pending' as const,
                }));
            
            // Create accommodations array if accommodation data exists
            const accommodations = [];
            if (hasStay(formData)) {
                const { checkIn, checkOut } = formData.stays;
                const pricePerNight = parseFloat(formData.stays.pricePerNight);
                
                accommodations.push({
                    id: `accommodation_${Date.now()}`,
                    name: formData.stays.name,
                    type: (formData.stays.type || 'hotel') as 'hotel' | 'airbnb' | 'hostel' | 'resort',
                    image: '',
                    checkIn,
                    checkOut,
                    pricePerNight: pricePerNight,
                    totalPrice: pricePerNight * nightsBetween(checkIn, checkOut),
                    rating: 0,
                    amenities: [],
                    status: 'pending' as const,
                });
            }
            
            // Create activities array if activity data exists
            const activities = [];
            if (hasActivity(formData)) {
                const activityCost = formData.activities.cost 
                    ? parseFloat(formData.activities.cost) 
                    : 0;
                
                activities.push({
                    id: `activity_${Date.now()}`,
                    name: formData.activities.name,
                    date: dateOrToday(formData.activities.date),
                    cost: activityCost,
                    status: 'pending' as const,
                    category: formData.activities.category,
                    description: '',
                });
            }
            
            // Create travelers array if traveler data exists
            const travelerName = formData.team.name.trim();
            const travelers = [];
            if (travelerName) {
                travelers.push({
                    id: `traveler_${Date.now()}`,
                    name: travelerName,
                    email: formData.team.email.trim(),
                    role: (formData.team.role || 'viewer') as 'editor' | 'viewer',
                    avatar: initialsFor(travelerName),
                });
            }
            
            // Prepare trip data for the service
            const tripData = {
                name: formData.overview.name.trim() || 'Untitled Trip',
                destination: formData.overview.destination.trim() || 'TBD',
                startDate: dateOrToday(formData.overview.startDate),
                endDate: dateOrToday(formData.overview.endDate),
                status: 'planning' as const,
                travelers: travelers,
                flights: flights,
                accommodations: accommodations,
                activities: activities,
                budget: {
                    total: totalBudget,
                    spent: 0,
                    categories: [],
                },
            };

            // Call the service to create trip
            const createdTrip = await tripService.createTrip(tripData);
            
            console.log('✅ Trip created:', createdTrip);
            
            // Navigate to dashboard or trip details
            navigate('/dashboard');
        } catch (error) {
            console.error('❌ Error creating trip:', error);
            alert('Failed to create trip. Please try again.');
        }
    };

    // Render current step component
    const CurrentStepComponent = STEPS[currentStep].component;
    const currentStepData = formData[STEPS[currentStep].id as keyof typeof formData] as any;

    return (
        <div className="min-h-screen bg-gray-50 py-8">
            <div className="max-w-3xl mx-auto px-4">
                {/* Header */}
                <div className="mb-8">
                    <h1 className="text-3xl font-bold text-gray-900">Create New Trip</h1>
                    <p className="text-gray-600 mt-2">
                        Step {currentStep + 1} of {STEPS.length}: {STEPS[currentStep].label}
                    </p>
                </div>

                {/* Progress Bar */}
                <div className="mb-8">
                    <div className="flex items-center justify-between mb-2">
                        {STEPS.map((step, index) => (
                            <div 
                                key={step.id}
                                className={`flex-1 ${index !== STEPS.length - 1 ? 'mr-2' : ''}`}
                            >
                                <div 
                                    className={`h-2 rounded-full ${
                                        index <= currentStep 
                                            ? 'bg-blue-600' 
                                            : 'bg-gray-300'
                                    }`}
                                />
                            </div>
                        ))}
                    </div>
                    <div className="flex justify-between text-xs text-gray-600">
                        {STEPS.map(step => (
                            <span key={step.id}>{step.label}</span>
                        ))}
                    </div>
                </div>

                {/* Form Card */}
                <div className="bg-white rounded-lg shadow-md p-8 mb-6">
                    <CurrentStepComponent 
                        data={currentStepData}
                        onChange={handleFieldChange}
                    />
                </div>

                {/* Navigation Buttons */}
                <div className="flex justify-between items-center">
                    <button
                        onClick={() => navigate('/dashboard')}
                        className="px-6 py-2 text-gray-600 hover:text-gray-800 font-medium"
                    >
                        Cancel
                    </button>
                    
                    <div className="flex gap-3">
                        {currentStep > 0 && (
                            <button
                                onClick={goToPreviousStep}
                                className="px-6 py-2 border border-gray-300 rounded-lg text-gray-700 hover:bg-gray-50 font-medium"
                            >
                                Previous
                            </button>
                        )}
                        
                        {currentStep < STEPS.length - 1 ? (
                            <button
                                onClick={goToNextStep}
                                className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 font-medium"
                            >
                                Next
                            </button>
                        ) : (
                            <button
                                onClick={handleSaveTrip}
                                className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 font-medium"
                            >
                                Save Trip
                            </button>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default NewTripWizard;
