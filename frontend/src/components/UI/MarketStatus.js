import React, { useState, useEffect } from 'react';
import { Bell, Clock, Calendar, TrendingUp, TrendingDown, AlertCircle, CheckCircle } from 'lucide-react';

// Helper to get London time
const getLondonTime = () => {
  const now = new Date();
  const utc = now.getTime() + now.getTimezoneOffset() * 60000;
  
  // Check if we're in BST (British Summer Time)
  const startBST = new Date(now.getFullYear(), 2, 31);
  startBST.setDate(31 - (startBST.getDay() || 7) + 7);
  const endBST = new Date(now.getFullYear(), 9, 31);
  endBST.setDate(31 - (endBST.getDay() || 7));
  
  let offset = 0;
  if (now >= startBST && now < endBST) {
    offset = 1; // BST
  }
  
  return new Date(utc + 3600000 * offset);
};

// Helper to check if UK market is open
function isUkMarketOpen() {
  const londonTime = getLondonTime();
  const day = londonTime.getDay();
  const hour = londonTime.getHours();
  const minute = londonTime.getMinutes();
  
  // Market closed on weekends
  if (day === 0 || day === 6) return false;
  
  // Market hours: 8:00 - 16:30 (4:30 PM)
  if (hour < 8) return false;
  if (hour === 16 && minute >= 30) return false;
  if (hour > 16) return false;
  
  return true;
}

// Helper to get next market open time
const getNextOpenTime = (londonTime) => {
  const nextOpen = new Date(londonTime);
  nextOpen.setHours(8, 0, 0, 0);
  
  // If it's already past 8 AM today, get next business day
  if (londonTime.getHours() >= 8) {
    nextOpen.setDate(nextOpen.getDate() + 1);
    // Skip weekends
    while (nextOpen.getDay() === 0 || nextOpen.getDay() === 6) {
      nextOpen.setDate(nextOpen.getDate() + 1);
    }
  }
  
  return nextOpen;
};

// Helper to get next market close time
const getNextCloseTime = (londonTime) => {
  const nextClose = new Date(londonTime);
  nextClose.setHours(16, 30, 0, 0);
  
  // If it's already past 4:30 PM today, get next business day
  if (londonTime.getHours() > 16 || (londonTime.getHours() === 16 && londonTime.getMinutes() >= 30)) {
    nextClose.setDate(nextClose.getDate() + 1);
    // Skip weekends
    while (nextClose.getDay() === 0 || nextClose.getDay() === 6) {
      nextClose.setDate(nextClose.getDate() + 1);
    }
  }
  
  return nextClose;
};

// Helper to format time difference
const formatTimeDifference = (targetTime, currentTime) => {
  const diff = targetTime - currentTime;
  const hours = Math.floor(diff / (1000 * 60 * 60));
  const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
  
  if (hours > 0) {
    return `${hours}h ${minutes}m`;
  }
  return `${minutes}m`;
};

// Helper to format time
const formatTime = (date) => {
  if (!date) return '--:--';
  return date.toLocaleTimeString('en-GB', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false
  });
};

const MarketStatus = ({ variant = 'compact', className = '' }) => {
  const [ukMarketOpen, setUkMarketOpen] = useState(false);
  const [marketStatusText, setMarketStatusText] = useState('');
  const [currentTime, setCurrentTime] = useState(new Date());
  const [showDetails, setShowDetails] = useState(false);

  useEffect(() => {
    const updateMarketStatus = () => {
      const londonTime = getLondonTime();
      const isOpen = isUkMarketOpen();
      
      let statusText = '';
      if (isOpen) {
        const nextCloseTime = getNextCloseTime(londonTime);
        const timeUntilClose = formatTimeDifference(nextCloseTime, londonTime);
        statusText = `Closes ${formatTime(nextCloseTime)} (${timeUntilClose})`;
      } else {
        const nextOpenTime = getNextOpenTime(londonTime);
        const timeUntilOpen = formatTimeDifference(nextOpenTime, londonTime);
        statusText = `Opens ${formatTime(nextOpenTime)} (${timeUntilOpen})`;
      }
      
      setUkMarketOpen(isOpen);
      setMarketStatusText(statusText);
    };

    // Update immediately
    updateMarketStatus();
    
    // Update every minute
    const interval = setInterval(updateMarketStatus, 60000);
    return () => clearInterval(interval);
  }, []);

  // Update current time
  useEffect(() => {
    const timeInterval = setInterval(() => {
      setCurrentTime(getLondonTime());
    }, 1000);
    return () => clearInterval(timeInterval);
  }, []);

  if (variant === 'compact') {
    return (
      <div className={`flex items-center space-x-2 ${className}`}>
        <div className={`relative p-2 rounded-full transition-all duration-300 ${
          ukMarketOpen 
            ? 'bg-green-100 dark:bg-green-900/30 ring-2 ring-green-200 dark:ring-green-800' 
            : 'bg-red-100 dark:bg-red-900/30 ring-2 ring-red-200 dark:ring-red-800'
        }`}>
          <Bell className={`h-4 w-4 ${
            ukMarketOpen ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'
          }`} />
          {ukMarketOpen && (
            <div className="absolute -top-1 -right-1 w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
          )}
        </div>
        
        <div className="text-xs">
          <div className="font-medium">
            {ukMarketOpen ? (
              <span className="text-green-700 dark:text-green-300">Market Open</span>
            ) : (
              <span className="text-red-700 dark:text-red-300">Market Closed</span>
            )}
          </div>
          <div className="text-gray-500 dark:text-gray-400">
            {marketStatusText}
          </div>
        </div>
      </div>
    );
  }

  if (variant === 'detailed') {
    return (
      <div className={`bg-white dark:bg-gray-800 rounded-xl border border-gray-200/60 dark:border-gray-700/60 shadow-sm p-6 ${className}`}>
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Market Status</h3>
          <div className={`flex items-center space-x-2 px-3 py-1.5 rounded-full ${
            ukMarketOpen 
              ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300' 
              : 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-300'
          }`}>
            {ukMarketOpen ? (
              <CheckCircle className="w-4 h-4" />
            ) : (
              <AlertCircle className="w-4 h-4" />
            )}
            <span className="text-sm font-medium">
              {ukMarketOpen ? 'Open' : 'Closed'}
            </span>
          </div>
        </div>

        <div className="space-y-4">
          {/* Current Time */}
          <div className="flex items-center space-x-3 p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
            <Clock className="w-5 h-5 text-gray-500" />
            <div>
              <p className="text-sm font-medium text-gray-900 dark:text-white">
                Current Time (London)
              </p>
              <p className="text-lg font-mono text-gray-600 dark:text-gray-400">
                {currentTime.toLocaleTimeString('en-GB', { 
                  hour: '2-digit', 
                  minute: '2-digit',
                  second: '2-digit',
                  hour12: false 
                })}
              </p>
            </div>
          </div>

          {/* Market Hours */}
          <div className="flex items-center space-x-3 p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
            <Calendar className="w-5 h-5 text-gray-500" />
            <div>
              <p className="text-sm font-medium text-gray-900 dark:text-white">
                Trading Hours
              </p>
              <p className="text-sm text-gray-600 dark:text-gray-400">
                Monday - Friday, 8:00 AM - 4:30 PM (GMT/BST)
              </p>
            </div>
          </div>

          {/* Status Details */}
          <div className="flex items-center space-x-3 p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
            {ukMarketOpen ? (
              <TrendingUp className="w-5 h-5 text-green-500" />
            ) : (
              <TrendingDown className="w-5 h-5 text-red-500" />
            )}
            <div>
              <p className="text-sm font-medium text-gray-900 dark:text-white">
                {ukMarketOpen ? 'Next Close' : 'Next Open'}
              </p>
              <p className="text-sm text-gray-600 dark:text-gray-400">
                {marketStatusText}
              </p>
            </div>
          </div>
        </div>

        {/* Market Status Indicator */}
        <div className="mt-4 p-3 rounded-lg border-2 border-dashed border-gray-200 dark:border-gray-600">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-gray-600 dark:text-gray-400">
              Live Status
            </span>
            <div className="flex items-center space-x-2">
              <div className={`w-3 h-3 rounded-full ${
                ukMarketOpen ? 'bg-green-500' : 'bg-red-500'
              } animate-pulse`}></div>
              <span className={`text-sm font-medium ${
                ukMarketOpen ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'
              }`}>
                {ukMarketOpen ? 'Active' : 'Inactive'}
              </span>
            </div>
          </div>
        </div>
      </div>
    );
  }

  // Default variant (inline)
  return (
    <div className={`inline-flex items-center space-x-2 ${className}`}>
      <div className={`relative p-1.5 rounded-full transition-all duration-300 ${
        ukMarketOpen 
          ? 'bg-green-100 dark:bg-green-900/30' 
          : 'bg-red-100 dark:bg-red-900/30'
      }`}>
        <Bell className={`h-4 w-4 ${
          ukMarketOpen ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'
        }`} />
        {ukMarketOpen && (
          <div className="absolute -top-0.5 -right-0.5 w-1.5 h-1.5 bg-green-500 rounded-full animate-pulse"></div>
        )}
      </div>
      
      <span className={`text-sm font-medium ${
        ukMarketOpen ? 'text-green-700 dark:text-green-300' : 'text-red-700 dark:text-red-300'
      }`}>
        {ukMarketOpen ? 'Open' : 'Closed'}
      </span>
    </div>
  );
};

export default MarketStatus; 