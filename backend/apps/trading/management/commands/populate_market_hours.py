from django.core.management.base import BaseCommand
from apps.trading.models import MarketHours
from datetime import time

class Command(BaseCommand):
    help = 'Populate MarketHours table for LSE (London Stock Exchange)'

    def handle(self, *args, **options):
        lse_open_time = time(8, 0)   # 08:00
        lse_close_time = time(16, 30)  # 16:30
        exchange = 'LSE'
        days = [
            (0, True),  # Monday
            (1, True),  # Tuesday
            (2, True),  # Wednesday
            (3, True),  # Thursday
            (4, True),  # Friday
            (5, False), # Saturday
            (6, False), # Sunday
        ]
        created = 0
        for day_of_week, is_open in days:
            obj, was_created = MarketHours.objects.get_or_create(
                exchange=exchange,
                day_of_week=day_of_week,
                defaults={
                    'open_time': lse_open_time if is_open else time(0, 0),
                    'close_time': lse_close_time if is_open else time(0, 0),
                    'is_open': is_open,
                }
            )
            if was_created:
                created += 1
        self.stdout.write(self.style.SUCCESS(f'Populated MarketHours for LSE. New rows created: {created}')) 