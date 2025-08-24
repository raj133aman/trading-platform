from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from django.shortcuts import get_object_or_404
from .models import Stock, Portfolio, PortfolioHolding, Trade
from .serializers import (
    StockSerializer, PortfolioSerializer, PortfolioHoldingSerializer,
    TradeSerializer, PortfolioDetailSerializer, TradeRequestSerializer
)

class StockViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Stock.objects.all()
    serializer_class = StockSerializer
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def search(self, request):
        """Search stocks by symbol or company name"""
        query = request.query_params.get('q', '')
        if query:
            stocks = Stock.objects.filter(
                symbol__icontains=query
            ) | Stock.objects.filter(
                company_name__icontains=query
            )
        else:
            stocks = Stock.objects.all()[:50]  # Limit results
        
        serializer = self.get_serializer(stocks, many=True)
        return Response(serializer.data)

class PortfolioViewSet(viewsets.ModelViewSet):
    serializer_class = PortfolioSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Portfolio.objects.filter(user=self.request.user)
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return PortfolioDetailSerializer
        return PortfolioSerializer
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def place_trade(self, request, pk=None):
        """Place a buy or sell trade"""
        portfolio = self.get_object()
        serializer = TradeRequestSerializer(data=request.data)
        
        if serializer.is_valid():
            try:
                with transaction.atomic():
                    # Get stock by symbol (case insensitive)
                    stock_symbol = serializer.validated_data['stock_symbol'].upper()
                    stock = get_object_or_404(Stock, symbol__iexact=stock_symbol)
                    
                    # Calculate total amount
                    total_amount = serializer.validated_data['quantity'] * serializer.validated_data['price_per_share']
                    
                    # Check if user has enough balance for BUY
                    if serializer.validated_data['trade_type'] == 'BUY':
                        if portfolio.current_balance < total_amount:
                            return Response(
                                {'error': f'Insufficient balance. Required: {total_amount}, Available: {portfolio.current_balance}'},
                                status=status.HTTP_400_BAD_REQUEST
                            )
                    
                    # Create the trade (this will trigger our PostgreSQL function)
                    trade = Trade.objects.create(
                        portfolio=portfolio,
                        stock=stock,
                        trade_type=serializer.validated_data['trade_type'],
                        quantity=serializer.validated_data['quantity'],
                        price_per_share=serializer.validated_data['price_per_share'],
                        total_amount=total_amount
                    )
                    
                    # Refresh portfolio to get updated data
                    portfolio.refresh_from_db()
                    
                    return Response({
                        'message': 'Trade placed successfully',
                        'trade': TradeSerializer(trade).data,
                        'portfolio': PortfolioDetailSerializer(portfolio).data
                    })
                    
            except Stock.DoesNotExist:
                return Response(
                    {'error': f'Stock with symbol {serializer.validated_data["stock_symbol"]} not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
            except Exception as e:
                return Response(
                    {'error': f'Trade failed: {str(e)}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['get'])
    def holdings(self, request, pk=None):
        """Get portfolio holdings"""
        portfolio = self.get_object()
        holdings = portfolio.portfolio_holdings.all()
        serializer = PortfolioHoldingSerializer(holdings, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def trades(self, request, pk=None):
        """Get portfolio trade history"""
        portfolio = self.get_object()
        trades = portfolio.trade_set.all().order_by('-trade_date')
        serializer = TradeSerializer(trades, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def summary(self, request, pk=None):
        """Get portfolio summary with actual holdings and trades"""
        portfolio = self.get_object()
        
        # Get actual holdings
        holdings = portfolio.portfolio_holdings.all()
        holdings_data = PortfolioHoldingSerializer(holdings, many=True).data
        
        # Get recent trades
        recent_trades = portfolio.trade_set.all().order_by('-trade_date')[:10]
        trades_data = TradeSerializer(recent_trades, many=True).data
        
        return Response({
            'portfolio': {
                'id': portfolio.id,
                'name': portfolio.name,
                'description': portfolio.description,
                'initial_balance': portfolio.initial_balance,
                'current_balance': portfolio.current_balance,
                'used_capital': portfolio.used_capital,
                'total_value': portfolio.total_value,
            },
            'holdings': holdings_data,
            'recent_trades': trades_data,
            'holdings_count': holdings.count(),
            'trades_count': portfolio.trade_set.count(),
        })

class TradeViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TradeSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Trade.objects.filter(portfolio__user=self.request.user) 