import { useState, useEffect } from 'react';
import { authAPI } from '../services/api';

export const useUserStats = () => {
  const [userStats, setUserStats] = useState({
    totalTrades: 0,
    successfulTrades: 0,
    totalPortfolioValue: 0,
    initialInvestment: 100000,
    profitLoss: 0,
    profitLossPercentage: 0,
    activePositions: 0,
    totalStocks: 0,
    accountAge: '0 days',
    lastLogin: 'Never',
    loginStreak: 0,
    riskScore: 0,
    experiencePoints: 0,
    level: 'Beginner',
    nextLevel: 'Intermediate',
    progressToNextLevel: 0
  });
  
  const [recentActivity, setRecentActivity] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchUserStats = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Try to fetch real data from API
      const statsResponse = await authAPI.getUserStats();
      const activityResponse = await authAPI.getRecentActivity();
      
      if (statsResponse.data) {
        setUserStats(statsResponse.data);
      }
      
      if (activityResponse.data) {
        setRecentActivity(activityResponse.data);
      }
    } catch (err) {
      console.warn('Failed to fetch user stats, using mock data:', err);
      // Fallback to mock data if API is not available
      setUserStats({
        totalTrades: 47,
        successfulTrades: 32,
        totalPortfolioValue: 125000,
        initialInvestment: 100000,
        profitLoss: 25000,
        profitLossPercentage: 25,
        activePositions: 8,
        totalStocks: 12,
        accountAge: '2 months',
        lastLogin: '2 hours ago',
        loginStreak: 15,
        riskScore: 7.2,
        experiencePoints: 1250,
        level: 'Intermediate',
        nextLevel: 'Advanced',
        progressToNextLevel: 75
      });
      
      setRecentActivity([
        { type: 'trade', action: 'Bought 50 shares of AAPL', time: '2 hours ago', amount: '+$7,500' },
        { type: 'trade', action: 'Sold 30 shares of TSLA', time: '1 day ago', amount: '+$2,100' },
        { type: 'login', action: 'Logged in from New York', time: '2 days ago', amount: '' },
        { type: 'portfolio', action: 'Portfolio value updated', time: '3 days ago', amount: '+$1,200' },
        { type: 'learning', action: 'Completed "Risk Management" course', time: '1 week ago', amount: '+50 XP' },
      ]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUserStats();
  }, []);

  const refreshStats = () => {
    fetchUserStats();
  };

  return {
    userStats,
    recentActivity,
    loading,
    error,
    refreshStats
  };
};


