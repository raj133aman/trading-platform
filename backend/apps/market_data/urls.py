from django.urls import path
from . import views

urlpatterns = [
    path('search/', views.StockSearchAPIView.as_view(), name='stock-search'),
    path('company-profile/', views.company_profile, name='company-profile'),
    path('overview/', views.market_overview, name='market_overview'),
] 