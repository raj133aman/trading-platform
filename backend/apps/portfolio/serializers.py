from rest_framework import serializers
from .models import Stock, Portfolio, PortfolioHolding, Trade

class StockSerializer(serializers.ModelSerializer):
    class Meta:
        model = Stock
        fields = ['id', 'symbol', 'company_name', 'sector', 'industry', 'market_cap', 'current_price']

class PortfolioSerializer(serializers.ModelSerializer):
    used_capital = serializers.ReadOnlyField()
    total_value = serializers.ReadOnlyField()
    
    class Meta:
        model = Portfolio
        fields = ['id', 'name', 'description', 'initial_balance', 'current_balance', 'used_capital', 'total_value', 'created_at']

class PortfolioHoldingSerializer(serializers.ModelSerializer):
    stock = StockSerializer(read_only=True)
    stock_symbol = serializers.CharField(write_only=True)
    
    class Meta:
        model = PortfolioHolding
        fields = ['id', 'stock', 'stock_symbol', 'quantity', 'average_price', 'total_value']

class TradeSerializer(serializers.ModelSerializer):
    stock = StockSerializer(read_only=True)
    stock_symbol = serializers.CharField(write_only=True)
    
    class Meta:
        model = Trade
        fields = ['id', 'stock', 'stock_symbol', 'trade_type', 'quantity', 'price_per_share', 'total_amount', 'trade_date']

class PortfolioDetailSerializer(serializers.ModelSerializer):
    holdings = PortfolioHoldingSerializer(source='portfolio_holdings', many=True, read_only=True)
    trades = TradeSerializer(many=True, read_only=True)
    used_capital = serializers.ReadOnlyField()
    total_value = serializers.ReadOnlyField()
    
    class Meta:
        model = Portfolio
        fields = ['id', 'name', 'description', 'initial_balance', 'current_balance', 'used_capital', 'total_value', 'holdings', 'trades', 'created_at']

class TradeRequestSerializer(serializers.Serializer):
    stock_symbol = serializers.CharField(max_length=10)
    trade_type = serializers.ChoiceField(choices=[('BUY', 'Buy'), ('SELL', 'Sell')])
    quantity = serializers.IntegerField(min_value=1)
    price_per_share = serializers.DecimalField(max_digits=10, decimal_places=2) 