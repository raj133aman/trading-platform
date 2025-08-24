"""
Views for the trading app.
"""

from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.serializers import Serializer
from django.db import transaction
from django.shortcuts import get_object_or_404
import feedparser
import logging
import requests
from django.conf import settings
from decimal import Decimal
from datetime import datetime, time, timedelta
from django.utils import timezone
from .models import MarketHours
import calendar
from django.db import models

from .models import Stock, Account, Portfolio, Holding, Transaction, Order, Trade
from .utils import (
    calculate_account_summary, 
    execute_buy_transaction, 
    execute_sell_transaction,
    get_user_portfolio,
    get_transaction_history as get_transaction_history_util
)
from .models import Stock, Watchlist
from .serializers import WatchlistSerializer, WatchlistCreateSerializer, StockSymbolSerializer, OrderSerializer, CreateOrderSerializer
from apps.analytics.views import update_today_account_value

logger = logging.getLogger(__name__)


def _resolve_or_create_stock(symbol_input: str) -> Stock:
    """Resolve a `Stock` by symbol (accepts with/without .L). If not found, create a minimal
    LSE stock locally without relying on external APIs. Returns the `Stock` instance.
    """
    symbol_upper = symbol_input.upper()
    stock = Stock.objects.filter(symbol__iexact=symbol_upper).first()
    if stock:
        return stock
    base_symbol = symbol_upper[:-2] if symbol_upper.endswith('.L') else symbol_upper
    # Try common LSE suffix variations
    stock = (
        Stock.objects.filter(symbol__iexact=f"{base_symbol}.L").first()
        or Stock.objects.filter(symbol__iexact=base_symbol).first()
    )
    if stock:
        return stock
    # As a last resort, create minimal stock without hitting Yahoo
    return Stock.objects.create(
        symbol=f"{base_symbol}.L",
        name=base_symbol,
        exchange='LSE',
        is_active=True,
        is_tradeable=True,
    )


class TradeRequestSerializer(Serializer):
    """Serializer for trade requests."""
    from rest_framework import serializers
    
    symbol = serializers.CharField(max_length=10)
    quantity = serializers.IntegerField(min_value=1)
    # Allow backend to fallback to live price if not provided; accept up to 4 dp
    price_per_share = serializers.DecimalField(max_digits=16, decimal_places=4, min_value=Decimal('0.0001'), required=False, allow_null=True)
    transaction_type = serializers.ChoiceField(choices=[('BUY', 'Buy'), ('SELL', 'Sell')])


class FundRequestSerializer(Serializer):
    """Serializer for fund management requests."""
    from rest_framework import serializers
    
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal('0.01'))
    transaction_type = serializers.ChoiceField(choices=[('DEPOSIT', 'Deposit'), ('WITHDRAW', 'Withdraw')])


@api_view(['GET'])
def trading_home(request):
    """
    Placeholder view for trading app.
    """
    return Response({
        'message': 'Trading API is working!',
        'status': 'success'
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def execute_trade(request):
    """
    Execute a buy or sell trade.
    
    Expected payload:
    {
        "symbol": "AAPL",
        "quantity": 10,
        "price_per_share": 150.00,
        "transaction_type": "BUY"  // or "SELL"
    }
    """
    # Market hours check (London time)
    now_utc = timezone.now()
    # Convert to London time (handle BST)
    # BST: last Sunday in March to last Sunday in October
    year = now_utc.year
    # Find last Sunday in March
    last_sunday_march = max(week[-1] for week in calendar.monthcalendar(year, 3))
    # Find last Sunday in October
    last_sunday_october = max(week[-1] for week in calendar.monthcalendar(year, 10))
    bst_start = datetime(year, 3, last_sunday_march, 1, 0, 0, tzinfo=timezone.utc)
    bst_end = datetime(year, 10, last_sunday_october, 1, 0, 0, tzinfo=timezone.utc)
    if bst_start <= now_utc < bst_end:
        london_offset = timedelta(hours=1)
    else:
        london_offset = timedelta(hours=0)
    now_london = now_utc + london_offset
    day_of_week = now_london.weekday()  # Monday=0
    current_time = now_london.time()
    try:
        market_hours = MarketHours.objects.get(exchange='LSE', day_of_week=day_of_week)
    except MarketHours.DoesNotExist:
        # Auto-create default market hours for LSE
        from datetime import time
        is_open = day_of_week in [0, 1, 2, 3, 4]  # Mon-Fri
        open_time = time(8, 0) if is_open else time(0, 0)
        close_time = time(16, 30) if is_open else time(0, 0)
        market_hours = MarketHours.objects.create(
            exchange='LSE',
            day_of_week=day_of_week,
            open_time=open_time,
            close_time=close_time,
            is_open=is_open
        )
    if (not getattr(settings, 'SIMULATOR_IGNORE_MARKET_HOURS', False)) and (not market_hours.is_open or not (market_hours.open_time <= current_time <= market_hours.close_time)):
        return Response({
            'success': False,
            'error': 'Market is currently closed. Trades can only be executed during market hours (Mon-Fri 8:00 AM - 4:30 PM London time).'
        }, status=status.HTTP_400_BAD_REQUEST)

    serializer = TradeRequestSerializer(data=request.data)
    
    if not serializer.is_valid():
        # Flatten DRF error dict for consistent frontend handling
        def _flatten_errors(errs):
            try:
                if isinstance(errs, dict):
                    parts = []
                    for k, v in errs.items():
                        if isinstance(v, (list, tuple)):
                            parts.append(f"{k}: {'; '.join(map(str, v))}")
                        else:
                            parts.append(f"{k}: {v}")
                    return '; '.join(parts)
                return str(errs)
            except Exception:
                return 'Invalid request payload'
        return Response({'success': False, 'error': _flatten_errors(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)
    
    data = serializer.validated_data
    symbol = data['symbol'].upper()
    quantity = data['quantity']
    price_per_share = data.get('price_per_share')
    transaction_type = data['transaction_type']

    # Ensure stock exists (accept bare or suffixed symbols, auto-create if missing)
    try:
        stock = _resolve_or_create_stock(symbol)
        symbol = stock.symbol  # normalize
    except Exception as e:
        logger.error(f"Stock resolution error for {symbol}: {e}")
        return Response({'success': False, 'error': 'Failed to resolve stock symbol'}, status=status.HTTP_400_BAD_REQUEST)
    
    # Determine effective market price if not provided or invalid
    if (price_per_share is None) or (price_per_share <= Decimal('0')):
        effective_price = None
        # Prefer DB cached price
        if stock.current_price:
            effective_price = Decimal(str(stock.current_price))
        # Fallback to Yahoo intraday
        if effective_price is None:
            try:
                import yfinance as yf
                core = symbol[:-2] if symbol.endswith('.L') else symbol
                if '.' in core:
                    parts = core.split('.', 1)
                    core = f"{parts[0]}-{parts[1]}"
                yahoo_symbol = f"{core}.L"
                tk = yf.Ticker(yahoo_symbol)
                fi = getattr(tk, 'fast_info', None)
                last_px = None
                if fi is not None:
                    try:
                        last_px = getattr(fi, 'last_price', None)
                    except Exception:
                        try:
                            last_px = fi.get('last_price')
                        except Exception:
                            last_px = None
                if last_px is None:
                    hist = tk.history(period="1d", interval="1m")
                    if not hist.empty:
                        last_px = hist['Close'].iloc[-1]
                if last_px is not None:
                    effective_price = Decimal(str(last_px))
            except Exception:
                effective_price = None
        if effective_price is None:
            return Response({'success': False, 'error': 'Unable to determine current market price for execution'}, status=status.HTTP_502_BAD_GATEWAY)
        price_per_share = effective_price

    try:
        if transaction_type == 'BUY':
            result = execute_buy_transaction(
                user=request.user,
                stock_symbol=symbol,
                quantity=quantity,
                price_per_share=price_per_share
            )
        else:  # SELL
            result = execute_sell_transaction(
                user=request.user,
                stock_symbol=symbol,
                quantity=quantity,
                price_per_share=price_per_share
            )
        
        if result['success']:
            # Update analytics, but don't fail the trade if analytics update errors
            try:
                update_today_account_value(request.user, result['account_summary'])
            except Exception:
                logger.warning('Analytics update failed; continuing.')
            return Response({
                'success': True,
                'message': result['message'],
                'transaction_id': result['transaction_id'],
                'account_summary': result['account_summary'],
                'updated_holding': result.get('updated_holding'),
                'realized_gain': result.get('realized_gain')
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'success': False,
                'error': result['error']
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        logger.error(f"Trade execution error: {str(e)}")
        return Response({
            'success': False,
            'error': f'Transaction failed: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def manage_funds(request):
    """
    Add or withdraw funds from user account.
    
    Expected payload:
    {
        "amount": 1000.00,
        "transaction_type": "DEPOSIT"  // or "WITHDRAW"
    }
    """
    serializer = FundRequestSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    data = serializer.validated_data
    amount = data['amount']
    transaction_type = data['transaction_type']
    
    try:
        with transaction.atomic():
            # Get or create account with initial capital
            from django.conf import settings
            account, created = Account.objects.get_or_create(
                user=request.user,
                defaults={'cash_balance': settings.INITIAL_VIRTUAL_CAPITAL}
            )
            
            # Get or create portfolio
            portfolio, created = Portfolio.objects.get_or_create(
                user=request.user,
                defaults={'cash_balance': account.cash_balance}
            )
            
            if transaction_type == 'DEPOSIT':
                # Add funds
                account.cash_balance += amount
                portfolio.cash_balance = account.cash_balance
                message = f'Successfully deposited £{amount}'
            else:  # WITHDRAW
                # Check if user has enough funds
                if account.cash_balance < amount:
                    return Response({
                        'success': False,
                        'error': f'Insufficient funds. Available: £{account.cash_balance}, Requested: £{amount}'
                    }, status=status.HTTP_400_BAD_REQUEST)
                
                # Withdraw funds
                account.cash_balance -= amount
                portfolio.cash_balance = account.cash_balance
                message = f'Successfully withdrew £{amount}'
            
            # Save changes
            account.save()
            portfolio.save()
            
            # Update account summary
            account.update_account_summary()
            
            # Track fund transaction for analytics
            from apps.analytics.models import FundTransaction
            FundTransaction.objects.create(
                user=request.user,
                transaction_type=transaction_type,
                amount=amount,
                balance_after=account.cash_balance,
                description=f"{transaction_type.title()} £{amount}"
            )
            
            # Get updated account data
            updated_summary = calculate_account_summary(request.user)
            # Update analytics account value history
            update_today_account_value(request.user, updated_summary)
            
            return Response({
                'success': True,
                'message': message,
                'account_summary': updated_summary
            }, status=status.HTTP_200_OK)
            
    except Exception as e:
        logger.error(f"Fund management error: {str(e)}")
        return Response({
            'success': False,
            'error': f'Fund management failed: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_portfolio(request):
    """
    Get user's complete portfolio data.
    """
    try:
        portfolio_data = get_user_portfolio(request.user)
        return Response({
            'success': True,
            'data': portfolio_data
        }, status=status.HTTP_200_OK)
    except Exception as e:
        logger.error(f"Portfolio fetch error: {str(e)}")
        return Response({
            'success': False,
            'error': f'Failed to fetch portfolio: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_account_summary(request):
    """
    Get user's account summary.
    """
    try:
        summary = calculate_account_summary(request.user)
        return Response({
            'success': True,
            'data': summary
        }, status=status.HTTP_200_OK)
    except Exception as e:
        logger.error(f"Account summary error: {str(e)}")
        return Response({
            'success': False,
            'error': f'Failed to fetch account summary: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_transaction_history(request):
    """
    Get user's transaction history.
    """
    try:
        limit = int(request.GET.get('limit', 1000))
        transactions = get_transaction_history_util(request.user, limit=limit)
        logger.info(f"get_transaction_history: user={request.user}, count={len(transactions)}")
        return Response({
            'success': True,
            'data': transactions
        }, status=status.HTTP_200_OK)
    except Exception as e:
        logger.error(f"Transaction history error: {str(e)}")
        return Response({
            'success': False,
            'error': f'Failed to fetch transaction history: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_stock_info(request, symbol):
    """
    Get detailed stock information.
    """
    try:
        stock = get_object_or_404(Stock, symbol__iexact=symbol)
        
        # Get user's holding for this stock
        holding = None
        try:
            portfolio = Portfolio.objects.get(user=request.user)
            holding = Holding.objects.get(portfolio=portfolio, stock=stock)
        except (Portfolio.DoesNotExist, Holding.DoesNotExist):
            pass
        
        stock_data = {
            'symbol': stock.symbol,
            'name': stock.name,
            'current_price': stock.current_price,
            'previous_close': stock.previous_close,
            'price_change': stock.price_change,
            'price_change_percent': stock.price_change_percent,
            'volume': stock.volume,
            'sector': stock.sector,
            'industry': stock.industry,
            'market_cap': stock.market_cap,
            'is_tradeable': stock.is_tradeable,
            'user_holding': {
                'quantity': holding.quantity if holding else 0,
                'average_price': holding.average_price if holding else None,
                'current_value': holding.current_value if holding else None,
                'unrealized_gain_loss': holding.unrealized_gain_loss if holding else None
            } if holding else None
        }
        
        return Response({
            'success': True,
            'data': stock_data
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Stock info error: {str(e)}")
        return Response({
            'success': False,
            'error': f'Failed to fetch stock info: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([AllowAny])
def fresh_market_news(request):
    from dateutil import parser as date_parser
    import feedparser
    import re
    
    # Helper to parse and normalize news
    def parse_news(entries, source, title_key='title', desc_key='description', date_key='published_at', url_key='url', image_key='image_url'):
        news = []
        for entry in entries:
            news.append({
                'title': entry.get(title_key, ''),
                'description': entry.get(desc_key, ''),
                'published_at': entry.get(date_key, ''),
                'url': entry.get(url_key, ''),
                'image_url': entry.get(image_key, ''),
                'source': source,
            })
        return news

    # Helper to parse RSS feed
    def parse_rss(url, source, title_key='title', desc_key='summary', date_key='published', url_key='link', image_key=None):
        feed = feedparser.parse(url)
        news = []
        for entry in feed.entries:
            news.append({
                'title': entry.get(title_key, ''),
                'description': entry.get(desc_key, entry.get('description', '')),
                'published_at': entry.get(date_key, ''),
                'url': entry.get(url_key, ''),
                'image_url': entry.get(image_key, '') if image_key else '',
                'source': source,
            })
        return news

    # Fetch from all sources
    all_news = []
    now = timezone.now()
    
    # 1. Financial Juice (fallback, not LSE-specific)
    try:
        fj_url = 'https://www.financialjuice.com/api/news'
        fj_params = {'lang': 'en', 'limit': 20}
        fj_response = requests.get(fj_url, params=fj_params, timeout=5)
        if fj_response.status_code == 200:
            fj_data = fj_response.json()
            fj_news = []
            for item in fj_data.get('results', []):
                fj_news.append({
                    'title': item.get('title', ''),
                    'description': item.get('body', ''),
                    'published_at': item.get('published', ''),
                    'url': item.get('url', ''),
                    'image_url': item.get('image', ''),
                    'source': 'Financial Juice',
                })
            all_news.extend(fj_news)
    except Exception:
        pass

    # 2. Yahoo Finance (not LSE-specific)
    all_news.extend(parse_rss('https://finance.yahoo.com/rss/topstories', 'Yahoo Finance'))

    # 3. LSE RNS (Regulatory News Service)
    all_news.extend(parse_rss('https://www.londonstockexchange.com/news-feed/rss?ns=RNS', 'LSE RNS'))

    # 4. Reuters UK Markets
    all_news.extend(parse_rss('http://feeds.reuters.com/reuters/UKComktNews', 'Reuters UK'))

    # 5. Investing.com UK
    all_news.extend(parse_rss('https://www.investing.com/rss/news_285.rss', 'Investing.com UK'))

    # Filter for LSE/UK/stock market relevance (in title or description)
    lse_keywords = re.compile(r"\b(LSE|London Stock Exchange|FTSE|UK stocks?|UK market|British stocks?|FTSE 100|FTSE 250|AIM|AIM market|AIM stocks?|London shares?|UK equities?|UK listed|LSEG|RNS)\b", re.IGNORECASE)
    filtered_news = [n for n in all_news if lse_keywords.search(n['title']) or lse_keywords.search(n['description'])]

    # Deduplicate by title+url
    seen = set()
    unique_news = []
    for n in filtered_news:
        key = (n['title'], n['url'])
        if key not in seen:
            seen.add(key)
            unique_news.append(n)

    # Sort by published_at (descending)
    def parse_date_safe(dt):
        try:
            d = date_parser.parse(dt)
            if not d.tzinfo:
                d = timezone.make_aware(d, timezone=timezone.utc)
            return d
        except Exception:
            return timezone.make_aware(datetime.min, timezone=timezone.utc)
    unique_news.sort(key=lambda n: parse_date_safe(n['published_at']), reverse=True)

    # Split into fresh (last 24h) and old
    fresh = []
    old = []
    for n in unique_news:
        try:
            published = parse_date_safe(n['published_at'])
        except Exception:
            old.append(n)
            continue
        if (now - published).total_seconds() < 24 * 3600:
            fresh.append(n)
        else:
            old.append(n)
    result = fresh[:10]
    if len(result) < 10:
        result += old[:10-len(result)]
    # If still not enough, fallback to any news (even if not LSE-specific)
    if len(result) < 10:
        # Deduplicate all_news
        seen = set((n['title'], n['url']) for n in result)
        for n in all_news:
            key = (n['title'], n['url'])
            if key not in seen:
                seen.add(key)
                result.append(n)
            if len(result) >= 10:
                break
    if result:
        return Response(result)
    return Response({'error': 'Failed to fetch news from all sources.'}, status=500)


class TradingViewSet(viewsets.ViewSet):
    """
    A simple ViewSet for trading actions.
    """
    permission_classes = [AllowAny]

    @action(detail=False, methods=['get'], url_path='articles')
    def articles(self, request):
        """
        Fetches trading articles from an RSS feed.
        """
        feed_url = 'https://finance.yahoo.com/rss/topstories'
        logger.info(f"Fetching articles from {feed_url}")
        feed = feedparser.parse(feed_url)

        if feed.bozo:
            logger.error(f"Error parsing RSS feed: {feed.bozo_exception}")
        
        logger.info(f"Found {len(feed.entries)} articles in the feed.")
        if not feed.entries:
            logger.warning("RSS feed is empty or could not be fetched.")

        articles = []
        for entry in feed.entries[:10]: # Limiting to 10 articles
            articles.append({
                'title': entry.title,
                'link': entry.link,
                'summary': entry.get('summary', entry.get('description', '')),
                'published': entry.get('published', ''),
            })
            
        return Response(articles)


class StockViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for stock operations.
    """
    queryset = Stock.objects.filter(is_active=True)
    permission_classes = [AllowAny]  # Allow public access for stock search
    
    def get_serializer_class(self):
        from rest_framework import serializers
        
        class StockSerializer(serializers.ModelSerializer):
            class Meta:
                model = Stock
                fields = [
                    'symbol', 'name', 'current_price', 'previous_close',
                    'price_change', 'price_change_percent', 'volume',
                    'sector', 'industry', 'market_cap', 'is_tradeable'
                ]
        
        return StockSerializer
    
    @action(detail=False, methods=['get'])
    def search(self, request):
        """Search stocks by symbol or name, ignoring .L suffix for LSE stocks"""
        query = request.query_params.get('q', '')
        if query:
            # Handle .L suffix
            query_base = query.upper().replace('.L', '')
            
            stocks = Stock.objects.filter(
                is_active=True
            ).filter(
                models.Q(symbol__icontains=query) |
                models.Q(name__icontains=query) |
                models.Q(symbol__icontains=query_base)
            ).distinct()
        else:
            stocks = Stock.objects.filter(is_active=True)[:50]

        serializer = self.get_serializer(stocks, many=True)
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    @action(detail=True, methods=['get'])
    def details(self, request, pk=None):
        """Get detailed stock information with user's holding"""
        stock = self.get_object()
        
        # Get user's holding for this stock
        holding = None
        try:
            portfolio = Portfolio.objects.get(user=request.user)
            holding = Holding.objects.get(portfolio=portfolio, stock=stock)
        except (Portfolio.DoesNotExist, Holding.DoesNotExist):
            pass
        
        stock_data = self.get_serializer(stock).data
        stock_data['user_holding'] = {
            'quantity': holding.quantity if holding else 0,
            'average_price': holding.average_price if holding else None,
            'current_value': holding.current_value if holding else None,
            'unrealized_gain_loss': holding.unrealized_gain_loss if holding else None
        } if holding else None
        
        return Response({
            'success': True,
            'data': stock_data
        }) 


 


class WatchlistViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = WatchlistSerializer

    def get_queryset(self):
        return Watchlist.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action in ['create', 'rename']:
            return WatchlistCreateSerializer
        return WatchlistSerializer

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['post'])
    def add_stock(self, request, pk=None):
        watchlist = self.get_object()
        symbol = request.data.get('symbol')
        try:
            stock = Stock.objects.filter(symbol__iexact=symbol).first()
            if not stock:
                base = symbol[:-2] if symbol and symbol.upper().endswith('.L') else symbol
                stock = Stock.objects.filter(symbol__iexact=f"{base}.L").first() or \
                        Stock.objects.filter(symbol__iexact=base).first()
            if not stock:
                raise Stock.DoesNotExist
            watchlist.stocks.add(stock)
            watchlist.save()
            return Response({'success': True, 'message': f'{symbol} added to watchlist.'})
        except Stock.DoesNotExist:
            return Response({'success': False, 'error': 'Stock not found.'}, status=404)

    @action(detail=True, methods=['post'])
    def remove_stock(self, request, pk=None):
        watchlist = self.get_object()
        symbol = request.data.get('symbol')
        try:
            stock = Stock.objects.filter(symbol__iexact=symbol).first()
            if not stock:
                base = symbol[:-2] if symbol and symbol.upper().endswith('.L') else symbol
                stock = Stock.objects.filter(symbol__iexact=f"{base}.L").first() or \
                        Stock.objects.filter(symbol__iexact=base).first()
            if not stock:
                raise Stock.DoesNotExist
            watchlist.stocks.remove(stock)
            watchlist.save()
            return Response({'success': True, 'message': f'{symbol} removed from watchlist.'})
        except Stock.DoesNotExist:
            return Response({'success': False, 'error': 'Stock not found.'}, status=404)

    @action(detail=True, methods=['post'])
    def clear(self, request, pk=None):
        watchlist = self.get_object()
        watchlist.stocks.clear()
        watchlist.save()
        return Response({'success': True, 'message': 'Watchlist cleared.'})

    @action(detail=True, methods=['post'])
    def rename(self, request, pk=None):
        watchlist = self.get_object()
        new_name = request.data.get('name')
        if not new_name:
            return Response({'success': False, 'error': 'Name required.'}, status=400)
        watchlist.name = new_name
        watchlist.save()
        return Response({'success': True, 'message': 'Watchlist renamed.', 'name': new_name}) 


class OrderViewSet(viewsets.ModelViewSet):
    """Place, list, and cancel user orders."""
    permission_classes = [IsAuthenticated]
    serializer_class = OrderSerializer

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).order_by('-created_at')

    def create(self, request, *args, **kwargs):
        # Check market hours before allowing order placement
        now_utc = timezone.now()
        # Convert to London time (handle BST)
        year = now_utc.year
        last_sunday_march = max(week[-1] for week in calendar.monthcalendar(year, 3))
        last_sunday_october = max(week[-1] for week in calendar.monthcalendar(year, 10))
        bst_start = datetime(year, 3, last_sunday_march, 1, 0, 0, tzinfo=timezone.utc)
        bst_end = datetime(year, 10, last_sunday_october, 1, 0, 0, tzinfo=timezone.utc)
        if bst_start <= now_utc < bst_end:
            london_offset = timedelta(hours=1)
        else:
            london_offset = timedelta(hours=0)
        now_london = now_utc + london_offset
        day_of_week = now_london.weekday()  # Monday=0
        current_time = now_london.time()
        
        try:
            market_hours = MarketHours.objects.get(exchange='LSE', day_of_week=day_of_week)
        except MarketHours.DoesNotExist:
            # Auto-create default market hours for LSE
            from datetime import time
            is_open = day_of_week in [0, 1, 2, 3, 4]  # Mon-Fri
            open_time = time(8, 0) if is_open else time(0, 0)
            close_time = time(16, 30) if is_open else time(0, 0)
            market_hours = MarketHours.objects.create(
                exchange='LSE',
                day_of_week=day_of_week,
                open_time=open_time,
                close_time=close_time,
                is_open=is_open
            )
        
        # Check if market is open
        if (not getattr(settings, 'SIMULATOR_IGNORE_MARKET_HOURS', False)) and (not market_hours.is_open or not (market_hours.open_time <= current_time <= market_hours.close_time)):
            return Response({
                'success': False,
                'error': 'Market is currently closed. Orders can only be placed during market hours (Mon-Fri 8:00 AM - 4:30 PM London time).'
            }, status=status.HTTP_400_BAD_REQUEST)

        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Resolve stock robustly without requiring external APIs
        symbol = data['symbol'].upper()
        try:
            stock = _resolve_or_create_stock(symbol)
        except Exception:
            return Response({'error': f'Stock not found: {symbol}'}, status=status.HTTP_400_BAD_REQUEST)

        order = Order.objects.create(
            user=request.user,
            stock=stock,
            order_type='limit',
            side=data['side'],
            quantity=data['quantity'],
            price=data['limit_price'],
            status='pending',
        )
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def pending(self, request):
        orders = self.get_queryset().filter(status='pending')
        return Response(OrderSerializer(orders, many=True).data)

    @action(detail=False, methods=['get'])
    def history(self, request):
        orders = self.get_queryset().exclude(status='pending')
        return Response(OrderSerializer(orders, many=True).data)

    @action(detail=False, methods=['get'])
    def market_status(self, request):
        """Get current market status and pending order information."""
        from .tasks import check_market_status
        
        # Get market status
        status = check_market_status()
        
        # Get user-specific pending orders count
        user_pending_count = self.get_queryset().filter(status='pending').count()
        
        response_data = {
            'market_open': status['market_open'],
            'market_hours': status['market_hours'],
            'day_of_week': status['day_of_week'],
            'london_time': status['london_time'],
            'user_pending_orders': user_pending_count,
            'total_pending_orders': status['pending_orders'],
            'orders_cancelled_this_session': status['orders_cancelled_this_session']
        }
        
        return Response(response_data)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        order = self.get_object()
        if order.status != 'pending':
            return Response({'error': 'Only pending orders can be canceled.'}, status=400)
        order.status = 'cancelled'
        order.save(update_fields=['status', 'updated_at'])
        return Response(OrderSerializer(order).data)