#!/usr/bin/env python
"""
Fix foreign key constraints for EducateTrade Simulator.
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'educatetrade.settings_minimal')
django.setup()

from django.db import connection

def fix_foreign_keys():
    """Fix foreign key constraints to point to correct tables."""
    print("Fixing foreign key constraints...")
    
    with connection.cursor() as cursor:
        # Drop the problematic foreign key constraints
        cursor.execute("""
            ALTER TABLE trading_account 
            DROP CONSTRAINT IF EXISTS trading_account_user_id_bda69643_fk_auth_user_id;
        """)
        
        cursor.execute("""
            ALTER TABLE trading_portfolio 
            DROP CONSTRAINT IF EXISTS trading_portfolio_user_id_fk;
        """)
        
        cursor.execute("""
            ALTER TABLE user_profiles 
            DROP CONSTRAINT IF EXISTS user_profiles_user_id_fk;
        """)
        
        # Add correct foreign key constraints
        cursor.execute("""
            ALTER TABLE trading_account 
            ADD CONSTRAINT trading_account_user_id_fk 
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
        """)
        
        cursor.execute("""
            ALTER TABLE trading_portfolio 
            ADD CONSTRAINT trading_portfolio_user_id_fk 
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
        """)
        
        cursor.execute("""
            ALTER TABLE user_profiles 
            ADD CONSTRAINT user_profiles_user_id_fk 
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
        """)
        
        # Fix any other tables that might have similar issues
        cursor.execute("""
            ALTER TABLE trading_transaction 
            DROP CONSTRAINT IF EXISTS trading_transaction_user_id_fk;
        """)
        
        cursor.execute("""
            ALTER TABLE trading_transaction 
            ADD CONSTRAINT trading_transaction_user_id_fk 
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
        """)
        
        cursor.execute("""
            ALTER TABLE trading_order 
            DROP CONSTRAINT IF EXISTS trading_order_user_id_fk;
        """)
        
        cursor.execute("""
            ALTER TABLE trading_order 
            ADD CONSTRAINT trading_order_user_id_fk 
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
        """)
        
        cursor.execute("""
            ALTER TABLE trading_trade 
            DROP CONSTRAINT IF EXISTS trading_trade_user_id_fk;
        """)
        
        cursor.execute("""
            ALTER TABLE trading_trade 
            ADD CONSTRAINT trading_trade_user_id_fk 
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
        """)
        

        
        cursor.execute("""
            ALTER TABLE login_attempts 
            DROP CONSTRAINT IF EXISTS login_attempts_user_id_fk;
        """)
        
        cursor.execute("""
            ALTER TABLE login_attempts 
            ADD CONSTRAINT login_attempts_user_id_fk 
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
        """)
        
        cursor.execute("""
            ALTER TABLE password_reset_tokens 
            DROP CONSTRAINT IF EXISTS password_reset_tokens_user_id_fk;
        """)
        
        cursor.execute("""
            ALTER TABLE password_reset_tokens 
            ADD CONSTRAINT password_reset_tokens_user_id_fk 
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE;
        """)
    
    print("Foreign key constraints fixed successfully.")

def create_test_user():
    """Create a test user with account and portfolio."""
    print("Creating test user...")
    
    from django.contrib.auth import get_user_model
    from apps.trading.models import Account, Portfolio
    from apps.authentication.models import UserProfile
    from decimal import Decimal
    
    User = get_user_model()
    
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

def main():
    """Main fix function."""
    print("Starting foreign key constraint fix...")
    
    try:
        # Fix foreign key constraints
        fix_foreign_keys()
        
        # Create test user
        create_test_user()
        
        print("\n" + "="*50)
        print("FOREIGN KEY FIX COMPLETE!")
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