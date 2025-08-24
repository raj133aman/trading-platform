"""
URLs for the trading app.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    TradingViewSet, 
    StockViewSet,
    WatchlistViewSet,
    OrderViewSet,
    fresh_market_news,
    execute_trade,
    get_portfolio,
    get_account_summary,
    get_transaction_history,
    get_stock_info,
    manage_funds
)

router = DefaultRouter()
router.register(r'trading', TradingViewSet, basename='trading')
router.register(r'stocks', StockViewSet, basename='stocks')
router.register(r'watchlists', WatchlistViewSet, basename='watchlist')

router.register(r'orders', OrderViewSet, basename='orders')

urlpatterns = [
    path('', include(router.urls)),
    path('fresh-news/', fresh_market_news, name='fresh_market_news'),
    
    # Trading operations
    path('trade/execute/', execute_trade, name='execute_trade'),
    path('portfolio/', get_portfolio, name='get_portfolio'),
    path('account/summary/', get_account_summary, name='get_account_summary'),
    path('transactions/', get_transaction_history, name='get_transaction_history'),
    path('stock/<str:symbol>/', get_stock_info, name='get_stock_info'),
    path('funds/manage/', manage_funds, name='manage_funds'),
] 