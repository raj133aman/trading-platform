from rest_framework import serializers
from .models import Watchlist, Stock, Order

class StockSymbolSerializer(serializers.ModelSerializer):
    class Meta:
        model = Stock
        fields = ['symbol', 'name']

class WatchlistSerializer(serializers.ModelSerializer):
    stocks = StockSymbolSerializer(many=True, read_only=True)
    class Meta:
        model = Watchlist
        fields = ['id', 'name', 'stocks', 'created_at', 'updated_at']

class WatchlistCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Watchlist
        fields = ['name'] 


class OrderSerializer(serializers.ModelSerializer):
    symbol = serializers.CharField(source='stock.symbol', read_only=True)
    current_price = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            'id', 'user', 'symbol', 'stock', 'order_type', 'side', 'quantity', 'price',
            'status', 'filled_quantity', 'average_fill_price', 'created_at', 'updated_at', 'filled_at',
            'current_price'
        ]
        read_only_fields = ['id', 'user', 'status', 'filled_quantity', 'average_fill_price', 'created_at', 'updated_at', 'filled_at']

    def get_current_price(self, obj):
        return obj.stock.current_price


class CreateOrderSerializer(serializers.Serializer):
    symbol = serializers.CharField(max_length=20)
    side = serializers.ChoiceField(choices=[('buy', 'Buy'), ('sell', 'Sell')])
    quantity = serializers.IntegerField(min_value=1)
    limit_price = serializers.DecimalField(max_digits=10, decimal_places=2)
