from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from apps.trading.models import Account, Portfolio
from decimal import Decimal

User = get_user_model()

class Command(BaseCommand):
    help = 'Create a test user with initial account'

    def handle(self, *args, **options):
        # Create test user with a unique username
        username = 'testuser123'
        email = 'test123@example.com'
        password = 'testpass123'
        
        # Delete existing user if exists to avoid conflicts
        try:
            existing_user = User.objects.get(username=username)
            existing_user.delete()
            self.stdout.write(f'Deleted existing user: {username}')
        except User.DoesNotExist:
            pass
        
        # Create fresh user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            is_active=True
        )
        self.stdout.write(f'Created user: {username}')
        
        # Create account with initial capital
        account = Account.objects.create(
            user=user,
            cash_balance=Decimal('100000.00')
        )
        self.stdout.write(f'Created account for {username} with initial balance: £{account.cash_balance}')
        
        # Create portfolio
        portfolio = Portfolio.objects.create(
            user=user,
            cash_balance=account.cash_balance
        )
        self.stdout.write(f'Created portfolio for {username}')
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Test user setup complete!\n'
                f'Username: {username}\n'
                f'Password: {password}\n'
                f'Email: {email}\n'
                f'Account Balance: £{account.cash_balance}'
            )
        ) 