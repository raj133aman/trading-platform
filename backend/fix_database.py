#!/usr/bin/env python
"""
Database fix script for EducateTrade Simulator.
This script will fix the existing database issues without resetting.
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

def create_missing_tables():
    """Create missing tables if they don't exist."""
    print("Creating missing tables...")
    
    with connection.cursor() as cursor:
        # Create users table if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                password VARCHAR(128) NOT NULL,
                last_login TIMESTAMP WITH TIME ZONE,
                is_superuser BOOLEAN NOT NULL,
                username VARCHAR(150) UNIQUE NOT NULL,
                first_name VARCHAR(150) NOT NULL,
                last_name VARCHAR(150) NOT NULL,
                email VARCHAR(254) UNIQUE NOT NULL,
                is_staff BOOLEAN NOT NULL,
                is_active BOOLEAN NOT NULL,
                date_joined TIMESTAMP WITH TIME ZONE NOT NULL,
                is_email_verified BOOLEAN DEFAULT FALSE,
                email_verification_token VARCHAR(255),
                email_verification_expires TIMESTAMP WITH TIME ZONE,
                status VARCHAR(20) DEFAULT 'pending',
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            );
        """)
        
        # Create user_profiles table if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_profiles (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                phone_number VARCHAR(20),
                date_of_birth DATE,
                address TEXT,
                city VARCHAR(100),
                country VARCHAR(100),
                postal_code VARCHAR(20),
                risk_tolerance VARCHAR(20) DEFAULT 'moderate',
                investment_goals TEXT,
                experience_level VARCHAR(20) DEFAULT 'beginner',
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            );
        """)
        
        # Create trading_account table if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trading_account (
                id SERIAL PRIMARY KEY,
                user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                cash_balance DECIMAL(15,2) DEFAULT 100000.00,
                account_value DECIMAL(15,2) DEFAULT 100000.00,
                todays_change DECIMAL(15,2) DEFAULT 0.00,
                total_pnl DECIMAL(15,2) DEFAULT 0.00,
                unrealized_pnl DECIMAL(15,2) DEFAULT 0.00,
                realized_pnl DECIMAL(15,2) DEFAULT 0.00,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            );
        """)
        
        # Create trading_portfolio table if it doesn't exist
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trading_portfolio (
                id SERIAL PRIMARY KEY,
                user_id UUID REFERENCES users(id) ON DELETE CASCADE,
                cash_balance DECIMAL(15,2) DEFAULT 100000.00,
                total_value DECIMAL(15,2) DEFAULT 100000.00,
                total_return DECIMAL(10,2) DEFAULT 0.00,
                total_return_percent DECIMAL(5,2) DEFAULT 0.00,
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            );
        """)
    
    print("Tables created successfully.")

def create_test_user():
    """Create a test user with account and portfolio."""
    print("Creating test user...")
    
    try:
        # Check if user already exists
        user = User.objects.get(username='testuser')
        print(f"User {user.username} already exists")
        return user
    except User.DoesNotExist:
        pass
    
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
    
    return user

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
    """Main fix function."""
    print("Starting EducateTrade Simulator database fix...")
    
    try:
        # Create missing tables
        create_missing_tables()
        
        # Create test user
        create_test_user()
        
        # Populate stocks
        populate_stocks()
        
        print("\n" + "="*50)
        print("DATABASE FIX COMPLETE!")
        print("="*50)
        print("Test user credentials:")
        print("Username: testuser")
        print("Email: test@example.com")
        print("Password: testpass123")
        print("Account Balance: £100,000.00")
        print("\nYou can now start the server with:")
        print("python manage.py runserver")
        print("="*50)
        
    except Exception as e:
        print(f"Error during fix: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main() 