from django.db import models
from django.contrib.auth import get_user_model
from decimal import Decimal

User = get_user_model()

class PortfolioSummary(models.Model):
    """Portfolio summary and analytics data."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='portfolio_summaries')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Portfolio Summary for {self.user.username}"

class Stock(models.Model):
    symbol = models.CharField(max_length=10, unique=True)
    company_name = models.CharField(max_length=255)
    sector = models.CharField(max_length=100, null=True, blank=True)
    industry = models.CharField(max_length=100, null=True, blank=True)
    market_cap = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    current_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stocks'

    def __str__(self):
        return f"{self.symbol} - {self.company_name}"

class Portfolio(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='portfolio_portfolios')
    name = models.CharField(max_length=100)
    description = models.TextField(null=True, blank=True)
    initial_balance = models.DecimalField(max_digits=15, decimal_places=2, default=100000.00)
    current_balance = models.DecimalField(max_digits=15, decimal_places=2, default=100000.00)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'portfolios'

    def __str__(self):
        return f"{self.name} - {self.user.username}"

    @property
    def used_capital(self):
        return self.initial_balance - self.current_balance

    @property
    def total_value(self):
        holdings_value = sum(holding.total_value for holding in self.portfolio_holdings.all())
        return self.current_balance + holdings_value

class PortfolioHolding(models.Model):
    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE, related_name='portfolio_holdings')
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    average_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_value = models.DecimalField(max_digits=15, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'portfolio_holdings'
        unique_together = ('portfolio', 'stock')

    def __str__(self):
        return f"{self.stock.symbol} - {self.quantity} shares"

class Trade(models.Model):
    TRADE_TYPES = [
        ('BUY', 'Buy'),
        ('SELL', 'Sell'),
    ]

    portfolio = models.ForeignKey(Portfolio, on_delete=models.CASCADE)
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE)
    trade_type = models.CharField(max_length=4, choices=TRADE_TYPES)
    quantity = models.IntegerField()
    price_per_share = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=15, decimal_places=2)
    trade_date = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'trades'

    def __str__(self):
        return f"{self.trade_type} {self.quantity} {self.stock.symbol} @ {self.price_per_share}" 