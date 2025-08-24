from django.core.management.base import BaseCommand
from decimal import Decimal
from apps.trading.models import Stock


class Command(BaseCommand):
    help = 'Populate database with sample UK stocks'

    def handle(self, *args, **options):
        stocks_data = [
            {
                'symbol': 'BARC.L',
                'name': 'Barclays PLC',
                'current_price': Decimal('150.50'),
                'previous_close': Decimal('148.75'),
                'price_change': Decimal('1.75'),
                'price_change_percent': Decimal('1.18'),
                'volume': 15000000,
                'sector': 'Financial Services',
                'industry': 'Banking',
                'market_cap': Decimal('25000000000'),
                'is_tradeable': True,
                'is_active': True
            },
            {
                'symbol': 'HSBA.L',
                'name': 'HSBC Holdings PLC',
                'current_price': Decimal('580.25'),
                'previous_close': Decimal('575.00'),
                'price_change': Decimal('5.25'),
                'price_change_percent': Decimal('0.91'),
                'volume': 12000000,
                'sector': 'Financial Services',
                'industry': 'Banking',
                'market_cap': Decimal('120000000000'),
                'is_tradeable': True,
                'is_active': True
            },
            {
                'symbol': 'LLOY.L',
                'name': 'Lloyds Banking Group PLC',
                'current_price': Decimal('45.80'),
                'previous_close': Decimal('44.90'),
                'price_change': Decimal('0.90'),
                'price_change_percent': Decimal('2.00'),
                'volume': 25000000,
                'sector': 'Financial Services',
                'industry': 'Banking',
                'market_cap': Decimal('32000000000'),
                'is_tradeable': True,
                'is_active': True
            },
            {
                'symbol': 'BP.L',
                'name': 'BP PLC',
                'current_price': Decimal('480.50'),
                'previous_close': Decimal('475.25'),
                'price_change': Decimal('5.25'),
                'price_change_percent': Decimal('1.10'),
                'volume': 8000000,
                'sector': 'Energy',
                'industry': 'Oil & Gas',
                'market_cap': Decimal('85000000000'),
                'is_tradeable': True,
                'is_active': True
            },
            {
                'symbol': 'SHEL.L',
                'name': 'Shell PLC',
                'current_price': Decimal('2450.00'),
                'previous_close': Decimal('2420.50'),
                'price_change': Decimal('29.50'),
                'price_change_percent': Decimal('1.22'),
                'volume': 5000000,
                'sector': 'Energy',
                'industry': 'Oil & Gas',
                'market_cap': Decimal('200000000000'),
                'is_tradeable': True,
                'is_active': True
            },
            {
                'symbol': 'VOD.L',
                'name': 'Vodafone Group PLC',
                'current_price': Decimal('75.20'),
                'previous_close': Decimal('74.80'),
                'price_change': Decimal('0.40'),
                'price_change_percent': Decimal('0.53'),
                'volume': 18000000,
                'sector': 'Technology',
                'industry': 'Telecommunications',
                'market_cap': Decimal('22000000000'),
                'is_tradeable': True,
                'is_active': True
            },
            {
                'symbol': 'GSK.L',
                'name': 'GSK PLC',
                'current_price': Decimal('1450.75'),
                'previous_close': Decimal('1440.00'),
                'price_change': Decimal('10.75'),
                'price_change_percent': Decimal('0.75'),
                'volume': 6000000,
                'sector': 'Healthcare',
                'industry': 'Pharmaceuticals',
                'market_cap': Decimal('75000000000'),
                'is_tradeable': True,
                'is_active': True
            },
            {
                'symbol': 'AZN.L',
                'name': 'AstraZeneca PLC',
                'current_price': Decimal('10500.00'),
                'previous_close': Decimal('10450.00'),
                'price_change': Decimal('50.00'),
                'price_change_percent': Decimal('0.48'),
                'volume': 3000000,
                'sector': 'Healthcare',
                'industry': 'Pharmaceuticals',
                'market_cap': Decimal('160000000000'),
                'is_tradeable': True,
                'is_active': True
            },
            {
                'symbol': 'ULVR.L',
                'name': 'Unilever PLC',
                'current_price': Decimal('3850.00'),
                'previous_close': Decimal('3820.50'),
                'price_change': Decimal('29.50'),
                'price_change_percent': Decimal('0.77'),
                'volume': 4000000,
                'sector': 'Consumer Goods',
                'industry': 'Food & Beverage',
                'market_cap': Decimal('95000000000'),
                'is_tradeable': True,
                'is_active': True
            },
            {
                'symbol': 'RIO.L',
                'name': 'Rio Tinto Group',
                'current_price': Decimal('5200.00'),
                'previous_close': Decimal('5150.00'),
                'price_change': Decimal('50.00'),
                'price_change_percent': Decimal('0.97'),
                'volume': 3000000,
                'sector': 'Materials',
                'industry': 'Mining',
                'market_cap': Decimal('85000000000'),
                'is_tradeable': True,
                'is_active': True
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
                f'Successfully populated {created_count} new stocks and updated {updated_count} existing stocks'
            )
        ) 