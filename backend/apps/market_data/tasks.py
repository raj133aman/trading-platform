from celery import shared_task
from apps.trading.models import Stock
from apps.trading.tasks import process_pending_orders_for_symbol
import yfinance as yf
from decimal import Decimal
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)

@shared_task
def update_all_stock_prices():
    logger.info(f"Starting stock price update at {timezone.now()}")
    stocks = Stock.objects.filter(is_active=True)
    updated_count = 0
    
    for stock in stocks:
        try:
            symbol = stock.symbol
            # Build a Yahoo-compatible LSE symbol: map dotted core to dashed (e.g., BT.A -> BT-A)
            core = symbol[:-2] if symbol.endswith('.L') else symbol
            if '.' in core:
                parts = core.split('.', 1)
                core = f"{parts[0]}-{parts[1]}"
            yahoo_symbol = f"{core}.L"

            ticker = yf.Ticker(yahoo_symbol)

            # Try intraday 1m for a live-ish last price
            last_close = None
            last_open = None
            last_volume = None
            try:
                intraday = ticker.history(period="1d", interval="1m")
                if not intraday.empty:
                    row = intraday.iloc[-1]
                    last_close = row.get('Close')
                    last_open = row.get('Open')
                    last_volume = row.get('Volume')
            except Exception:
                pass

            # Fallback to daily if intraday empty
            if last_close is None:
                daily = ticker.history(period="1d")
                if not daily.empty:
                    row = daily.iloc[-1]
                    last_close = row.get('Close')
                    last_open = row.get('Open')
                    last_volume = row.get('Volume')

            if last_close is None:
                raise RuntimeError("No price data")

            # Fetch previous close from 2d daily history
            prev_close_val = None
            try:
                hist2 = ticker.history(period="2d")
                if not hist2.empty:
                    closes = hist2['Close'].tolist()
                    if len(closes) >= 2:
                        prev_close_val = closes[-2]
                    elif len(closes) == 1:
                        prev_close_val = closes[-1]
            except Exception:
                pass

            old_price = stock.current_price
            stock.current_price = Decimal(str(last_close))
            if prev_close_val is not None:
                stock.previous_close = Decimal(str(prev_close_val))
            if last_volume is not None:
                try:
                    stock.volume = int(last_volume)
                except Exception:
                    pass
            # Calculate price change from open if available, else from prev close
            if last_open is not None:
                stock.price_change = Decimal(str(last_close)) - Decimal(str(last_open))
                if last_open:
                    stock.price_change_percent = (stock.price_change / Decimal(str(last_open))) * 100
            elif prev_close_val is not None and prev_close_val:
                stock.price_change = Decimal(str(last_close)) - Decimal(str(prev_close_val))
                stock.price_change_percent = (stock.price_change / Decimal(str(prev_close_val))) * 100
            stock.last_price_update = timezone.now()
            stock.save()
            updated_count += 1
            logger.info(f"Updated {stock.symbol}: {old_price} -> {stock.current_price}")
            # After updating price, process pending limit orders for this symbol
            try:
                process_pending_orders_for_symbol.delay(stock.symbol)
            except Exception as ex:
                logger.error(f"Failed to enqueue order processing for {stock.symbol}: {ex}")
        except Exception as e:
            logger.error(f"Failed to update {stock.symbol}: {e}")
    
    logger.info(f"Stock price update completed. Updated {updated_count} stocks at {timezone.now()}")
    return f"Updated {updated_count} stocks" 