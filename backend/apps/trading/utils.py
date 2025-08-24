"""
Trading utility functions for calculations and operations.
"""

import logging
logger = logging.getLogger(__name__)

from decimal import Decimal
from django.db.models import Sum
from .models import Account, Portfolio, Holding, Transaction, Stock


def calculate_account_summary(user):
    """
    Calculate complete account summary for a user.
    
    Returns:
        dict: {
            'account_value': Decimal,
            'todays_change': Decimal,
            'total_pnl': Decimal,
            'unrealized_pnl': Decimal,
            'realized_pnl': Decimal,
            'cash_balance': Decimal,
            'portfolio_value': Decimal
        }
    """
    try:
        account = Account.objects.get(user=user)
    except Account.DoesNotExist:
        # Create account if it doesn't exist with initial capital
        from django.conf import settings
        account = Account.objects.create(
            user=user,
            cash_balance=settings.INITIAL_VIRTUAL_CAPITAL
        )
    
    # Get cash balance
    cash_balance = account.cash_balance
    
    # Calculate portfolio value and unrealized P&L
    portfolio_value = Decimal('0.00')
    unrealized_pnl = Decimal('0.00')
    todays_change = Decimal('0.00')
    
    holdings = Holding.objects.filter(portfolio__user=user)
    
    for holding in holdings:
        if holding.stock.current_price:
            # Current value of this holding
            current_value = holding.quantity * holding.stock.current_price
            portfolio_value += current_value
            
            # Unrealized P&L for this holding
            cost_basis = holding.quantity * holding.average_price
            holding_unrealized_pnl = current_value - cost_basis
            unrealized_pnl += holding_unrealized_pnl
            
            # Today's change for this holding
            if holding.stock.previous_close:
                holding_todays_change = (holding.stock.current_price - holding.stock.previous_close) * holding.quantity
                todays_change += holding_todays_change
    
    # Calculate realized P&L from sell transactions
    realized_pnl = Transaction.objects.filter(
        user=user, 
        transaction_type='SELL'
    ).aggregate(
        total_realized=Sum('realized_gain')
    )['total_realized'] or Decimal('0.00')
    
    # Calculate total P&L
    total_pnl = unrealized_pnl + realized_pnl
    
    # Calculate account value
    account_value = portfolio_value + cash_balance
    
    return {
        'account_value': account_value,
        'todays_change': todays_change,
        'total_pnl': total_pnl,
        'unrealized_pnl': unrealized_pnl,
        'realized_pnl': realized_pnl,
        'cash_balance': cash_balance,
        'portfolio_value': portfolio_value
    }


def execute_buy_transaction(user, stock_symbol, quantity, price_per_share):
    """
    Execute a buy transaction.
    
    Args:
        user: User object
        stock_symbol: Stock symbol (e.g., 'AAPL')
        quantity: Number of shares to buy
        price_per_share: Price per share
    
    Returns:
        dict: Transaction result with success status and updated account data
    """
    from django.db import transaction
    
    try:
        with transaction.atomic():
            # Get or create account
            account, created = Account.objects.get_or_create(
                user=user,
                defaults={'cash_balance': Decimal('100000.00')}  # Initial capital
            )
            
            # Get stock
            stock = Stock.objects.get(symbol__iexact=stock_symbol)
            
            # Calculate total cost
            total_cost = quantity * price_per_share
            
            # Check if user has enough cash
            if account.cash_balance < total_cost:
                return {
                    'success': False,
                    'error': f'Insufficient funds. Required: £{total_cost}, Available: £{account.cash_balance}'
                }
            
            # Get or create portfolio
            portfolio, created = Portfolio.objects.get_or_create(
                user=user,
                defaults={'cash_balance': account.cash_balance}
            )
            
            # Update cash balance
            account.cash_balance -= total_cost
            account.save()
            
            # Update portfolio cash balance
            portfolio.cash_balance = account.cash_balance
            portfolio.save()
            
            # Update or create holding
            holding, created = Holding.objects.get_or_create(
                portfolio=portfolio,
                stock=stock,
                defaults={
                    'quantity': quantity,
                    'average_price': price_per_share
                }
            )
            
            if not created:
                # Update existing holding
                new_quantity = holding.quantity + quantity
                new_average_price = (
                    (holding.quantity * holding.average_price + quantity * price_per_share) / new_quantity
                )
                holding.quantity = new_quantity
                holding.average_price = new_average_price
                holding.save()
            
            # Update holding current values
            holding.update_current_values()
            
            # Create transaction record
            transaction = Transaction.objects.create(
                user=user,
                stock=stock,
                transaction_type='BUY',
                quantity=quantity,
                price_per_share=price_per_share,
                total_amount=total_cost,
                realized_gain=None
            )
            logger.info(f"Transaction created: user={user}, stock={stock.symbol}, quantity={quantity}, type=BUY, id={transaction.id}")
            
            # Update account summary
            account.update_account_summary()
            
            # Get updated account data
            updated_summary = calculate_account_summary(user)
            
            return {
                'success': True,
                'message': f'Successfully bought {quantity} shares of {stock.symbol} at £{price_per_share}',
                'transaction_id': str(transaction.id),
                'account_summary': updated_summary,
                'updated_holding': {
                    'symbol': stock.symbol,
                    'quantity': holding.quantity,
                    'average_price': holding.average_price,
                    'current_value': holding.current_value,
                    'unrealized_gain_loss': holding.unrealized_gain_loss
                }
            }
            
    except Stock.DoesNotExist:
        return {
            'success': False,
            'error': f'Stock {stock_symbol} not found'
        }
    except Exception as e:
        return {
            'success': False,
            'error': f'Transaction failed: {str(e)}'
        }


def execute_sell_transaction(user, stock_symbol, quantity, price_per_share):
    """
    Execute a sell transaction.
    
    Args:
        user: User object
        stock_symbol: Stock symbol (e.g., 'AAPL')
        quantity: Number of shares to sell
        price_per_share: Price per share
    
    Returns:
        dict: Transaction result with success status and updated account data
    """
    from django.db import transaction
    
    try:
        with transaction.atomic():
            # Get or create account
            account, created = Account.objects.get_or_create(
                user=user,
                defaults={'cash_balance': Decimal('100000.00')}  # Initial capital
            )
            
            # Get stock
            stock = Stock.objects.get(symbol__iexact=stock_symbol)
            
            # Get portfolio
            portfolio, created = Portfolio.objects.get_or_create(
                user=user,
                defaults={'cash_balance': account.cash_balance}
            )
            
            # Get holding
            try:
                holding = Holding.objects.get(portfolio=portfolio, stock=stock)
            except Holding.DoesNotExist:
                return {
                    'success': False,
                    'error': f'You do not own any shares of {stock_symbol}'
                }
            
            # Check if user has enough shares
            if holding.quantity < quantity:
                return {
                    'success': False,
                    'error': f'Insufficient shares. You own {holding.quantity} shares, trying to sell {quantity}'
                }
            
            # Calculate total proceeds
            total_proceeds = quantity * price_per_share
            
            # Calculate realized gain/loss
            realized_gain = (price_per_share - holding.average_price) * quantity
            
            # Update cash balance
            account.cash_balance += total_proceeds
            account.save()
            
            # Update portfolio cash balance
            portfolio.cash_balance = account.cash_balance
            portfolio.save()
            
            # Update holding
            remaining_quantity = holding.quantity - quantity
            if remaining_quantity > 0:
                # Update quantity, average_price stays the same
                holding.quantity = remaining_quantity
                holding.save()
                holding.update_current_values()
            else:
                # Delete holding if quantity becomes 0
                holding.delete()
                holding = None
            
            # Create transaction record
            transaction = Transaction.objects.create(
                user=user,
                stock=stock,
                transaction_type='SELL',
                quantity=quantity,
                price_per_share=price_per_share,
                total_amount=total_proceeds,
                realized_gain=realized_gain
            )
            logger.info(f"Transaction created: user={user}, stock={stock.symbol}, quantity={quantity}, type=SELL, id={transaction.id}")
            
            # Update account summary
            account.update_account_summary()
            
            # Get updated account data
            updated_summary = calculate_account_summary(user)
            
            return {
                'success': True,
                'message': f'Successfully sold {quantity} shares of {stock.symbol} at £{price_per_share}',
                'transaction_id': str(transaction.id),
                'realized_gain': realized_gain,
                'account_summary': updated_summary,
                'updated_holding': {
                    'symbol': stock.symbol,
                    'quantity': remaining_quantity,
                    'average_price': holding.average_price if holding else None,
                    'current_value': holding.current_value if holding else Decimal('0.00'),
                    'unrealized_gain_loss': holding.unrealized_gain_loss if holding else Decimal('0.00')
                } if holding else None
            }
            
    except Stock.DoesNotExist:
        return {
            'success': False,
            'error': f'Stock {stock_symbol} not found'
        }
    except Exception as e:
        return {
            'success': False,
            'error': f'Transaction failed: {str(e)}'
        }


def get_user_portfolio(user):
    """
    Get user's complete portfolio data.
    
    Args:
        user: User object
    
    Returns:
        dict: Complete portfolio data
    """
    try:
        portfolio = Portfolio.objects.get(user=user)
    except Portfolio.DoesNotExist:
        # Create portfolio with initial capital
        try:
            account = Account.objects.get(user=user)
            initial_cash = account.cash_balance
        except Account.DoesNotExist:
            initial_cash = Decimal('100000.00')
        
        portfolio = Portfolio.objects.create(
            user=user,
            cash_balance=initial_cash
        )
    
    # Get holdings
    holdings = Holding.objects.filter(portfolio=portfolio)
    holdings_data = []
    
    for holding in holdings:
        holding.update_current_values()  # Update current values
        holdings_data.append({
            'symbol': holding.stock.symbol,
            'name': holding.stock.name,
            'quantity': holding.quantity,
            'average_price': holding.average_price,
            'current_price': holding.current_price,
            'current_value': holding.current_value,
            'unrealized_gain_loss': holding.unrealized_gain_loss,
            'unrealized_gain_loss_percent': holding.unrealized_gain_loss_percent
        })
    
    # Get account summary
    account_summary = calculate_account_summary(user)
    
    return {
        'portfolio': {
            'id': portfolio.id,
            'cash_balance': portfolio.cash_balance,
            'total_value': portfolio.total_value,
            'total_return': portfolio.total_return,
            'total_return_percent': portfolio.total_return_percent
        },
        'holdings': holdings_data,
        'account_summary': account_summary
    }


def get_transaction_history(user, limit=50):
    """
    Get user's transaction history.
    
    Args:
        user: User object
        limit: Maximum number of transactions to return
    
    Returns:
        list: Transaction history
    """
    transactions = Transaction.objects.filter(user=user).order_by('-transaction_date')[:limit]
    
    transaction_data = []
    for transaction in transactions:
        transaction_data.append({
            'id': str(transaction.id),
            'symbol': transaction.stock.symbol,
            'transaction_type': transaction.transaction_type,
            'quantity': transaction.quantity,
            'price_per_share': transaction.price_per_share,
            'total_amount': transaction.total_amount,
            'realized_gain': transaction.realized_gain,
            'transaction_date': transaction.transaction_date.isoformat()
        })
    
    return transaction_data


def update_stock_prices():
    """
    Update stock prices from market data.
    This would typically be called by a scheduled task.
    """
    # This is a placeholder for actual market data integration
    # In a real implementation, you would fetch prices from a market data API
    stocks = Stock.objects.filter(is_active=True)
    
    for stock in stocks:
        # Placeholder: update with real market data
        # stock.current_price = get_current_price_from_api(stock.symbol)
        # stock.previous_close = get_previous_close_from_api(stock.symbol)
        # stock.save()
        pass 