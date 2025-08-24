from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models import Sum, Q
from django.utils import timezone
from datetime import datetime, timedelta
import logging

from .models import AccountValueHistory, FundTransaction, SectorAllocation
from .serializers import (
    AccountValueHistorySerializer, 
    FundTransactionSerializer, 
    SectorAllocationSerializer,
    AnalyticsDataSerializer
)
from apps.trading.utils import calculate_account_summary
from apps.trading.models import Holding, Stock

logger = logging.getLogger(__name__)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def analytics_dashboard(request):
    """
    Get comprehensive analytics data for dashboard charts.
    """
    try:
        user = request.user
        
        # Get date range (last 30 days by default)
        days = int(request.GET.get('days', 30))
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days)
        
        # Get account value history
        account_history = AccountValueHistory.objects.filter(
            user=user,
            date__gte=start_date,
            date__lte=end_date
        ).order_by('date')
        
        # Get fund transactions (deposits/withdrawals)
        fund_transactions = FundTransaction.objects.filter(
            user=user,
            created_at__date__gte=start_date,
            created_at__date__lte=end_date
        ).order_by('created_at')
        
        # Get current sector allocation
        sector_allocation = get_current_sector_allocation(user)
        
        # Get current account summary
        account_summary = calculate_account_summary(user)
        
        # Create or update today's account value history
        update_today_account_value(user, account_summary)
        
        data = {
            'account_value_history': AccountValueHistorySerializer(account_history, many=True).data,
            'fund_transactions': FundTransactionSerializer(fund_transactions, many=True).data,
            'sector_allocation': sector_allocation,
            'current_account_summary': account_summary
        }
        
        return Response(data, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Analytics dashboard error: {str(e)}")
        return Response({
            'error': 'Failed to load analytics data'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def account_value_chart(request):
    """
    Get account value data for line chart with deposit/withdrawal markers.
    """
    try:
        user = request.user
        days = int(request.GET.get('days', 30))
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days)
        # Get account value history (daily)
        account_history = AccountValueHistory.objects.filter(
            user=user,
            date__gte=start_date,
            date__lte=end_date
        ).order_by('date')
        # Get fund transactions for markers
        fund_transactions = FundTransaction.objects.filter(
            user=user,
            created_at__date__gte=start_date,
            created_at__date__lte=end_date
        ).order_by('created_at')
        # Format data for chart
        chart_data = {
            'labels': [],
            'datasets': [{
                'label': 'Account Value (£)',
                'data': [],
                'borderColor': '#10b981',
                'backgroundColor': 'rgba(16,185,129,0.1)',
                'fill': True,
                'tension': 0.4,
            }],
            'markers': []
        }
        # Add account value data
        for record in account_history:
            chart_data['labels'].append(record.date.strftime('%Y-%m-%d'))
            chart_data['datasets'][0]['data'].append(float(record.account_value))
        # Add fund transaction markers
        for transaction in fund_transactions:
            chart_data['markers'].append({
                'date': transaction.created_at.strftime('%Y-%m-%d'),
                'type': transaction.transaction_type,
                'amount': float(transaction.amount),
                'description': transaction.description or f"{transaction.transaction_type} £{transaction.amount}"
            })
        return Response(chart_data, status=status.HTTP_200_OK)
    except Exception as e:
        logger.error(f"Account value chart error: {str(e)}")
        return Response({
            'error': 'Failed to load account value data'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def sector_allocation_chart(request):
    """
    Get sector allocation data for pie chart.
    """
    try:
        user = request.user
        sector_data = get_current_sector_allocation(user)
        
        return Response(sector_data, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Sector allocation chart error: {str(e)}")
        return Response({
            'error': 'Failed to load sector allocation data'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def get_current_sector_allocation(user):
    """
    Calculate current sector allocation from holdings.
    """
    holdings = Holding.objects.filter(portfolio__user=user)
    
    # Define sector mapping for UK stocks
    sector_mapping = {
        'HSBA.L': 'Financials',
        'BP.L': 'Energy',
        'GSK.L': 'Healthcare',
        'VOD.L': 'Telecommunications',
        'AZN.L': 'Healthcare',
        'BARC.L': 'Financials',
        'RIO.L': 'Materials',
        'ULVR.L': 'Consumer Staples',
        'PRU.L': 'Financials',
        'CRH.L': 'Industrials',
        'REL.L': 'Consumer Discretionary',
        'IMB.L': 'Consumer Staples',
    }
    
    sector_totals = {}
    total_invested = 0
    
    for holding in holdings:
        if holding.current_value:
            sector = sector_mapping.get(holding.stock.symbol, 'Other')
            if sector not in sector_totals:
                sector_totals[sector] = {
                    'amount': 0,
                    'stocks': set()
                }
            sector_totals[sector]['amount'] += float(holding.current_value)
            sector_totals[sector]['stocks'].add(holding.stock.symbol)
            total_invested += float(holding.current_value)
    
    # Format data for chart
    chart_data = {
        'labels': [],
        'datasets': [{
            'label': 'Invested Capital (£)',
            'data': [],
            'backgroundColor': [
                '#3b82f6', '#10b981', '#f59e42', '#ef4444', 
                '#a78bfa', '#fbbf24', '#06b6d4', '#8b5cf6'
            ],
            'borderWidth': 1,
        }],
        'breakdown': []
    }
    
    for sector, data in sector_totals.items():
        if data['amount'] > 0:
            percentage = (data['amount'] / total_invested * 100) if total_invested > 0 else 0
            chart_data['labels'].append(sector)
            chart_data['datasets'][0]['data'].append(data['amount'])
            chart_data['breakdown'].append({
                'sector': sector,
                'amount': data['amount'],
                'percentage': round(percentage, 2),
                'stock_count': len(data['stocks'])
            })
    
    return chart_data


def update_today_account_value(user, account_summary):
    """
    Update or create today's account value history record.
    """
    from .models import AccountValueHistory
    from django.utils import timezone
    import logging
    logger = logging.getLogger(__name__)
    today = timezone.now().date()
    obj, created = AccountValueHistory.objects.update_or_create(
        user=user,
        date=today,
        defaults={
            'account_value': account_summary['account_value'],
            'cash_balance': account_summary['cash_balance'],
            'portfolio_value': account_summary['portfolio_value'],
            'total_pnl': account_summary['total_pnl'],
            'unrealized_pnl': account_summary['unrealized_pnl'],
            'realized_pnl': account_summary['realized_pnl'],
        }
    )
    logger.info(f"[Analytics] AccountValueHistory {'created' if created else 'updated'} for user={user} date={today} value={account_summary['account_value']}") 