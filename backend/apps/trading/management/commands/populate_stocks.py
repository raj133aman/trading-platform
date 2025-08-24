"""
Management command to populate the database with sample UK stocks.
"""

from django.core.management.base import BaseCommand
from decimal import Decimal
from apps.trading.models import Stock


class Command(BaseCommand):
    help = 'Populate database with sample UK stocks'

    def handle(self, *args, **options):
        stocks_data = [
            {
                'symbol': 'BARC.L',
                'name': 'Barclays plc',
                'current_price': Decimal('160.00'),
                'previous_close': Decimal('158.50'),
                'price_change': Decimal('1.50'),
                'price_change_percent': Decimal('0.95'),
                'volume': 45678900,
                'sector': 'Financial Services',
                'industry': 'Banks',
                'market_cap': Decimal('25000000000.00'),
                'exchange': 'LSE'
            },
            {
                'symbol': 'HSBA.L',
                'name': 'HSBC Holdings plc',
                'current_price': Decimal('650.00'),
                'previous_close': Decimal('645.00'),
                'price_change': Decimal('5.00'),
                'price_change_percent': Decimal('0.78'),
                'volume': 23456700,
                'sector': 'Financial Services',
                'industry': 'Banks',
                'market_cap': Decimal('125000000000.00'),
                'exchange': 'LSE'
            },
            {
                'symbol': 'VOD.L',
                'name': 'Vodafone Group plc',
                'current_price': Decimal('95.00'),
                'previous_close': Decimal('96.50'),
                'price_change': Decimal('-1.50'),
                'price_change_percent': Decimal('-1.55'),
                'volume': 67890100,
                'sector': 'Communication Services',
                'industry': 'Telecom',
                'market_cap': Decimal('28000000000.00'),
                'exchange': 'LSE'
            },
            {
                'symbol': 'BT.A.L',
                'name': 'BT Group plc',
                'current_price': Decimal('197.36'),
                'previous_close': Decimal('195.00'),
                'price_change': Decimal('2.36'),
                'price_change_percent': Decimal('1.21'),
                'volume': 34567800,
                'sector': 'Communication Services',
                'industry': 'Telecom',
                'market_cap': Decimal('19500000000.00'),
                'exchange': 'LSE'
            },
            {
                'symbol': 'RR.L',
                'name': 'Rolls-Royce Holdings plc',
                'current_price': Decimal('440.00'),
                'previous_close': Decimal('435.00'),
                'price_change': Decimal('5.00'),
                'price_change_percent': Decimal('1.15'),
                'volume': 12345600,
                'sector': 'Industrials',
                'industry': 'Aerospace & Defense',
                'market_cap': Decimal('37000000000.00'),
                'exchange': 'LSE'
            },
            {
                'symbol': 'LLOY.L',
                'name': 'Lloyds Banking Group plc',
                'current_price': Decimal('50.00'),
                'previous_close': Decimal('49.50'),
                'price_change': Decimal('0.50'),
                'price_change_percent': Decimal('1.01'),
                'volume': 89012300,
                'sector': 'Financial Services',
                'industry': 'Banks',
                'market_cap': Decimal('35000000000.00'),
                'exchange': 'LSE'
            },
            {
                'symbol': 'GSK.L',
                'name': 'GSK plc',
                'current_price': Decimal('1450.00'),
                'previous_close': Decimal('1440.00'),
                'price_change': Decimal('10.00'),
                'price_change_percent': Decimal('0.69'),
                'volume': 5678900,
                'sector': 'Healthcare',
                'industry': 'Pharmaceuticals',
                'market_cap': Decimal('58000000000.00'),
                'exchange': 'LSE'
            },
            {
                'symbol': 'TSCO.L',
                'name': 'Tesco plc',
                'current_price': Decimal('250.00'),
                'previous_close': Decimal('252.00'),
                'price_change': Decimal('-2.00'),
                'price_change_percent': Decimal('-0.79'),
                'volume': 45678900,
                'sector': 'Consumer Defensive',
                'industry': 'Grocery Stores',
                'market_cap': Decimal('24000000000.00'),
                'exchange': 'LSE'
            },
            {
                'symbol': 'GLEN.L',
                'name': 'Glencore plc',
                'current_price': Decimal('450.00'),
                'previous_close': Decimal('448.00'),
                'price_change': Decimal('2.00'),
                'price_change_percent': Decimal('0.45'),
                'volume': 23456700,
                'sector': 'Basic Materials',
                'industry': 'Metals & Mining',
                'market_cap': Decimal('58000000000.00'),
                'exchange': 'LSE'
            },
            {
                'symbol': 'AZN.L',
                'name': 'AstraZeneca plc',
                'current_price': Decimal('10200.00'),
                'previous_close': Decimal('10150.00'),
                'price_change': Decimal('50.00'),
                'price_change_percent': Decimal('0.49'),
                'volume': 1234567,
                'sector': 'Healthcare',
                'industry': 'Pharmaceuticals',
                'market_cap': Decimal('158000000000.00'),
                'exchange': 'LSE'
            },
            {
                'symbol': 'BP.L',
                'name': 'BP plc',
                'current_price': Decimal('370.00'),
                'previous_close': Decimal('368.00'),
                'price_change': Decimal('2.00'),
                'price_change_percent': Decimal('0.54'),
                'volume': 34567800,
                'sector': 'Energy',
                'industry': 'Oil & Gas',
                'market_cap': Decimal('75000000000.00'),
                'exchange': 'LSE'
            },
            {
                'symbol': 'ULVR.L',
                'name': 'Unilever plc',
                'current_price': Decimal('4000.00'),
                'previous_close': Decimal('3980.00'),
                'price_change': Decimal('20.00'),
                'price_change_percent': Decimal('0.50'),
                'volume': 2345678,
                'sector': 'Consumer Defensive',
                'industry': 'Household & Personal Products',
                'market_cap': Decimal('100000000000.00'),
                'exchange': 'LSE'
            }
        ]

        created_count = 0
        updated_count = 0

        for stock_data in stocks_data:
            stock, created = Stock.objects.update_or_create(
                symbol=stock_data['symbol'],
                defaults=stock_data
            )
            
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created stock: {stock.symbol} - {stock.name}')
                )
            else:
                updated_count += 1
                self.stdout.write(
                    self.style.WARNING(f'Updated stock: {stock.symbol} - {stock.name}')
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully processed {len(stocks_data)} stocks. '
                f'Created: {created_count}, Updated: {updated_count}'
            )
        ) 