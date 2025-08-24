from django.db import models
from django.contrib.auth import get_user_model
from decimal import Decimal

User = get_user_model()

class AccountValueHistory(models.Model):
    """
    Track daily account value for charting purposes.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='account_value_history')
    date = models.DateField()
    account_value = models.DecimalField(max_digits=15, decimal_places=2)
    cash_balance = models.DecimalField(max_digits=15, decimal_places=2)
    portfolio_value = models.DecimalField(max_digits=15, decimal_places=2)
    total_pnl = models.DecimalField(max_digits=15, decimal_places=2)
    unrealized_pnl = models.DecimalField(max_digits=15, decimal_places=2)
    realized_pnl = models.DecimalField(max_digits=15, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'analytics_account_value_history'
        unique_together = ['user', 'date']
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.user.username} - {self.date} - £{self.account_value}"


class FundTransaction(models.Model):
    """
    Track deposits and withdrawals for chart visualization.
    """
    TRANSACTION_TYPES = [
        ('DEPOSIT', 'Deposit'),
        ('WITHDRAW', 'Withdraw'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='fund_transactions')
    transaction_type = models.CharField(max_length=8, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    balance_after = models.DecimalField(max_digits=15, decimal_places=2)
    description = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'analytics_fund_transaction'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.transaction_type} £{self.amount}"


class SectorAllocation(models.Model):
    """
    Track sector allocation for portfolio analysis.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sector_allocations')
    date = models.DateField()
    sector = models.CharField(max_length=100)
    amount_invested = models.DecimalField(max_digits=15, decimal_places=2)
    percentage = models.DecimalField(max_digits=5, decimal_places=2)
    stock_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'analytics_sector_allocation'
        unique_together = ['user', 'date', 'sector']
        ordering = ['-date', 'sector']
    
    def __str__(self):
        return f"{self.user.username} - {self.sector} - {self.percentage}%"


class Analytics(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Analytics for {self.user.username}" 