from rest_framework import serializers
from .models import AccountValueHistory, FundTransaction, SectorAllocation


class AccountValueHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountValueHistory
        fields = [
            'date', 'account_value', 'cash_balance', 'portfolio_value',
            'total_pnl', 'unrealized_pnl', 'realized_pnl'
        ]


class FundTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = FundTransaction
        fields = [
            'transaction_type', 'amount', 'balance_after', 
            'description', 'created_at'
        ]


class SectorAllocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SectorAllocation
        fields = [
            'sector', 'amount_invested', 'percentage', 
            'stock_count', 'date'
        ]


class AnalyticsDataSerializer(serializers.Serializer):
    """Combined analytics data for frontend charts."""
    account_value_history = AccountValueHistorySerializer(many=True)
    fund_transactions = FundTransactionSerializer(many=True)
    sector_allocation = SectorAllocationSerializer(many=True)
    current_account_summary = serializers.DictField() 