import React, { useState } from 'react';
import axios from 'axios';
import { Plus, Minus, DollarSign } from 'lucide-react';

const FundManagement = ({ onFundUpdate }) => {
  const [amount, setAmount] = useState('');
  const [transactionType, setTransactionType] = useState('DEPOSIT');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!amount || parseFloat(amount) <= 0) {
      setError('Please enter a valid amount');
      return;
    }

    try {
      setLoading(true);
      setError('');
      setMessage('');

      const response = await axios.post(
        `${process.env.REACT_APP_API_URL || 'http://localhost:8000'}/api/v1/trading/funds/manage/`,
        {
          amount: parseFloat(amount),
          transaction_type: transactionType
        },
        {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`,
            'Content-Type': 'application/json'
          }
        }
      );

      if (response.data.success) {
        setMessage(response.data.message);
        setAmount('');
        
        // Notify parent component to refresh data
        if (onFundUpdate) {
          onFundUpdate();
        }
      } else {
        setError(response.data.error || 'Transaction failed');
      }

    } catch (err) {
      console.error('Fund management error:', err);
      setError(err.response?.data?.error || 'Transaction failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700 p-6">
      <div className="flex items-center mb-4">
        <DollarSign className="h-6 w-6 text-primary-600 mr-2" />
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Fund Management</h3>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {/* Transaction Type Selection */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Transaction Type
          </label>
          <div className="flex space-x-4">
            <label className="flex items-center">
              <input
                type="radio"
                name="transactionType"
                value="DEPOSIT"
                checked={transactionType === 'DEPOSIT'}
                onChange={(e) => setTransactionType(e.target.value)}
                className="mr-2 text-primary-600"
              />
              <span className="flex items-center text-green-600">
                <Plus className="h-4 w-4 mr-1" />
                Deposit
              </span>
            </label>
            <label className="flex items-center">
              <input
                type="radio"
                name="transactionType"
                value="WITHDRAW"
                checked={transactionType === 'WITHDRAW'}
                onChange={(e) => setTransactionType(e.target.value)}
                className="mr-2 text-primary-600"
              />
              <span className="flex items-center text-red-600">
                <Minus className="h-4 w-4 mr-1" />
                Withdraw
              </span>
            </label>
          </div>
        </div>

        {/* Amount Input */}
        <div>
          <label htmlFor="amount" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Amount (£)
          </label>
          <div className="relative">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
              <span className="text-gray-500 dark:text-gray-400 sm:text-sm">£</span>
            </div>
            <input
              type="number"
              id="amount"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              placeholder="0.00"
              min="0.01"
              step="0.01"
              className="block w-full pl-8 pr-12 py-2 border border-gray-300 dark:border-gray-600 rounded-md focus:ring-primary-500 focus:border-primary-500 text-gray-900 dark:text-white dark:bg-gray-700 placeholder-gray-400 dark:placeholder-gray-500"
              required
            />
          </div>
        </div>

        {/* Submit Button */}
        <button
          type="submit"
          disabled={loading || !amount}
          className={`w-full flex justify-center items-center py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white ${
            loading || !amount
              ? 'bg-gray-400 cursor-not-allowed'
              : transactionType === 'DEPOSIT'
              ? 'bg-green-600 hover:bg-green-700'
              : 'bg-red-600 hover:bg-red-700'
          }`}
        >
          {loading ? (
            <>
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
              Processing...
            </>
          ) : (
            <>
              {transactionType === 'DEPOSIT' ? (
                <Plus className="h-4 w-4 mr-2" />
              ) : (
                <Minus className="h-4 w-4 mr-2" />
              )}
              {transactionType === 'DEPOSIT' ? 'Deposit' : 'Withdraw'} Funds
            </>
          )}
        </button>
      </form>

      {/* Messages */}
      {message && (
        <div className="mt-4 p-3 bg-green-100 dark:bg-green-900 text-green-700 dark:text-green-300 rounded-md">
          {message}
        </div>
      )}

      {error && (
        <div className="mt-4 p-3 bg-red-100 dark:bg-red-900 text-red-700 dark:text-red-300 rounded-md">
          {error}
        </div>
      )}


    </div>
  );
};

export default FundManagement; 