"""
Celery tasks for trading operations (e.g., processing pending limit orders).
"""

from celery import shared_task
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

from .models import Order, Stock, MarketHours
from django.conf import settings
from .utils import execute_buy_transaction, execute_sell_transaction


@shared_task
def process_pending_orders_for_symbol(symbol: str) -> int:
    """
    Process all pending limit orders for a given stock symbol.

    Returns:
        int: Number of orders successfully filled
    """
    try:
        stock = Stock.objects.get(symbol__iexact=symbol)
    except Stock.DoesNotExist:
        return 0

    if stock.current_price is None:
        return 0

    # Execute only during market hours (LSE)
    now_utc = timezone.now()
    # Determine London time considering BST manually (simple approach)
    year = now_utc.year
    from datetime import datetime
    last_sunday_march = max(week[-1] for week in __import__('calendar').monthcalendar(year, 3))
    last_sunday_october = max(week[-1] for week in __import__('calendar').monthcalendar(year, 10))
    bst_start = datetime(year, 3, last_sunday_march, 1, 0, 0, tzinfo=timezone.utc)
    bst_end = datetime(year, 10, last_sunday_october, 1, 0, 0, tzinfo=timezone.utc)
    london_offset_hours = 1 if (bst_start <= now_utc < bst_end) else 0
    now_london = now_utc + timedelta(hours=london_offset_hours)
    dow = now_london.weekday()
    current_time = now_london.time()
    try:
        mh = MarketHours.objects.get(exchange='LSE', day_of_week=dow)
    except MarketHours.DoesNotExist:
        # Auto-create default market hours (Mon-Fri 08:00-16:30) if missing
        from datetime import time as dt_time
        is_open = dow in [0, 1, 2, 3, 4]
        mh = MarketHours.objects.create(
            exchange='LSE',
            day_of_week=dow,
            open_time=dt_time(8, 0) if is_open else dt_time(0, 0),
            close_time=dt_time(16, 30) if is_open else dt_time(0, 0),
            is_open=is_open,
        )
    # Respect simulator flag: if enabled, bypass market-hours gating for testing
    if not getattr(settings, 'SIMULATOR_IGNORE_MARKET_HOURS', True):
        if not mh.is_open or not (mh.open_time <= current_time <= mh.close_time):
            return 0

    current_price = Decimal(stock.current_price)
    filled_count = 0

    # Iterate over pending orders for this stock
    pending_orders = (
        Order.objects
        .select_for_update(skip_locked=True)
        .filter(
            stock=stock,
            status='pending',
            order_type='limit',
            # Cooldown: ensure order existed briefly before this tick
            created_at__lt=timezone.now() - timedelta(seconds=5),
        )
        .order_by('created_at')
    )

    # Use an atomic block to avoid race conditions when multiple workers run
    with transaction.atomic():
        for order in pending_orders:
            # Determine if the order is eligible based on side and limit price
            if order.side == 'buy':
                if order.price is None or current_price > order.price:
                    continue
                exec_price = current_price
                exec_quantity = order.remaining_quantity
                result = execute_buy_transaction(
                    user=order.user,
                    stock_symbol=stock.symbol,
                    quantity=exec_quantity,
                    price_per_share=exec_price,
                )
            else:  # sell
                if order.price is None or current_price < order.price:
                    continue
                exec_price = current_price
                exec_quantity = order.remaining_quantity
                result = execute_sell_transaction(
                    user=order.user,
                    stock_symbol=stock.symbol,
                    quantity=exec_quantity,
                    price_per_share=exec_price,
                )

            if result.get('success'):
                order.filled_quantity = order.quantity
                order.average_fill_price = exec_price
                order.status = 'filled'
                order.filled_at = timezone.now()
                order.save(update_fields=['filled_quantity', 'average_fill_price', 'status', 'filled_at', 'updated_at'])
                filled_count += 1
            else:
                # If funds/holdings are insufficient, keep the order pending
                # (frontend may allow user to cancel or add funds)
                continue

    return filled_count


@shared_task
def process_all_pending_orders() -> int:
    """
    Process pending limit orders for all symbols that have a current price.
    Returns the total number of orders filled.
    """
    symbols = (
        Stock.objects
        .filter(is_active=True)
        .exclude(current_price=None)
        .values_list('symbol', flat=True)
    )

    total = 0
    for symbol in symbols:
        total += process_pending_orders_for_symbol(symbol)
    return total


@shared_task
def expire_todays_pending_orders() -> int:
    """
    Cancel all pending orders placed today after market close (LSE).
    Returns number of orders cancelled.
    """
    now_utc = timezone.now()
    from datetime import datetime
    year = now_utc.year
    last_sunday_march = max(week[-1] for week in __import__('calendar').monthcalendar(year, 3))
    last_sunday_october = max(week[-1] for week in __import__('calendar').monthcalendar(year, 10))
    bst_start = datetime(year, 3, last_sunday_march, 1, 0, 0, tzinfo=timezone.utc)
    bst_end = datetime(year, 10, last_sunday_october, 1, 0, 0, tzinfo=timezone.utc)
    london_offset_hours = 1 if (bst_start <= now_utc < bst_end) else 0
    now_london = now_utc + timedelta(hours=london_offset_hours)
    dow = now_london.weekday()
    current_time = now_london.time()
    today_date = now_london.date()

    try:
        mh = MarketHours.objects.get(exchange='LSE', day_of_week=dow)
    except MarketHours.DoesNotExist:
        mh = None

    # If market hours unknown, do nothing
    if not mh:
        return 0

    # If we are past close time (or market not open on this day), cancel today's pending orders
    is_after_close = (not mh.is_open) or (current_time > mh.close_time)
    if not is_after_close:
        return 0

    qs = Order.objects.filter(status='pending', created_at__date=today_date)
    count = qs.update(status='cancelled', updated_at=timezone.now())
    return count


@shared_task
def update_stock_prices():
    """
    Update stock prices for all stocks in the system.
    This task should be run periodically to keep prices current.
    """
    try:
        # Get all stocks
        stocks = Stock.objects.all()
        updated_count = 0
        
        for stock in stocks:
            try:
                # Simulate price movement (in a real system, this would fetch from market data API)
                current_price = stock.current_price
                if current_price:
                    # Random price movement between -2% and +2%
                    import random
                    change_percent = random.uniform(-0.02, 0.02)
                    new_price = current_price * (1 + change_percent)
                    
                    # Update stock price
                    stock.current_price = round(new_price, 2)
                    stock.save(update_fields=['current_price', 'updated_at'])
                    updated_count += 1
                    
            except Exception as e:
                print(f"Error updating stock {stock.symbol}: {e}")
                continue
        
        print(f"Updated prices for {updated_count} stocks")
        return updated_count
        
    except Exception as e:
        print(f"Error in update_stock_prices task: {e}")
        return 0


@shared_task
def check_market_status() -> dict:
    """
    Check current market status and return information.
    This is a simplified version without auto-cancellation.
    """
    now_utc = timezone.now()
    from datetime import datetime
    year = now_utc.year
    last_sunday_march = max(week[-1] for week in __import__('calendar').monthcalendar(year, 3))
    last_sunday_october = max(week[-1] for week in __import__('calendar').monthcalendar(year, 10))
    bst_start = datetime(year, 3, last_sunday_march, 1, 0, 0, tzinfo=timezone.utc)
    bst_end = datetime(year, 10, last_sunday_october, 1, 0, 0, tzinfo=timezone.utc)
    london_offset_hours = 1 if (bst_start <= now_utc < bst_end) else 0
    now_london = now_utc + timedelta(hours=london_offset_hours)
    dow = now_london.weekday()
    current_time = now_london.time()

    try:
        mh = MarketHours.objects.get(exchange='LSE', day_of_week=dow)
        market_open = mh.is_open and (mh.open_time <= current_time <= mh.close_time)
        market_hours = f"{mh.open_time.strftime('%H:%M')} - {mh.close_time.strftime('%H:%M')}"
    except MarketHours.DoesNotExist:
        market_open = False
        market_hours = "Closed"

    # Count pending orders
    pending_count = Order.objects.filter(status='pending').count()
    
    return {
        'market_open': market_open,
        'market_hours': market_hours,
        'day_of_week': now_london.strftime('%A'),
        'london_time': now_london.strftime('%H:%M:%S'),
        'pending_orders': pending_count,
        'orders_cancelled_this_session': 0,  # No more auto-cancellation
        'user_pending_orders': pending_count
    }


