"""
URL configuration for EducateTrade Simulator project.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse

def home(request):
    """Welcome page for the API."""
    return JsonResponse({
        'message': 'Welcome to EducateTrade Simulator API!',
        'version': '1.0.0',
        'endpoints': {
            'admin': '/admin/',
            'auth_api': '/api/v1/auth/',
            'trading_api': '/api/v1/trading/',
            'stocks_api': '/api/v1/trading/stocks/',
            'portfolio_api': '/api/v1/portfolio/',
            'analytics_api': '/api/v1/analytics/',
        }
    })

urlpatterns = [
    # Root URL
    path('', home, name='home'),
    
    # Admin interface
    path('admin/', admin.site.urls),
    
    # API endpoints
    path('api/v1/auth/', include('apps.authentication.urls')),
    path('api/v1/trading/', include('apps.trading.urls')),
    path('api/v1/market-data/', include('apps.market_data.urls')),
    path('api/v1/portfolio/', include('apps.portfolio.urls')),
    path('api/v1/analytics/', include('apps.analytics.urls')),
]

# Serve static and media files in development
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) 