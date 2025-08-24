import React, { useState, useEffect } from 'react';
import StockSearch from '../../components/Research/StockSearch';
import { tradingAPI, handleAPIError, handleAPISuccess } from '../../services/api';

import { 
  X, 
  BarChart3,
  TrendingUp,
  TrendingDown,
  Activity,
  Plus,
  Edit3,
  Trash2
} from 'lucide-react';

function Modal({ open, title, children, onClose }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50 backdrop-blur-sm">
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-2xl p-6 min-w-[400px] max-w-md w-full relative border border-gray-200 dark:border-gray-700">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold text-gray-900 dark:text-white">{title}</h2>
          <button 
            className="p-2 text-gray-400 hover:text-gray-600 dark:hover:text-gray-200 transition-colors duration-200" 
            onClick={onClose}
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

const Research = ({ onTradeComplete }) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [watchlists, setWatchlists] = useState([]);
  const [selectedWatchlistId, setSelectedWatchlistId] = useState(null);
  const [modal, setModal] = useState({ open: false, type: '', watchlistId: null });
  const [modalInput, setModalInput] = useState('');
  const [confirm, setConfirm] = useState({ open: false, type: '', watchlistId: null });
  const [watchlistActionLoading, setWatchlistActionLoading] = useState(false);

  // Market data state
  const [marketData, setMarketData] = useState({
    ftse100: { value: 7229.747, change: 4.81, changePercent: 0.07 },
    ftse250: { value: 18289.155, change: -167.62, changePercent: -0.91 },
    volume: { value: '2.2B', change: 1.6, changePercent: 1.6 }
  });
  const [lastUpdated, setLastUpdated] = useState(null);
  const [isMarketOpen, setIsMarketOpen] = useState(false);

  // Helper to check if UK market is open
  const checkMarketHours = () => {
    const now = new Date();
    const londonTime = new Date(now.toLocaleString("en-US", {timeZone: "Europe/London"}));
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
  };

  // Fetch market data from Celery
  const fetchMarketData = async () => {
    try {
      const marketOpen = checkMarketHours();
      setIsMarketOpen(marketOpen);
      
      console.log('Fetching market data... Market open:', marketOpen);
      const response = await fetch('http://localhost:8000/api/v1/market-data/overview/', {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        }
      });
      
      if (response.ok) {
        const data = await response.json();
        console.log('Market data received:', data);
        
        // Only update data if market is open, otherwise keep cached values
        if (marketOpen) {
          const newMarketData = {
            ftse100: data.ftse100 || { value: 7229.747, change: 4.81, changePercent: 0.07 },
            ftse250: data.ftse250 || { value: 18289.155, change: -167.62, changePercent: -0.91 },
            volume: data.volume || { value: '2.2B', change: 1.6, changePercent: 1.6 }
          };
          
          setMarketData(newMarketData);
          setLastUpdated(new Date());
          console.log('Market data updated (market open):', newMarketData);
        } else {
          console.log('Market closed - keeping cached data');
        }
      } else {
        console.error('Market data fetch failed:', response.status, response.statusText);
      }
    } catch (error) {
      console.error('Market data fetch error:', error);
      // Keep existing data if fetch fails
    }
  };

  // Auto-update market data every 30 seconds (reduced frequency)
  useEffect(() => {
    fetchMarketData(); // Initial fetch
    
    const interval = setInterval(() => {
      fetchMarketData();
    }, 30000); // 30 seconds instead of 5 seconds

    return () => clearInterval(interval);
  }, []);

  // Load watchlists
  useEffect(() => {
    const load = async () => {
      try {
        const res = await tradingAPI.getWatchlists();
        const data = Array.isArray(res.data) ? res.data : (res.data.results || []);
        setWatchlists(data);
        if (data.length > 0) {
          setSelectedWatchlistId(prev => prev ?? data[0].id);
        }
      } catch (err) {
        setError(handleAPIError(err, 'Failed to load watchlists.'));
      }
    };
    load();
  }, []);

  const fetchWatchlists = async () => {
    try {
      const res = await tradingAPI.getWatchlists();
      const data = Array.isArray(res.data) ? res.data : (res.data.results || []);
      setWatchlists(data);
      if (data.length > 0 && !selectedWatchlistId) setSelectedWatchlistId(data[0].id);
    } catch (err) {
      setError(handleAPIError(err, 'Failed to load watchlists.'));
    }
  };

  const addToWatchlist = async (symbol) => {
    if (!selectedWatchlistId) return;
    setWatchlistActionLoading(true);
    try {
      await tradingAPI.addToWatchlist(selectedWatchlistId, symbol);
      await fetchWatchlists();
      handleAPISuccess('Added to watchlist');
    } catch (err) {
      handleAPIError(err, 'Failed to add to watchlist.');
    } finally {
      setWatchlistActionLoading(false);
    }
  };

  const removeFromWatchlist = async (symbol) => {
    if (!selectedWatchlistId) return;
    setWatchlistActionLoading(true);
    try {
      await tradingAPI.removeFromWatchlist(selectedWatchlistId, symbol);
      await fetchWatchlists();
      handleAPISuccess('Removed from watchlist');
    } catch (err) {
      handleAPIError(err, 'Failed to remove from watchlist.');
    } finally {
      setWatchlistActionLoading(false);
    }
  };

  const openAddModal = () => { setModal({ open: true, type: 'add', watchlistId: null }); setModalInput(''); };
  const openRenameModal = (id, currentName) => { setModal({ open: true, type: 'rename', watchlistId: id }); setModalInput(currentName || ''); };
  const closeModal = () => setModal({ open: false, type: '', watchlistId: null });
  const openConfirm = (type, id) => setConfirm({ open: true, type, watchlistId: id });
  const closeConfirm = () => setConfirm({ open: false, type: '', watchlistId: null });

  const handleModalSubmit = async () => {
    if (!modalInput.trim()) return;
    try {
      if (modal.type === 'add') {
        await tradingAPI.createWatchlist({ name: modalInput.trim() });
        handleAPISuccess('Watchlist created!');
      } else if (modal.type === 'rename') {
        await tradingAPI.renameWatchlist(modal.watchlistId, modalInput.trim());
        handleAPISuccess('Watchlist renamed!');
      }
      await fetchWatchlists();
    } catch (err) {
      handleAPIError(err, 'Operation failed.');
    } finally {
      closeModal();
    }
  };

  const handleConfirmSubmit = async () => {
    try {
      if (confirm.type === 'delete') {
        await tradingAPI.deleteWatchlist(confirm.watchlistId);
        handleAPISuccess('Watchlist deleted!');
        await fetchWatchlists();
        setSelectedWatchlistId(prev => {
          const remaining = watchlists.filter(w => w.id !== confirm.watchlistId);
          return remaining.length > 0 ? remaining[0].id : null;
        });
      } else if (confirm.type === 'clear') {
        await tradingAPI.clearWatchlist(confirm.watchlistId);
        handleAPISuccess('Watchlist cleared!');
        await fetchWatchlists();
      }
    } catch (err) {
      handleAPIError(err, 'Operation failed.');
    } finally {
      closeConfirm();
    }
  };







  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-900 dark:to-gray-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="flex justify-center items-center h-96">
            <div className="text-center">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
              <p className="text-gray-600 dark:text-gray-400 font-medium">Loading research tools...</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-900 dark:to-gray-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-xl p-6">
            <div className="flex items-center space-x-3">
              <X className="h-6 w-6 text-red-600" />
              <div>
                <h3 className="text-lg font-semibold text-red-800 dark:text-red-200">Error Loading Research</h3>
                <p className="text-red-700 dark:text-red-300 mt-1">{error}</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-gray-100 dark:from-gray-900 dark:to-gray-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header Section with Market Cards */}
        <div className="mb-8">
          <div className="flex items-start justify-between">
            {/* Left side - Title */}
            <div className="flex items-center space-x-3 mb-2">
              <div className="p-3 bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700">
                <BarChart3 className="h-6 w-6 text-gray-700 dark:text-gray-300" />
              </div>
              <div>
                <h1 className="text-3xl font-extrabold tracking-tight text-gray-900 dark:text-white">Research</h1>
                <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">Real-time UK market snapshots and your curated watchlists</p>
              </div>
            </div>

            {/* Right side - Market Overview Cards */}
            <div className="flex space-x-4">
              {/* FTSE 100 Card */}
              <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4 min-w-[160px]">
                <div className="flex items-center justify-between mb-2">
                  <p className="text-xs font-medium text-gray-600 dark:text-gray-400">FTSE 100</p>
                  <div className="p-2 bg-blue-50 dark:bg-blue-900/20 rounded">
                    <TrendingUp className="h-4 w-4 text-blue-600 dark:text-blue-400" />
                  </div>
                </div>
                <p className="text-lg font-bold text-gray-900 dark:text-white mb-1">
                  {marketData.ftse100.value.toLocaleString()}
                </p>
                <div className="flex items-center space-x-1">
                  <span className={`text-xs font-medium ${marketData.ftse100.change >= 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'}`}>
                    {marketData.ftse100.change >= 0 ? '+' : ''}{marketData.ftse100.change}
                  </span>
                  <span className={`text-xs ${marketData.ftse100.changePercent >= 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'}`}>
                    {marketData.ftse100.changePercent >= 0 ? '+' : ''}{marketData.ftse100.changePercent}%
                  </span>
                </div>
              </div>

              {/* FTSE 250 Card */}
              <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4 min-w-[160px]">
                <div className="flex items-center justify-between mb-2">
                  <p className="text-xs font-medium text-gray-600 dark:text-gray-400">FTSE 250</p>
                  <div className="p-2 bg-red-50 dark:bg-red-900/20 rounded">
                    <TrendingDown className="h-4 w-4 text-red-600 dark:text-red-400" />
                  </div>
                </div>
                <p className="text-lg font-bold text-gray-900 dark:text-white mb-1">
                  {marketData.ftse250.value.toLocaleString()}
                </p>
                <div className="flex items-center space-x-1">
                  <span className={`text-xs font-medium ${marketData.ftse250.change >= 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'}`}>
                    {marketData.ftse250.change >= 0 ? '+' : ''}{marketData.ftse250.change}
                  </span>
                  <span className={`text-xs ${marketData.ftse250.changePercent >= 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'}`}>
                    {marketData.ftse250.changePercent >= 0 ? '+' : ''}{marketData.ftse250.changePercent}%
                  </span>
                </div>
              </div>

              {/* Trading Volume Card */}
              <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-4 min-w-[160px]">
                <div className="flex items-center justify-between mb-2">
                  <p className="text-xs font-medium text-gray-600 dark:text-gray-400">Trading Volume</p>
                  <div className="p-2 bg-green-50 dark:bg-green-900/20 rounded">
                    <Activity className="h-4 w-4 text-green-600 dark:text-green-400" />
                  </div>
                </div>
                <p className="text-lg font-bold text-gray-900 dark:text-white mb-1">
                  {marketData.volume.value}
                </p>
                <div className="flex items-center space-x-1">
                  <span className={`text-xs font-medium ${marketData.volume.change >= 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'}`}>
                    {marketData.volume.change >= 0 ? '+' : ''}{marketData.volume.change}%
                  </span>
                  <span className="text-gray-500 dark:text-gray-400 text-xs">vs yesterday</span>
                </div>
              </div>
            </div>
          </div>
      </div>

      {/* Main grid: Search left, Watchlist right */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-10">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          {/* Left: Search and Discover */}
          <div className="lg:col-span-8">
            <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 overflow-hidden">
              <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/50">
                <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Search Stocks</h2>
                <p className="text-sm text-gray-500 dark:text-gray-400">Find companies and add them to your active watchlist</p>
              </div>
              <div className="p-6">
                <StockSearch
                  onTradeComplete={onTradeComplete}
                  watchlist={(watchlists.find(w => w.id === selectedWatchlistId)?.stocks || []).map(s => s.symbol)}
                  toggleWatchlist={(symbol) => {
                    const selected = watchlists.find(w => w.id === selectedWatchlistId);
                    if (!selected) return;
                    const isIn = selected.stocks.some(s => s.symbol === symbol);
                    isIn ? removeFromWatchlist(symbol) : addToWatchlist(symbol);
                  }}
                  watchlistActionLoading={watchlistActionLoading}
                />
              </div>
            </div>
          </div>

          {/* Right: Watchlists (sticky) */}
          <div className="lg:col-span-4">
            <div className="lg:sticky lg:top-6 space-y-6">
              {/* Watchlist Management */}
              <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-6">
                <div className="flex items-center justify-between mb-5">
                  <div>
                    <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Watchlists</h2>
                    <p className="text-sm text-gray-500 dark:text-gray-400">Organize symbols by strategy</p>
                  </div>
                  <button onClick={openAddModal} className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm shadow-sm">
                    <Plus className="h-4 w-4" /> New
                  </button>
                </div>
                <div className="flex flex-wrap gap-2">
                  {watchlists.map(w => (
                    <button
                      key={w.id}
                      onClick={() => setSelectedWatchlistId(w.id)}
                      className={`inline-flex items-center gap-2 px-4 py-2 rounded-full text-sm border transition ${selectedWatchlistId === w.id ? 'bg-amber-500 text-white border-amber-500' : 'bg-white dark:bg-gray-700 text-gray-700 dark:text-gray-200 border-gray-200 dark:border-gray-600 hover:bg-gray-50 dark:hover:bg-gray-600'}`}
                    >
                      <span className="font-medium">{w.name}</span>
                      <span className={`text-xs px-2 py-0.5 rounded-full ${selectedWatchlistId === w.id ? 'bg-amber-400/30 text-white' : 'bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-300'}`}>
                        {w.stocks?.length || 0}
                      </span>
                    </button>
                  ))}
                </div>
                {watchlists.find(w => w.id === selectedWatchlistId) && (
                  <div className="flex items-center gap-2 mt-4">
                    <button onClick={() => openRenameModal(selectedWatchlistId, watchlists.find(w => w.id === selectedWatchlistId)?.name)} className="inline-flex items-center gap-2 px-3 py-2 bg-gray-100 dark:bg-gray-700 text-gray-800 dark:text-gray-200 rounded-md hover:bg-gray-200 dark:hover:bg-gray-600">
                      <Edit3 className="h-4 w-4" /> Rename
                    </button>
                    <button onClick={() => openConfirm('clear', selectedWatchlistId)} className="inline-flex items-center gap-2 px-3 py-2 bg-orange-100 dark:bg-orange-900/20 text-orange-700 dark:text-orange-300 rounded-md hover:bg-orange-200/80 dark:hover:bg-orange-900/30">
                      <X className="h-4 w-4" /> Clear
                    </button>
                    <button onClick={() => openConfirm('delete', selectedWatchlistId)} className="inline-flex items-center gap-2 px-3 py-2 bg-red-100 dark:bg-red-900/20 text-red-700 dark:text-red-300 rounded-md hover:bg-red-200/80 dark:hover:bg-red-900/30">
                      <Trash2 className="h-4 w-4" /> Delete
                    </button>
                  </div>
                )}
              </div>

              {/* Selected Watchlist Cards */}
              <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 overflow-hidden">
                <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/50 flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-gray-900 dark:text-white">Watchlist: {watchlists.find(w => w.id === selectedWatchlistId)?.name || '—'}</h2>
                  <span className="text-xs text-gray-600 dark:text-gray-400">{(watchlists.find(w => w.id === selectedWatchlistId)?.stocks || []).length} items</span>
                </div>
                <div className="p-4">
                  <StockSearch
                    onTradeComplete={onTradeComplete}
                    watchlist={(watchlists.find(w => w.id === selectedWatchlistId)?.stocks || []).map(s => s.symbol)}
                    toggleWatchlist={(symbol) => {
                      const selected = watchlists.find(w => w.id === selectedWatchlistId);
                      if (!selected) return;
                      const isIn = selected.stocks.some(s => s.symbol === symbol);
                      isIn ? removeFromWatchlist(symbol) : addToWatchlist(symbol);
                    }}
                    watchlistActionLoading={watchlistActionLoading}
                    showWatchlistOnly={true}
                  />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

        {/* Modals */}
        <Modal open={modal.open} title={modal.type === 'add' ? 'Create New Watchlist' : 'Rename Watchlist'} onClose={closeModal}>
          <div className="space-y-4">
            <input className="w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white" placeholder={modal.type === 'add' ? 'Enter watchlist name' : 'Enter new name'} value={modalInput} onChange={e => setModalInput(e.target.value)} />
            <div className="flex justify-end gap-2">
              <button onClick={closeModal} className="px-4 py-2 bg-gray-100 dark:bg-gray-700 rounded">Cancel</button>
              <button onClick={handleModalSubmit} className="px-4 py-2 bg-blue-600 text-white rounded">{modal.type === 'add' ? 'Create' : 'Rename'}</button>
            </div>
          </div>
        </Modal>

        <Modal open={confirm.open} title={confirm.type === 'delete' ? 'Delete Watchlist' : 'Clear Watchlist'} onClose={closeConfirm}>
          <div className="space-y-4">
            <p className="text-sm">{confirm.type === 'delete' ? 'Are you sure you want to delete this watchlist? This cannot be undone.' : 'Are you sure you want to remove all stocks from this watchlist?'}</p>
            <div className="flex justify-end gap-2">
              <button onClick={closeConfirm} className="px-4 py-2 bg-gray-100 dark:bg-gray-700 rounded">Cancel</button>
              <button onClick={handleConfirmSubmit} className="px-4 py-2 bg-red-600 text-white rounded">Yes, {confirm.type === 'delete' ? 'Delete' : 'Clear'}</button>
            </div>
          </div>
        </Modal>


      </div>
    </div>
  );
};

export default Research; 