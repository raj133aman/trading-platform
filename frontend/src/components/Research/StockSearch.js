import React, { useState, useEffect, useCallback } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { Search, Loader, BarChart, Briefcase, Star } from 'lucide-react';
import api from '../../services/api';
import { debounce } from 'lodash';
import ChartModal from './ChartModal';
import TradeModal from './TradeModal';
import CompanyProfileModal from './CompanyProfileModal';

function StockCardWithLivePrice({ stock, setChartSymbol, setTradeSymbol, setCompanyProfileSymbol, watchlist, toggleWatchlist, watchlistActionLoading }) {
  const [staticInfo, setStaticInfo] = useState(null); // name, symbol, etc.
  const [liveInfo, setLiveInfo] = useState({ price: null, today_change: null, today_change_percent: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let isMounted = true;
    const baseSymbol = stock.symbol.endsWith('.L') ? stock.symbol.replace('.L', '') : stock.symbol;
    // Initial fetch: get all info
    setLoading(true);
    setError('');
    fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000'}/api/v1/market-data/company-profile/?symbol=${baseSymbol}`)
      .then(res => res.json())
      .then(data => {
        if (isMounted) {
          setStaticInfo({
            symbol: stock.symbol,
            name: data.name,
            exchange: stock.exchange,
          });
          setLiveInfo({
            price: data.price,
            today_change: data.today_change,
            today_change_percent: data.today_change_percent,
          });
        }
      })
      .catch(() => {
        if (isMounted) setError('Failed to fetch price.');
      })
      .finally(() => {
        if (isMounted) setLoading(false);
      });

    // Poll only price and today's change
    const fetchLive = () => {
      fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000'}/api/v1/market-data/company-profile/?symbol=${baseSymbol}`)
        .then(res => res.json())
        .then(data => {
          if (isMounted) {
            setLiveInfo({
              price: data.price,
              today_change: data.today_change,
              today_change_percent: data.today_change_percent,
            });
          }
        });
    };
    const interval = setInterval(fetchLive, 25000);
    return () => { isMounted = false; clearInterval(interval); };
  }, [stock.symbol]);

  const formatPrice = (price) => {
    if (price === null || price === undefined) return '0.00';
    return typeof price === 'number' ? price.toFixed(2) : '0.00';
  };
  const formatPriceChange = (change) => {
    if (change === null || change === undefined) return '0.00';
    return typeof change === 'number' ? change.toFixed(2) : '0.00';
  };
  const formatPercentage = (percent) => {
    if (percent === null || percent === undefined) return '0.00';
    return typeof percent === 'number' ? percent.toFixed(2) : '0.00';
  };

  const isWatchlisted = watchlist && watchlist.includes(stock.symbol);

  // Separate component for live price display to prevent full card re-render
  const LivePriceDisplay = React.memo(({ liveInfo, loading, error }) => {
    return (
      <div className="mt-1">
        <span className="font-semibold">Current Price: </span>
        {loading ? 'Loading...' : error ? <span className="text-red-600">{error}</span> : liveInfo && liveInfo.price !== undefined ? (
          <span className={liveInfo.today_change > 0 ? 'text-green-600' : liveInfo.today_change < 0 ? 'text-red-600' : ''}>
            £{formatPrice(liveInfo.price)}
          </span>
        ) : 'N/A'}
      </div>
    );
  });

  // Separate component for live change display
  const LiveChangeDisplay = React.memo(({ liveInfo, loading, error }) => {
    return (
      <div>
        <span className="font-semibold">Today's Change: </span>
        {loading ? 'Loading...' : error ? <span className="text-red-600">{error}</span> : liveInfo && liveInfo.today_change !== undefined ? (
          <span className={liveInfo.today_change > 0 ? 'text-green-600' : liveInfo.today_change < 0 ? 'text-red-600' : ''}>
            {liveInfo.today_change > 0 ? '+' : ''}{formatPriceChange(liveInfo.today_change)}
            {liveInfo.today_change_percent !== undefined ? ` (${liveInfo.today_change_percent > 0 ? '+' : ''}${formatPercentage(liveInfo.today_change_percent)}%)` : ''}
          </span>
        ) : 'N/A'}
      </div>
    );
  });

  return (
    <div className="bg-white dark:bg-gray-800 p-4 rounded-lg shadow-sm border border-gray-200 dark:border-gray-700">
      <div className="flex justify-between items-start">
        <div>
          <h3 className="text-lg font-bold text-primary-600 dark:text-primary-400">{staticInfo?.symbol || stock.symbol}</h3>
          <p className="text-md font-semibold">{staticInfo?.name || ''}</p>
          <LivePriceDisplay liveInfo={liveInfo} loading={loading} error={error} />
          <LiveChangeDisplay liveInfo={liveInfo} loading={loading} error={error} />
        </div>
        <div className="flex flex-col items-end gap-2">
          <span className="text-xs bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300 px-2 py-1 rounded-full">{staticInfo?.exchange || stock.exchange || 'LSE'}</span>
          <button
            className="mt-2 relative"
            title={isWatchlisted ? 'Remove from Watchlist' : 'Add to Watchlist'}
            onClick={() => toggleWatchlist(stock.symbol)}
            disabled={watchlistActionLoading}
          >
            {watchlistActionLoading ? (
              <span className="absolute inset-0 flex items-center justify-center">
                <svg className="animate-spin h-5 w-5 text-yellow-400" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
                </svg>
              </span>
            ) : (
              <Star
                className={`h-6 w-6 ${isWatchlisted ? 'fill-yellow-400 text-yellow-400' : 'text-gray-400'} transition-colors`}
                fill={isWatchlisted ? '#facc15' : 'none'}
                strokeWidth={2}
              />
            )}
          </button>
        </div>
      </div>
      <div className="flex gap-2 mt-4">
        <button
          className="text-sm text-white bg-primary-600 hover:bg-primary-700 px-3 py-1 rounded-md flex items-center"
          onClick={() => setChartSymbol(stock.symbol)}
        >
          <BarChart className="h-4 w-4 mr-1" />
          Chart
        </button>
        <button
          className="text-sm text-white bg-secondary-600 hover:bg-secondary-700 px-3 py-1 rounded-md flex items-center"
          onClick={() => setTradeSymbol(stock.symbol)}
        >
          <Briefcase className="h-4 w-4 mr-1" />
          Trade
        </button>
        <button
          className="text-sm text-white bg-blue-500 hover:bg-blue-700 px-3 py-1 rounded-md flex items-center"
          onClick={() => setCompanyProfileSymbol(stock.symbol)}
        >
          <span className="h-4 w-4 mr-1">🏢</span>
          Profile
        </button>
      </div>
    </div>
  );
}

const StockSearch = ({ onTradeComplete, watchlist = [], toggleWatchlist = () => {}, showWatchlistOnly = false }) => {
    const [searchParams] = useSearchParams();
    const navigate = useNavigate();
    const [query, setQuery] = useState(searchParams.get('q') || '');
    const [results, setResults] = useState([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const [chartSymbol, setChartSymbol] = useState(null);
    const [tradeSymbol, setTradeSymbol] = useState(null);
    const [companyProfileSymbol, setCompanyProfileSymbol] = useState(null);
    const [watchlistActionLoading, setWatchlistActionLoading] = useState(false);

    const fetchResults = async (searchQuery) => {
        if (showWatchlistOnly) {
            return; // handled by watchlist effect
        }
        if (!searchQuery) {
            setResults([]);
            return;
        }

        setLoading(true);
        setError('');
        try {
            const response = await api.get(`/trading/stocks/search/?q=${searchQuery}`);
            if (response.data.success) {
                setResults(response.data.data);
            } else {
                setError('Failed to fetch results.');
            }
        } catch (err) {
            console.error('Search error:', err);
            setError('Failed to fetch results.');
        } finally {
            setLoading(false);
        }
    };

    const debouncedFetch = useCallback(debounce(fetchResults, 800), []);

    useEffect(() => {
        if (showWatchlistOnly) return;
        debouncedFetch(query);
    }, [query, debouncedFetch, showWatchlistOnly]);

    // Polling: auto-refresh search results every 25 seconds
    useEffect(() => {
        if (showWatchlistOnly) return;
        if (!query) return;
        const interval = setInterval(() => {
            fetchResults(query);
        }, 25000);
        return () => clearInterval(interval);
    }, [query, showWatchlistOnly]);

    // When showing watchlist, populate results directly from watchlist symbols
    useEffect(() => {
        if (!showWatchlistOnly) return;
        const uniqueSymbols = Array.from(new Set(watchlist || []));
        const items = uniqueSymbols.map(symbol => ({ symbol, exchange: 'LSE' }));
        setResults(items);
    }, [watchlist, showWatchlistOnly]);

    const filteredResults = showWatchlistOnly
      ? results.filter(stock => watchlist.includes(stock.symbol))
      : results;

    return (
        <div className="space-y-6">
            <ChartModal symbol={chartSymbol} onClose={() => setChartSymbol(null)} />
            <TradeModal
                symbol={tradeSymbol}
                onClose={() => setTradeSymbol(null)}
                onTradeComplete={onTradeComplete}
            />
            <CompanyProfileModal symbol={companyProfileSymbol} onClose={() => setCompanyProfileSymbol(null)} />
            <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400" />
                <input
                    type="text"
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    placeholder="Search for a UK company by name or symbol (e.g., Barclays or BARC.L)..."
                    className="w-full pl-10 pr-4 py-2 border border-gray-300 dark:border-gray-600 rounded-md bg-white dark:bg-gray-800 focus:outline-none focus:ring-2 focus:ring-primary-500"
                    disabled={showWatchlistOnly}
                />
            </div>

            {loading && (
                <div className="flex justify-center items-center py-8">
                    <Loader className="animate-spin h-8 w-8 text-primary-500" />
                </div>
            )}
            
            {error && <p className="text-red-500">{error}</p>}

            {!loading && filteredResults.length > 0 && (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {filteredResults.map(stock => (
                        <StockCardWithLivePrice
                          key={stock.symbol}
                          stock={stock}
                          setChartSymbol={setChartSymbol}
                          setTradeSymbol={setTradeSymbol}
                          setCompanyProfileSymbol={setCompanyProfileSymbol}
                          watchlist={watchlist}
                          toggleWatchlist={toggleWatchlist}
                          watchlistActionLoading={watchlistActionLoading}
                        />
                    ))}
                </div>
            )}
            
            {!loading && query && filteredResults.length === 0 && !showWatchlistOnly && (
                <div className="text-center py-8">
                    <p className="font-semibold">No results found for "{query}"</p>
                    <p className="text-sm text-gray-500 dark:text-gray-400">Try a different company name or stock symbol.</p>
                </div>
            )}
            
            {!loading && showWatchlistOnly && filteredResults.length === 0 && (
                <div className="text-center py-8">
                    <p className="font-semibold">Your watchlist is empty.</p>
                    <p className="text-sm text-gray-500 dark:text-gray-400">Star stocks to add them to your watchlist.</p>
                </div>
            )}
            
            {!loading && !query && !showWatchlistOnly && (
                <div className="text-center py-8">
                    <p className="font-semibold">Search for UK Stocks</p>
                    <p className="text-sm text-gray-500 dark:text-gray-400">Enter a company name or symbol to search for stocks.</p>
                </div>
            )}
        </div>
    );
};

export default StockSearch; 