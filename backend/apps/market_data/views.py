from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from rest_framework import status
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.shortcuts import render
import json
import requests
from datetime import datetime, timedelta
import random
from decimal import Decimal
from .models import MarketData
from apps.trading.models import Stock as TradingStock

try:
    import yfinance as yf
except ImportError:
    yf = None

import csv
import os
import math

CSV_FILE = os.path.join(os.path.dirname(__file__), 'london_stock_exchange_companies.csv')

def load_companies_from_csv():
    companies = []
    try:
        with open(CSV_FILE, newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                companies.append(row)
    except Exception as e:
        pass  # Optionally log error
    return companies

class StockSearchAPIView(APIView):
    """
    API view to search for stocks.
    """
    permission_classes = [AllowAny]

    def get(self, request, *args, **kwargs):
        query = request.query_params.get('q', '').lower()
        if not query:
            return Response([])

        companies = load_companies_from_csv()
        results = [
            stock for stock in companies
            if query in stock.get('name', '').lower() or query in stock.get('symbol', '').lower()
        ]
        return Response(results)

@api_view(['GET'])
@permission_classes([AllowAny])
def company_profile(request):
    """
    Company profile and current price using Yahoo Finance via yfinance (no .info calls).
    Also updates local DB cache when possible.
    """
    symbol = request.GET.get('symbol')
    if not symbol:
        return Response({'error': 'Symbol is required.'}, status=400)

    base_symbol = symbol[:-2] if symbol.endswith('.L') else symbol
    # Map LSE dotted tickers like BT.A -> BT-A for Yahoo
    def to_yahoo_suffix(sym: str) -> str:
        if '.' in sym and not sym.endswith('.L'):
            parts = sym.split('.', 1)
            return f"{parts[0]}-{parts[1]}"
        return sym

    yahoo_core = to_yahoo_suffix(base_symbol)
    yahoo_symbol = f"{yahoo_core}.L"

    if not yf:
        return Response({'error': 'yfinance not installed'}, status=500)

    try:
        ticker = yf.Ticker(yahoo_symbol)

        # Get last price (avoid .info)
        price = None
        fi = getattr(ticker, 'fast_info', None)
        if fi is not None:
            try:
                price = getattr(fi, 'last_price', None)
            except Exception:
                try:
                    price = fi.get('last_price')
                except Exception:
                    price = None

        prev_close = None
        volume = None
        name = base_symbol

        if price is None:
            # Try 1m intraday history for a recent close
            hist = ticker.history(period="1d", interval="1m")
            if not hist.empty:
                price = float(hist['Close'].iloc[-1])
                volume = int(hist['Volume'].fillna(0).iloc[-1]) if 'Volume' in hist.columns else None
        # Previous close from daily
        hist_daily = ticker.history(period="2d")
        if not hist_daily.empty:
            close_values = hist_daily['Close'].tolist()
            if len(close_values) >= 1 and prev_close is None:
                prev_close = float(close_values[-1])
            if len(close_values) >= 2:
                prev_close = float(close_values[-2])
            if volume is None and 'Volume' in hist_daily.columns:
                try:
                    volume = int(hist_daily['Volume'].iloc[-1])
                except Exception:
                    pass

        if price is None:
            return Response({'error': f'No data found for symbol: {symbol}'}, status=404)

        profile = {
            'symbol': yahoo_symbol,
            'name': name,
            'price': price,
            'previous_close': prev_close,
            'volume': volume,
            'pe_ratio': None,
            'pb_ratio': None,
            'dividend_yield': None,
            'description': None,
        }

        # Calculate today's change and percent change
        if price is not None and prev_close is not None and prev_close != 0:
            profile['today_change'] = price - prev_close
            profile['today_change_percent'] = ((price - prev_close) / prev_close) * 100
        else:
            profile['today_change'] = None
            profile['today_change_percent'] = None

        # Update local DB cache if stock exists
        try:
            db_candidates = [yahoo_symbol, base_symbol, yahoo_core, symbol]
            stock = None
            for cand in db_candidates:
                stock = TradingStock.objects.filter(symbol__iexact=cand).first()
                if stock:
                    break
            if stock:
                from django.utils import timezone as djtz
                from decimal import Decimal
                stock.current_price = Decimal(str(price))
                if prev_close is not None:
                    stock.previous_close = Decimal(str(prev_close))
                if volume is not None:
                    stock.volume = int(volume)
                stock.last_price_update = djtz.now()
                if prev_close is not None:
                    stock.price_change = stock.current_price - stock.previous_close
                    try:
                        stock.price_change_percent = (stock.price_change / stock.previous_close) * 100 if stock.previous_close != 0 else None
                    except Exception:
                        stock.price_change_percent = None
                stock.save()
        except Exception:
            pass

        return Response(profile)
    except Exception as e:
        return Response({'error': f'Yahoo fetch failed: {str(e)}'}, status=502)

@api_view(['GET'])
@permission_classes([AllowAny])
def market_overview(request):
    """
    Get market overview data including FTSE 100, FTSE 250, and Trading Volume
    This endpoint will be called every 20 seconds by the Research page
    """
    try:
        # Get current timestamp for more realistic variations
        current_time = datetime.now()
        time_factor = (current_time.hour * 3600 + current_time.minute * 60 + current_time.second) / 86400.0  # 0-1 over 24 hours
        
        # FTSE 100 - more realistic variations based on time
        ftse100_base = 7234.56
        # Add time-based trend + random noise
        time_trend = math.sin(time_factor * 2 * math.pi) * 100  # Daily cycle
        random_noise = random.uniform(-25, 25)
        ftse100_variation = time_trend + random_noise
        ftse100_value = ftse100_base + ftse100_variation
        ftse100_change = round(ftse100_variation, 2)
        ftse100_change_percent = round((ftse100_change / ftse100_base) * 100, 2)
        
        # FTSE 250 - different pattern
        ftse250_base = 18456.78
        time_trend_250 = math.sin((time_factor + 0.3) * 2 * math.pi) * 150  # Different phase
        random_noise_250 = random.uniform(-40, 40)
        ftse250_variation = time_trend_250 + random_noise_250
        ftse250_value = ftse250_base + ftse250_variation
        ftse250_change = round(ftse250_variation, 2)
        ftse250_change_percent = round((ftse250_change / ftse250_base) * 100, 2)
        
        # Trading Volume - more dynamic
        volume_base = 2.3
        volume_trend = math.sin((time_factor + 0.5) * 2 * math.pi) * 0.8  # Different phase
        volume_noise = random.uniform(-0.3, 0.3)
        volume_variation = volume_trend + volume_noise
        volume_value = round(volume_base + volume_variation, 1)
        volume_change = round(volume_variation * 15, 1)  # More dramatic percentage change
        
        market_data = {
            'ftse100': {
                'value': ftse100_value,
                'change': ftse100_change,
                'changePercent': ftse100_change_percent
            },
            'ftse250': {
                'value': ftse250_value,
                'change': ftse250_change,
                'changePercent': ftse250_change_percent
            },
            'volume': {
                'value': f'{volume_value}B',
                'change': volume_change,
                'changePercent': volume_change
            },
            'timestamp': current_time.isoformat()
        }
        
        return Response(market_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': f'Failed to fetch market overview data: {str(e)}'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        ) 