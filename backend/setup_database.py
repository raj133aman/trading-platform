#!/usr/bin/env python
"""
Database setup script for EducateTrade Simulator.
This script will reset the database and create all necessary data.
"""

import os
import sys
import django
from decimal import Decimal

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'educatetrade.settings_minimal')
django.setup()

from django.contrib.auth import get_user_model
from django.db import connection
from apps.trading.models import Stock, Account, Portfolio
from apps.authentication.models import UserProfile

User = get_user_model()

def reset_database():
    """Reset the database by dropping and recreating all tables."""
    print("Resetting database...")
    
    with connection.cursor() as cursor:
        # Drop all tables
        cursor.execute("""
            DO $$ DECLARE
                r RECORD;
            BEGIN
                FOR r IN (SELECT tablename FROM pg_tables WHERE schemaname = current_schema()) LOOP
                    EXECUTE 'DROP TABLE IF EXISTS ' || quote_ident(r.tablename) || ' CASCADE';
                END LOOP;
            END $$;
        """)
    
    print("Database reset complete.")

def run_migrations():
    """Run all migrations."""
    print("Running migrations...")
    os.system("python manage.py migrate")

def create_superuser():
    """Create a superuser."""
    print("Creating superuser...")
    os.system("python manage.py createsuperuser --noinput --username admin --email admin@example.com")

def create_test_user():
    """Create a test user with account and portfolio."""
    print("Creating test user...")
    
    # Create user
    user = User.objects.create_user(
        username='testuser',
        email='test@example.com',
        password='testpass123',
        first_name='Test',
        last_name='User',
        is_active=True
    )
    
    # Create user profile
    UserProfile.objects.create(user=user)
    
    # Create account
    account = Account.objects.create(
        user=user,
        cash_balance=Decimal('100000.00')
    )
    
    # Create portfolio
    portfolio = Portfolio.objects.create(
        user=user,
        cash_balance=account.cash_balance
    )
    
    print(f"Created test user: {user.username}")
    print(f"Email: {user.email}")
    print(f"Password: testpass123")
    print(f"Account balance: £{account.cash_balance}")

def populate_stocks():
    """Populate database with sample UK stocks."""
    print("Populating stocks...")
    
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
    
    for stock_data in stocks_data:
        stock, created = Stock.objects.get_or_create(
            symbol=stock_data['symbol'],
            defaults=stock_data
        )
        if created:
            print(f"Created stock: {stock.symbol} - {stock.name}")
        else:
            print(f"Updated stock: {stock.symbol} - {stock.name}")

def main():
    """Main setup function."""
    print("Starting EducateTrade Simulator database setup...")
    
    try:
        # Reset database
        reset_database()
        
        # Run migrations
        run_migrations()
        
        # Create superuser
        create_superuser()
        
        # Create test user
        create_test_user()
        
        # Populate stocks
        populate_stocks()
        
        print("\n" + "="*50)
        print("DATABASE SETUP COMPLETE!")
        print("="*50)
        print("Admin credentials:")
        print("Username: admin")
        print("Email: admin@example.com")
        print("Password: (you'll be prompted to set this)")
        print("\nTest user credentials:")
        print("Username: testuser")
        print("Email: test@example.com")
        print("Password: testpass123")
        print("Account Balance: £100,000.00")
        print("\nYou can now start the server with:")
        print("python manage.py runserver")
        print("="*50)
        
    except Exception as e:
        print(f"Error during setup: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main() 