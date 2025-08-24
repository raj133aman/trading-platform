#!/usr/bin/env python
"""
Simple database fix for EducateTrade Simulator.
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

def fix_main_foreign_key():
    """Fix the main foreign key constraint issue."""
    print("Fixing main foreign key constraint...")
    
    with connection.cursor() as cursor:
        # Check if constraints exist and handle them properly
        try:
            # First, let's see what foreign key constraints exist
            cursor.execute("""
                SELECT 
                    tc.table_name, 
                    tc.constraint_name, 
                    kcu.column_name, 
                    ccu.table_name AS foreign_table_name,
                    ccu.column_name AS foreign_column_name
                FROM 
                    information_schema.table_constraints AS tc 
                    JOIN information_schema.key_column_usage AS kcu
                      ON tc.constraint_name = kcu.constraint_name
                      AND tc.table_schema = kcu.table_schema
                    JOIN information_schema.constraint_column_usage AS ccu
                      ON ccu.constraint_name = tc.constraint_name
                      AND ccu.table_schema = tc.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY' 
                AND tc.table_name IN ('trading_account', 'trading_portfolio', 'user_profiles')
                ORDER BY tc.table_name, tc.constraint_name;
            """)
            
            constraints = cursor.fetchall()
            print(f"Found {len(constraints)} foreign key constraints to check")
            
            for constraint in constraints:
                table_name, constraint_name, column_name, foreign_table, foreign_column = constraint
                print(f"  {table_name}.{column_name} -> {foreign_table}.{foreign_column} ({constraint_name})")
                
                # If it's referencing auth_user instead of users, we need to fix it
                if foreign_table == 'auth_user':
                    print(f"    Fixing {constraint_name} to reference users table")
                    cursor.execute(f"ALTER TABLE {table_name} DROP CONSTRAINT IF EXISTS {constraint_name};")
                    
                    # Create new constraint name
                    new_constraint_name = f"{table_name}_{column_name}_fk"
                    cursor.execute(f"""
                        ALTER TABLE {table_name} 
                        ADD CONSTRAINT {new_constraint_name} 
                        FOREIGN KEY ({column_name}) REFERENCES users(id) ON DELETE CASCADE;
                    """)
                    print(f"    Created new constraint: {new_constraint_name}")
            
            # Also check for any remaining auth_user references in other tables
            cursor.execute("""
                SELECT 
                    tc.table_name, 
                    tc.constraint_name, 
                    kcu.column_name, 
                    ccu.table_name AS foreign_table_name,
                    ccu.column_name AS foreign_column_name
                FROM 
                    information_schema.table_constraints AS tc 
                    JOIN information_schema.key_column_usage AS kcu
                      ON tc.constraint_name = kcu.constraint_name
                      AND tc.table_schema = kcu.table_schema
                    JOIN information_schema.constraint_column_usage AS ccu
                      ON ccu.constraint_name = tc.constraint_name
                      AND ccu.table_schema = tc.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY' 
                AND ccu.table_name = 'auth_user'
                ORDER BY tc.table_name, tc.constraint_name;
            """)
            
            auth_user_constraints = cursor.fetchall()
            if auth_user_constraints:
                print(f"Found {len(auth_user_constraints)} constraints still referencing auth_user:")
                for constraint in auth_user_constraints:
                    table_name, constraint_name, column_name, foreign_table, foreign_column = constraint
                    print(f"  {table_name}.{column_name} -> {foreign_table}.{foreign_column} ({constraint_name})")
                    
                    # Drop the constraint
                    cursor.execute(f"ALTER TABLE {table_name} DROP CONSTRAINT IF EXISTS {constraint_name};")
                    
                    # Create new constraint referencing users table
                    new_constraint_name = f"{table_name}_{column_name}_fk"
                    cursor.execute(f"""
                        ALTER TABLE {table_name} 
                        ADD CONSTRAINT {new_constraint_name} 
                        FOREIGN KEY ({column_name}) REFERENCES users(id) ON DELETE CASCADE;
                    """)
                    print(f"    Fixed: {constraint_name} -> {new_constraint_name}")
            else:
                print("No remaining auth_user references found")
                
        except Exception as e:
            print(f"Warning: Could not fix foreign key constraints: {e}")
            print("Continuing with other fixes...")
    
    print("Main foreign key constraints processed.")

def check_database_schema():
    """Check the current database schema and report issues."""
    print("Checking database schema...")
    
    with connection.cursor() as cursor:
        # Check if users table exists
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_name = 'users';
        """)
        
        if not cursor.fetchone():
            print("ERROR: users table does not exist!")
            return False
        
        # Check if auth_user table exists
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_name = 'auth_user';
        """)
        
        if cursor.fetchone():
            print("WARNING: auth_user table still exists")
        
        # Check user count in both tables
        cursor.execute("SELECT COUNT(*) FROM users;")
        users_count = cursor.fetchone()[0]
        print(f"Users in 'users' table: {users_count}")
        
        if users_count == 0:
            print("WARNING: No users found in users table")
        
        # Check if our test user exists
        cursor.execute("SELECT id, username FROM users WHERE username = 'testuser';")
        test_user = cursor.fetchone()
        if test_user:
            print(f"Test user found: {test_user}")
        else:
            print("Test user not found in users table")
        
        return True

def create_test_user():
    """Create a test user with account and portfolio."""
    print("Creating test user...")
    
    try:
        # Check if user already exists
        user = User.objects.get(username='testuser')
        print(f"User {user.username} already exists")
        
        # Check if account exists
        try:
            account = Account.objects.get(user=user)
            print(f"Account already exists with balance: £{account.cash_balance}")
        except Account.DoesNotExist:
            account = Account.objects.create(
                user=user,
                cash_balance=Decimal('100000.00')
            )
            print(f"Created account with balance: £{account.cash_balance}")
        
        # Check if portfolio exists
        try:
            portfolio = Portfolio.objects.get(user=user)
            print(f"Portfolio already exists")
        except Portfolio.DoesNotExist:
            # Use raw SQL to create portfolio to avoid foreign key issues
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO trading_portfolio (user_id, cash_balance, total_value, total_return, total_return_percent, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, NOW(), NOW())
                """, [user.id, account.cash_balance, account.cash_balance, Decimal('0.00'), Decimal('0.00')])
            print(f"Created portfolio using raw SQL")
        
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
    
    # Create portfolio using raw SQL to avoid foreign key issues
    with connection.cursor() as cursor:
        cursor.execute("""
            INSERT INTO trading_portfolio (user_id, cash_balance, total_value, total_return, total_return_percent, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, NOW(), NOW())
        """, [user.id, account.cash_balance, account.cash_balance, Decimal('0.00'), Decimal('0.00')])
    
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
    print("Starting simple database fix...")
    
    try:
        # Check database schema first
        if not check_database_schema():
            print("Database schema issues detected. Please run migrations first.")
            sys.exit(1)
        
        # Fix main foreign key constraints
        fix_main_foreign_key()
        
        # Create test user
        create_test_user()
        
        # Populate stocks
        populate_stocks()
        
        print("\n" + "="*50)
        print("SIMPLE DATABASE FIX COMPLETE!")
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