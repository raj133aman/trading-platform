from django.apps import AppConfig

class MarketDataConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.market_data'

    def ready(self):
        try:
            # Imports must be inside ready() to avoid AppRegistryNotReady error.
            from django_celery_beat.models import PeriodicTask, IntervalSchedule
            from django.utils.timezone import now
            import json

            # Create interval schedule for every 25 seconds
            schedule, created = IntervalSchedule.objects.get_or_create(
                every=25,
                period=IntervalSchedule.SECONDS
            )
            # Create the periodic task if it doesn't exist
            PeriodicTask.objects.get_or_create(
                interval=schedule,
                name='Update all stock prices every 25 seconds',
                task='apps.market_data.tasks.update_all_stock_prices',
                defaults={
                    'start_time': now(),
                    'enabled': True,
                    'kwargs': json.dumps({})
                }
            )
        except Exception as e:
            print(f"[MarketDataConfig.ready] Warning: {e}") 