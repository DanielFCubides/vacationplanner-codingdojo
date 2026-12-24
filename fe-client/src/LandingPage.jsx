import React from 'react';
import lockLogo from './assets/LockLogo.png';
import authService from './services/authService.js';
import { FEATURE_FLAGS } from './config/featureFlags.js';

// Only what the launch ships (plans/production-and-billing-plan.md, PR 5.8).
const FEATURES = [
  { icon: '🗺️', title: 'Trips', text: 'Set a destination and dates, then follow each Trip from planning to completed.' },
  { icon: '✈️', title: 'Flights', text: 'Keep every flight with its airports, times, stops and price.' },
  { icon: '🏨', title: 'Accommodations', text: 'Track hotels, Airbnbs, hostels and resorts with check-in, check-out and totals.' },
  { icon: '🎟️', title: 'Activities', text: 'Schedule tours, shows and dinners by date and category.' },
  { icon: '💰', title: 'Budget', text: 'Set a budget and see what is spent and what remains as you confirm bookings.' },
];

const PLAN_INCLUDES = [
  'Every feature, with no credit card needed for the Trial',
  'One plan: unlimited Trips, Flights, Accommodations, Activities and Budget',
  'Cancel anytime; access lasts until the end of the paid month',
  'If you stop paying, you can still view and delete your Trips',
];

const LandingPage = () => {
  const billingEnabled = FEATURE_FLAGS.BILLING_ENABLED;

  const handleGetStarted = () => {

    authService.initiateStandardFlow().then(result => {
      if (result.success && result.url) {
        window.location.replace(result.url);
      } else {
        console.error('❌ Failed to get redirect URL:', result);
      }
    }).catch(err => {
      console.error('❌ Failed to initiate kc flow:', err);
      alert('Error: ' + err.message);
    });
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 relative overflow-hidden">
      {/* Background decorative elements */}
      <div className="absolute top-0 left-0 w-96 h-96 transform -translate-x-1/2 -translate-y-1/2 pointer-events-none">
        <div className="w-full h-full bg-blue-400 rounded-full opacity-20 blur-3xl"></div>
      </div>
      <div className="absolute bottom-0 right-0 w-96 h-96 transform translate-x-1/3 translate-y-1/3 pointer-events-none">
        <div className="w-full h-full bg-blue-400 rounded-full opacity-20 blur-3xl"></div>
      </div>

      {/* Main Content */}
      <div className="relative z-10 w-full max-w-5xl mx-auto px-4 sm:px-8 py-12 text-center">
        {billingEnabled && (
          <nav className="flex justify-end mb-6">
            <a href="#pricing" className="text-sm font-semibold text-blue-600 hover:text-blue-700">
              Pricing
            </a>
          </nav>
        )}

        {/* Logo and Title */}
        <div className="mb-12">
          <div className="inline-flex items-center justify-center w-24 h-24 bg-gradient-to-br from-blue-500 to-blue-600 rounded-2xl shadow-2xl mb-6 transform hover:scale-105 transition-transform">
            <img src={lockLogo} alt="Vacation Planner Logo" className="w-16 h-16" />
          </div>

          <h1 className="text-4xl sm:text-5xl md:text-6xl font-bold text-gray-900 mb-4">
            Vacation Planner
          </h1>

          <p className="text-lg sm:text-xl md:text-2xl text-gray-600 max-w-2xl mx-auto">
            Plan your trip in one place: flights, places to stay, activities and the budget that ties them together.
          </p>
        </div>

        {/* Features */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 mb-12">
          {FEATURES.map(feature => (
            <div key={feature.title} className="bg-white rounded-xl p-5 shadow-lg hover:shadow-xl transition-shadow">
              <div className="text-4xl mb-3">{feature.icon}</div>
              <h3 className="text-lg font-semibold text-gray-800 mb-2">{feature.title}</h3>
              <p className="text-gray-600 text-sm">{feature.text}</p>
            </div>
          ))}
        </div>

        {/* CTA Button */}
        <div className="space-y-4">
          <button
            onClick={handleGetStarted}
            className="px-12 py-4 bg-gradient-to-r from-blue-500 to-blue-600 text-white text-lg font-semibold rounded-lg shadow-lg hover:from-blue-600 hover:to-blue-700 transform hover:scale-105 transition-all duration-200"
          >
            Start Planning
          </button>

          <p className="text-gray-500 text-sm">
            {billingEnabled
              ? 'Your 30-day free Trial starts when you first sign in. No credit card needed.'
              : 'Sign in securely with your account to get started'}
          </p>
        </div>

        {/* Pricing */}
        {billingEnabled && (
          <section id="pricing" className="mt-16 scroll-mt-8">
            <h2 className="text-3xl font-bold text-gray-900 mb-2">Simple pricing</h2>
            <p className="text-gray-600 mb-8">One plan with everything. Try it free first.</p>

            <div className="max-w-md mx-auto bg-white rounded-2xl shadow-xl p-6 sm:p-8 text-left border border-blue-100">
              <p className="text-sm font-semibold uppercase tracking-wide text-blue-600">30-day free Trial</p>
              <p className="mt-2 flex items-baseline gap-2">
                <span className="text-5xl font-bold text-gray-900">$2</span>
                <span className="text-gray-600">/ month after the Trial</span>
              </p>
              <p className="mt-1 text-sm text-gray-500">USD, plus applicable tax.</p>

              <ul className="mt-6 space-y-3">
                {PLAN_INCLUDES.map(item => (
                  <li key={item} className="flex gap-3 text-sm text-gray-700">
                    <span className="text-green-500" aria-hidden="true">✓</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>

              <button
                onClick={handleGetStarted}
                className="mt-8 w-full py-3 bg-gradient-to-r from-blue-500 to-blue-600 text-white font-semibold rounded-lg shadow hover:from-blue-600 hover:to-blue-700 transition-colors"
              >
                Start your free Trial
              </button>
            </div>
          </section>
        )}

        {/* Info Section */}
        <div className="mt-16 pt-8 border-t border-gray-200">
          <div className="flex flex-wrap justify-center gap-x-8 gap-y-3 text-sm text-gray-600">
            {billingEnabled && (
              <>
                <div className="flex items-center gap-2">
                  <span className="text-green-500">✓</span>
                  <span>30 days free</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-green-500">✓</span>
                  <span>No credit card for the Trial</span>
                </div>
              </>
            )}
            <div className="flex items-center gap-2">
              <span className="text-green-500">✓</span>
              <span>Secure sign-in</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default LandingPage;
