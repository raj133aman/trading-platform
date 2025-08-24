import React, { useEffect, useState } from 'react';
import axios from 'axios';

const CompanyProfileModal = ({ symbol, onClose }) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [profile, setProfile] = useState(null);

  useEffect(() => {
    if (!symbol) return;
    setLoading(true);
    setError('');
    setProfile(null);
    // Always strip .L for backend API
    const baseSymbol = symbol.endsWith('.L') ? symbol.replace('.L', '') : symbol;
    const fetchProfile = () => {
      setLoading(true);
      setError('');
      setProfile(null);
      axios.get(`${process.env.REACT_APP_API_URL || 'http://localhost:8000'}/api/v1/market-data/company-profile/?symbol=${baseSymbol}`)
        .then(res => setProfile(res.data))
        .catch(() => setError('Failed to fetch company profile.'))
        .finally(() => setLoading(false));
    };
    fetchProfile();
    const interval = setInterval(fetchProfile, 25000);
    return () => clearInterval(interval);
  }, [symbol]);

  if (!symbol) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-40">
      <div className="bg-white dark:bg-gray-900 rounded-lg shadow-lg max-w-lg w-full p-6 relative">
        <button className="absolute top-2 right-2 text-gray-500 hover:text-gray-800" onClick={onClose}>&times;</button>
        <h2 className="text-2xl font-bold mb-4">Company Profile</h2>
        {loading && <div className="text-center py-8">Loading...</div>}
        {error && <div className="text-red-500 text-center py-8">{error}</div>}
        {profile && (
          <div className="max-h-[60vh] overflow-y-auto pr-2">
            <div className="text-xl font-bold mb-4">{profile.name}</div>
            <div className="flex flex-wrap gap-2 mb-4">
              <div className="bg-gray-100 dark:bg-gray-800 rounded p-2 shadow min-w-[120px] flex-1"><span className="font-semibold">Symbol:</span> {profile.symbol}</div>
              {/* Current Price with color */}
              <div className={`bg-gray-100 dark:bg-gray-800 rounded p-2 shadow min-w-[120px] flex-1`}>
                <span className="font-semibold">Current Price:</span> 
                <span className={profile.today_change > 0 ? 'text-green-600' : profile.today_change < 0 ? 'text-red-600' : ''}>
                  {profile.price ?? 'N/A'}
                </span>
              </div>
              <div className="bg-gray-100 dark:bg-gray-800 rounded p-2 shadow min-w-[120px] flex-1"><span className="font-semibold">P/E Ratio:</span> {profile.pe_ratio}</div>
              <div className="bg-gray-100 dark:bg-gray-800 rounded p-2 shadow min-w-[120px] flex-1"><span className="font-semibold">P/B Ratio:</span> {profile.pb_ratio}</div>
              <div className="bg-gray-100 dark:bg-gray-800 rounded p-2 shadow min-w-[120px] flex-1"><span className="font-semibold">Dividend Yield:</span> {profile.dividend_yield}</div>
              <div className="bg-gray-100 dark:bg-gray-800 rounded p-2 shadow min-w-[120px] flex-1"><span className="font-semibold">Volume:</span> {profile.volume ?? 'N/A'}</div>
              <div className="bg-gray-100 dark:bg-gray-800 rounded p-2 shadow min-w-[120px] flex-1"><span className="font-semibold">52 Week High:</span> {profile['52_week_high'] ?? 'N/A'}</div>
              <div className="bg-gray-100 dark:bg-gray-800 rounded p-2 shadow min-w-[120px] flex-1"><span className="font-semibold">52 Week Low:</span> {profile['52_week_low'] ?? 'N/A'}</div>
              {/* Today's Change with color */}
              <div className={`bg-gray-100 dark:bg-gray-800 rounded p-2 shadow min-w-[120px] flex-1`}>
                <span className="font-semibold">Today's Change:</span> 
                <span className={profile.today_change > 0 ? 'text-green-600' : profile.today_change < 0 ? 'text-red-600' : ''}>
                  {profile.today_change !== undefined && profile.today_change !== null ? (profile.today_change > 0 ? '+' : '') + profile.today_change.toFixed(2) : 'N/A'}
                  {profile.today_change_percent !== undefined && profile.today_change_percent !== null ? ` (${profile.today_change_percent > 0 ? '+' : ''}${profile.today_change_percent.toFixed(2)}%)` : ''}
                </span>
              </div>
            </div>
            <div className="bg-gray-50 dark:bg-gray-700 rounded p-3 shadow w-full"><span className="font-semibold">Description:</span> {profile.description}</div>
            {/* Add more fields as needed */}
          </div>
        )}
      </div>
    </div>
  );
};

export default CompanyProfileModal; 