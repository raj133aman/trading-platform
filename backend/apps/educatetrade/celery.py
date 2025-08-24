from __future__ import absolute_import, unicode_literals
import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'educatetrade.settings')

app = Celery('educatetrade')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django app configs.
app.autodiscover_tasks()

app.conf.beat_schedule = {
    # Update prices every ~25 seconds to drive near-real-time matching
    'update-all-stock-prices-every-25-seconds': {
        'task': 'apps.market_data.tasks.update_all_stock_prices',
        'schedule': 25.0,
    },
    # Expire today's pending orders shortly after close on weekdays at 17:00 London time (~close+buffer)
    'expire-todays-pending-orders': {
        'task': 'apps.trading.tasks.expire_todays_pending_orders',
        'schedule': crontab(minute=0, hour=17, day_of_week='1-5'),
    },
}

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}') 