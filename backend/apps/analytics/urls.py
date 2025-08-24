from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    path('dashboard/', views.analytics_dashboard, name='analytics_dashboard'),
    path('account-value-chart/', views.account_value_chart, name='account_value_chart'),
    path('sector-allocation-chart/', views.sector_allocation_chart, name='sector_allocation_chart'),
] 