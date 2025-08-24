"""
Celery configuration for EducateTrade Simulator project.
"""

import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'educatetrade.settings')

app = Celery('educatetrade')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Configure the beat schedule to run tasks at specific intervals
app.conf.beat_schedule = {
    'update-all-stock-prices-every-25-seconds': {
        'task': 'apps.market_data.tasks.update_all_stock_prices',
        'schedule': 25.0,  # Every 25 seconds
    },
}

@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}') 