"""
Trading models for EducateTrade Simulator.
"""

from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from decimal import Decimal
import uuid


class Stock(models.Model):
    """
    Stock information model.
    """
    
    # Stock identifiers
    symbol = models.CharField(max_length=20, unique=True, db_index=True)
    name = models.CharField(max_length=200)
    exchange = models.CharField(max_length=50, default='LSE')  # London Stock Exchange
    
    # Stock details
    sector = models.CharField(max_length=100, blank=True)
    industry = models.CharField(max_length=100, blank=True)
    market_cap = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    
    # Current market data (cached)
    current_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    previous_close = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    volume = models.BigIntegerField(null=True, blank=True)
    price_change = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    price_change_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Trading status
    is_active = models.BooleanField(default=True)
    is_tradeable = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_price_update = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'trading_stock'
        ordering = ['symbol']
    
    def __str__(self):
        return f"{self.symbol} - {self.name}"
    
    @property
    def price_change_direction(self):
        """Return the direction of price change."""
        if self.price_change is None:
            return 'neutral'
        return 'up' if self.price_change > 0 else 'down' if self.price_change < 0 else 'neutral'


class Account(models.Model):
    """
    User account model to track cash balance and account summary.
    """
    
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='account')
    
    # Account balance
    cash_balance = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        default=settings.INITIAL_VIRTUAL_CAPITAL,
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    
    # Account summary (calculated values)
    account_value = models.DecimalField(max_digits=15, decimal_places=2, default=settings.INITIAL_VIRTUAL_CAPITAL)
    todays_change = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    total_pnl = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    unrealized_pnl = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    realized_pnl = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'))
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'trading_account'
    
    def __str__(self):
        return f"Account for {self.user.email}"
    
    def update_account_summary(self):
        """Update all account summary calculations."""
        from .utils import calculate_account_summary
        
        summary = calculate_account_summary(self.user)
        
        self.account_value = summary['account_value']
        self.todays_change = summary['todays_change']
        self.total_pnl = summary['total_pnl']
        self.unrealized_pnl = summary['unrealized_pnl']
        self.realized_pnl = summary['realized_pnl']
        self.save()


class Portfolio(models.Model):
    """
    User portfolio model.
    """
    
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='portfolio')
    
    # Portfolio values
    cash_balance = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        default=settings.INITIAL_VIRTUAL_CAPITAL,
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    total_value = models.DecimalField(max_digits=15, decimal_places=2, default=settings.INITIAL_VIRTUAL_CAPITAL)
    
    # Performance metrics
    total_return = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    total_return_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'trading_portfolio'
    
    def __str__(self):
        return f"Portfolio for {self.user.email}"
    
    def update_total_value(self):
        """Update total portfolio value."""
        holdings_value = sum(holding.current_value for holding in self.holdings.all())
        self.total_value = self.cash_balance + holdings_value
        self.save()
    
    def calculate_returns(self):
        """Calculate total returns."""
        initial_capital = settings.INITIAL_VIRTUAL_CAPITAL
        self.total_return = self.total_value - initial_capital
        if initial_capital > 0:
            self.total_return_percent = (self.total_return / initial_capital) * 100
        self.save()


class Holding(models.Model):
    """
    Stock holdings in user portfolio.
    """
    
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='holdings')
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE, related_name='holdings')
    
    # Position details
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    average_price = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Current values
    current_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    current_value = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    unrealized_gain_loss = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    unrealized_gain_loss_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'trading_holding'
        unique_together = ['portfolio', 'stock']
    
    def __str__(self):
        return f"{self.quantity} shares of {self.stock.symbol} in {self.portfolio.user.email}'s portfolio"
    
    def update_current_values(self):
        """Update current values based on current stock price."""
        if self.stock.current_price:
            self.current_price = self.stock.current_price
            self.current_value = self.quantity * self.current_price
            self.unrealized_gain_loss = self.current_value - (self.quantity * self.average_price)
            
            if self.quantity * self.average_price > 0:
                self.unrealized_gain_loss_percent = (self.unrealized_gain_loss / (self.quantity * self.average_price)) * 100
            else:
                self.unrealized_gain_loss_percent = Decimal('0.00')
            
            self.save()


class Transaction(models.Model):
    """
    Transaction model for buy/sell operations with realized P&L tracking.
    """
    
    # Transaction types
    TRANSACTION_TYPES = [
        ('BUY', 'Buy'),
        ('SELL', 'Sell'),
    ]
    
    # Transaction details
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='transactions')
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE, related_name='transactions')
    
    # Transaction parameters
    transaction_type = models.CharField(max_length=4, choices=TRANSACTION_TYPES)
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    price_per_share = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Financial calculations
    total_amount = models.DecimalField(max_digits=15, decimal_places=2)  # quantity * price_per_share
    realized_gain = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)  # Only for SELL transactions
    
    # Timestamps
    transaction_date = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'trading_transaction'
        ordering = ['-transaction_date']
    
    def __str__(self):
        return f"{self.transaction_type} {self.quantity} {self.stock.symbol} @ {self.price_per_share}"
    
    def save(self, *args, **kwargs):
        """Override save to calculate total_amount."""
        if not self.total_amount:
            self.total_amount = self.quantity * self.price_per_share
        super().save(*args, **kwargs)


class Order(models.Model):
    """
    Trading order model.
    """
    
    # Order types
    ORDER_TYPE_CHOICES = [
        ('market', 'Market Order'),
        ('limit', 'Limit Order'),
        ('stop', 'Stop Order'),
        ('stop_limit', 'Stop Limit Order'),
    ]
    
    # Order status
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('filled', 'Filled'),
        ('cancelled', 'Cancelled'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired'),
    ]
    
    # Order side
    SIDE_CHOICES = [
        ('buy', 'Buy'),
        ('sell', 'Sell'),
    ]
    
    # Order details
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='orders')
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE, related_name='orders')
    
    # Order parameters
    order_type = models.CharField(max_length=20, choices=ORDER_TYPE_CHOICES, default='market')
    side = models.CharField(max_length=4, choices=SIDE_CHOICES)
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # For limit orders
    stop_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # For stop orders
    
    # Order status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    filled_quantity = models.IntegerField(default=0)
    average_fill_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    filled_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'trading_order'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.side.upper()} {self.quantity} {self.stock.symbol} - {self.status}"
    
    @property
    def remaining_quantity(self):
        """Calculate remaining quantity to be filled."""
        return self.quantity - self.filled_quantity
    
    @property
    def is_completely_filled(self):
        """Check if order is completely filled."""
        return self.filled_quantity >= self.quantity
    
    @property
    def total_value(self):
        """Calculate total order value."""
        if self.average_fill_price:
            return self.filled_quantity * self.average_fill_price
        elif self.price:
            return self.quantity * self.price
        return None


class Trade(models.Model):
    """
    Executed trade model.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='trades')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='trades')
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE, related_name='trades')
    
    # Trade details
    side = models.CharField(max_length=4, choices=Order.SIDE_CHOICES)
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    price = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Financial calculations
    gross_amount = models.DecimalField(max_digits=15, decimal_places=2)  # quantity * price
    commission = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    stamp_duty = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    net_amount = models.DecimalField(max_digits=15, decimal_places=2)  # gross_amount + fees
    
    # Timestamps
    executed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'trading_trade'
        ordering = ['-executed_at']
    
    def __str__(self):
        return f"{self.side.upper()} {self.quantity} {self.stock.symbol} @ {self.price}"
    
    def calculate_fees(self):
        """Calculate trading fees."""
        # Commission: £5.95 per trade (example)
        self.commission = Decimal('5.95')
        
        # Stamp Duty: 0.5% on purchases over £1,000
        if self.side == 'buy' and self.gross_amount > Decimal('1000.00'):
            self.stamp_duty = self.gross_amount * Decimal('0.005')
        else:
            self.stamp_duty = Decimal('0.00')
        
        self.net_amount = self.gross_amount + self.commission + self.stamp_duty
        self.save()





class MarketHours(models.Model):
    """
    Market hours configuration.
    """
    
    exchange = models.CharField(max_length=50, default='LSE')
    day_of_week = models.IntegerField(choices=[
        (0, 'Monday'), (1, 'Tuesday'), (2, 'Wednesday'),
        (3, 'Thursday'), (4, 'Friday'), (5, 'Saturday'), (6, 'Sunday')
    ])
    open_time = models.TimeField()
    close_time = models.TimeField()
    is_open = models.BooleanField(default=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'trading_market_hours'
        unique_together = ['exchange', 'day_of_week']
    
    def __str__(self):
        return f"{self.exchange} - {self.get_day_of_week_display()}" 


class Watchlist(models.Model):
    """
    User watchlist model.
    """
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='watchlists')
    name = models.CharField(max_length=100, default='My Watchlist')
    stocks = models.ManyToManyField(Stock, related_name='watchlists')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'trading_watchlist'
        unique_together = ['user', 'name']
    
    def __str__(self):
        return f"{self.name} for {self.user.email}" 